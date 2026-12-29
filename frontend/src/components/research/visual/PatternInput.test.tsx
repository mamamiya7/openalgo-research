import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { visualResearch } from '@/api/visualResearch'
import { PatternInput } from './PatternInput'
import { ScreenshotPreview } from './ScreenshotPreview'
import { sampleW } from './WEditor'
import { extractPath, fullCrop, parsePattern, templates } from './shape'

vi.mock('@/api/visualResearch', () => ({
  visualResearch: { recognise: vi.fn(async () => []), search: vi.fn() },
}))

it('previews a W before a search, allows an override and clears a stale crop', async () => {
  const changed = vi.fn()
  const shape = [1, 0.05, 0.15, 0, 0.37]
  vi.mocked(visualResearch.recognise).mockResolvedValueOnce([
    {
      pattern: 'screenshot-w',
      pivots: [1, 2, 3],
      geometry: { angles: [-75, 22, -31, 56], depths: [10, 15], points: [] },
    },
  ])
  const preview = render(<ScreenshotPreview shape={shape} onChange={changed} />)
  expect(changed).toHaveBeenLastCalledWith(null)
  await screen.findByRole('heading', { name: /Double bottom/ })
  expect(screen.getByText('Bounce')).toBeDefined()
  await waitFor(() =>
    expect(changed).toHaveBeenLastCalledWith(
      expect.objectContaining({
        pattern: 'screenshot-w',
        shape,
        w_filter: { angle_tolerance: 25, min_depth: 25 },
      }),
    ),
  )
  fireEvent.change(screen.getByLabelText(/Angle tolerance/), { target: { value: '14' } })
  expect(changed.mock.lastCall?.[0].w_filter.angle_tolerance).toBe(14)
  fireEvent.click(screen.getByRole('button', { name: 'Original' }))
  expect(changed.mock.lastCall?.[0].w_filter).toBeUndefined()
  fireEvent.change(screen.getByLabelText('Pattern to backtest'), {
    target: { value: 'screenshot' },
  })
  expect(changed.mock.lastCall?.[0].pattern).toBe('screenshot')
  preview.rerender(<ScreenshotPreview shape={[1, 0.2, 0, 0.3, 1]} onChange={changed} />)
  expect(changed).toHaveBeenLastCalledWith(null)
  await screen.findByText('No clear named pattern')
  expect(visualResearch.search).not.toHaveBeenCalled()
})

it('retains a narrow blue W at native horizontal resolution', () => {
  const width = 48,
    height = 126,
    data = new Uint8ClampedArray(width * height * 4)
  const anchors = [
    [0, 4],
    [18, 111],
    [25, 87],
    [36, 115],
    [47, 52],
  ]
  for (let x = 0; x < width; x++) {
    const j = anchors.findIndex(([k]) => k >= x)
    const [a, b] = anchors[Math.max(0, j - 1)],
      [c, d] = anchors[j]
    const y = Math.round(b + ((d - b) * (x - a)) / (c - a || 1))
    data.set([26, 95, 226, 255], 4 * (y * width + x))
  }
  const trace = extractPath({ width, height, data }, fullCrop, 'auto')!
  expect(trace.shape).toHaveLength(48)
  expect(trace.shape[25] - trace.shape[18]).toBeCloseTo(24 / 111)
  expect(trace.shape[25] - trace.shape[36]).toBeCloseTo(28 / 111)
})

it('checks corrected anchors, blocks invalid edits and restores the exact trace', async () => {
  const changed = vi.fn()
  const shape = [1, 0.05, 0.15, 0, 0.37]
  const detection = {
    pattern: 'screenshot-w',
    pivots: [1, 2, 3],
    geometry: { angles: [-75, 22, -31, 56], depths: [10, 15], points: [] },
  }
  const recognise = vi.mocked(visualResearch.recognise)
  recognise
    .mockResolvedValueOnce([detection])
    .mockResolvedValueOnce([{ ...detection, pivots: [32, 64, 96] }])
    .mockResolvedValueOnce([])
  render(<ScreenshotPreview saved shape={shape} onChange={changed} />)
  const dot = await screen.findByRole('button', { name: 'Move Bounce' })
  fireEvent.keyDown(dot, { key: 'ArrowUp', shiftKey: true })
  expect(changed).toHaveBeenLastCalledWith(null)
  await waitFor(() => expect(changed.mock.lastCall?.[0]?.shape.length).toBe(129))
  const correction = changed.mock.lastCall?.[0].shape
  expect(correction[64]).toBeGreaterThan(shape[2])
  expect(correction[32]).toBeCloseTo(0.05)
  expect(recognise.mock.lastCall?.[0]).toEqual(correction)
  fireEvent.keyDown(dot, { key: 'ArrowRight' })
  await screen.findByText(/Adjust the W before searching/)
  expect(changed).toHaveBeenLastCalledWith(null)
  fireEvent.click(screen.getByText('Reset points'))
  await waitFor(() => expect(changed.mock.lastCall?.[0]?.shape).toEqual(shape))
  expect(visualResearch.search).not.toHaveBeenCalled()
  expect(sampleW([0, 0.25, 0.5, 0.75, 1].map((x) => ({ x, y: 0.5 })))).toEqual([])
})

function image(blue = false) {
  const width = 120,
    height = 80,
    data = new Uint8ClampedArray(width * height * 4)
  for (let x = 0; x < width; x++) {
    if (!blue && x % 6 === 0) continue
    const y = 15 + Math.round(Math.abs(x - 60) * 0.8)
    for (let dy = -2; dy <= 2; dy++) {
      data.set(
        blue ? [22, 56, 220, 255] : x < 60 ? [232, 34, 54, 255] : [32, 160, 130, 255],
        4 * ((y + dy) * width + x),
      )
    }
  }
  return { width, height, data }
}
describe('Pattern input', () => {
  it('recognises a W description', () => {
    expect(parsePattern('W pattern')?.pattern).toBe('double-bottom')
  })
  it('translates relative moves and rejects unknown legs', () => {
    expect(parsePattern('sharp drop, bounce, smaller dip, strong rise')?.shape).toEqual([
      0.8, 0, 0.4, 0.2, 1,
    ])
    expect(parsePattern('fall then high volume then rise')).toBeNull()
  })
  it('understands names, a description and a relative series', () => {
    for (const t of templates) expect(parsePattern(t.label)?.pattern).toBe(t.pattern)
    for (const phrase of [
      'inverted head & shoulders on 9 min',
      'head and shoulders inverted',
      'Three dips with the middle one deepest',
      'lower low then higher low and a breakout',
    ]) {
      expect(parsePattern(phrase)?.pattern).toBe('inverse-head-shoulders')
    }
    expect(parsePattern('12, 11, 10, 13, 14')?.shape).toEqual([0.5, 0.25, 0, 0.75, 1])
    for (const text of [
      '1 1 1 1 1',
      'not a double bottom',
      '3 green candles',
      '2 3 8',
      '12x 3 2 4 5',
    ])
      expect(parsePattern(text)).toBeNull()
  })
  it('retains price orientation, uses the crop, and rejects blank or wrong-colour content', () => {
    const pixels = image()
    const path = extractPath(pixels, fullCrop, 'auto')!
    expect(path.shape[15]).toBeGreaterThan(0.85)
    expect(path.shape[0]).toBeLessThan(0.15)
    expect(extractPath(pixels, { ...fullCrop, right: 0.5 }, 'candles')?.shape.at(-1)).toBe(1)
    expect(extractPath(pixels, fullCrop, 'line')).toBeNull()
    expect(extractPath(image(true), fullCrop, 'line')).not.toBeNull()
    pixels.data.fill(0)
    expect(extractPath(pixels, fullCrop, 'auto')).toBeNull()
  })
  it('clears the query after unknown input, switching modes or an invalid file', async () => {
    const changed = vi.fn()
    const user = userEvent.setup()
    render(<PatternInput onChange={changed} />)
    expect(changed.mock.lastCall?.[0].pattern).toBe('inverse-head-shoulders')
    fireEvent.change(screen.getByLabelText('Describe a shape'), {
      target: { value: 'vague request' },
    })
    expect(changed).toHaveBeenLastCalledWith(null)
    await user.click(screen.getByText('Double top'))
    expect(changed.mock.lastCall?.[0].pattern).toBe('double-top')
    await user.click(screen.getByRole('tab', { name: 'Screenshot' }))
    expect(changed).toHaveBeenLastCalledWith(null)
    fireEvent.change(screen.getByLabelText('Chart screenshot'), {
      target: { files: [new File(['foo'], 'doc.txt', { type: 'text/plain' })] },
    })
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('8 MB'))
    expect(changed).toHaveBeenLastCalledWith(null)
  })
})
it.each(['upload', 'paste', 'clipboard item'])(
  'handles %s locally and releases decoded images',
  async (source) => {
    const file = new File(['screenshot'], 'private.png', { type: 'image/png' })
    const close = vi.fn()
    vi.stubGlobal('createImageBitmap', vi.fn().mockResolvedValue({ width: 120, height: 80, close }))
    const ctx = {
      getImageData: () => image(),
      drawImage: vi.fn(),
      putImageData: vi.fn(),
      beginPath: vi.fn(),
      rect: vi.fn(),
      fill: vi.fn(),
      strokeRect: vi.fn(),
      lineTo: vi.fn(),
      stroke: vi.fn(),
    }
    const getContext = vi
      .spyOn(HTMLCanvasElement.prototype, 'getContext')
      .mockReturnValue(ctx as unknown as CanvasRenderingContext2D)
    try {
      const changed = vi.fn()
      const user = userEvent.setup()
      render(<PatternInput onChange={changed} />)
      await user.click(screen.getByRole('tab', { name: 'Screenshot' }))
      const input = screen.getByLabelText('Chart screenshot')
      if (source === 'upload') await user.upload(input, file)
      else {
        expect(fireEvent.paste(document, { clipboardData: { files: [], items: [] } })).toBe(true)
        const clipboardData =
          source === 'paste'
            ? { files: [file] }
            : { items: [{ kind: 'file', type: 'image/png', getAsFile: () => file }] }
        expect(fireEvent.paste(document, { clipboardData })).toBe(false)
      }
      await waitFor(() =>
        expect(changed).toHaveBeenLastCalledWith({
          pattern: 'screenshot',
          label: 'Chart screenshot',
          shape: expect.any(Array),
        }),
      )
      expect(close).toHaveBeenCalledOnce()
      getContext.mockReturnValueOnce(null)
      await user.upload(input, file)
      await screen.findByRole('alert')
      expect(changed).toHaveBeenLastCalledWith(null)
      expect(close).toHaveBeenCalledTimes(2)
      await user.click(screen.getByRole('tab', { name: 'Describe' }))
      expect(fireEvent.paste(document, { clipboardData: { files: [file] } })).toBe(true)
      expect(createImageBitmap).toHaveBeenCalledTimes(2)
    } finally {
      vi.unstubAllGlobals()
      getContext.mockRestore()
    }
  },
)
