import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { visualResearch, type VisualRun } from '@/api/visualResearch'
import VisualPatterns from './VisualPatterns'

vi.mock('@/api/visualResearch', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/api/visualResearch')>()),
  visualResearch: { overview: vi.fn(), recognise: vi.fn(), reopen: vi.fn(), search: vi.fn() },
}))

it('keeps just one editor across past searches, backtests and changes to the active W', async () => {
  const series = { symbol: 'NIFTY', exchange: 'NSE_INDEX', first: '2025-01-02', last: '2025-01-31' }
  const query = {
    ...series,
    window: 16,
    horizon: 6,
    interval: 9,
    mode: 'line' as const,
    threshold: 80,
    pattern: 'screenshot-w',
    label: 'W',
    shape: [1, 0.05, 0.15, 0, 0.37],
    w_filter: { angle_tolerance: 25, min_depth: 25 },
  }
  const results = {
    mode: 'line' as const,
    sessions: 10,
    excluded_sessions: 0,
    matches: 0,
    count: 0,
    examples: [],
    first_date: null,
    last_date: null,
    bars: 0,
    up: 0,
    up_pct: null,
    mean_pct: null,
    median_pct: null,
    baseline_pct: null,
    baseline_up_pct: null,
    mean_path_pct: [],
  }
  const saved = (id: string): VisualRun => ({
    id,
    label: 'W ' + id,
    created_at: 12,
    source: 'Test',
    input_sha256: 'test',
    rows: 30,
    results,
    query: { ...query, interval: id === 'a' ? 9 : 5 },
  })
  vi.mocked(visualResearch.overview).mockResolvedValue({
    series: [series],
    source: 'Test',
    recent: [saved('a'), saved('b')],
  })
  vi.mocked(visualResearch.reopen).mockImplementation(async (id) => saved(id))
  vi.mocked(visualResearch.recognise).mockResolvedValue([
    {
      pattern: 'screenshot-w',
      pivots: [1, 2, 3],
      geometry: { angles: [-75, 22, -31, 56], depths: [10, 15], points: [] },
    },
  ])
  vi.mocked(visualResearch.search).mockImplementation(async (query) => ({ ...saved('c'), query }))
  render(<VisualPatterns />)
  const history = await screen.findByLabelText('Saved searches')
  for (const id of ['a', 'b', 'a', 'b', 'a']) {
    fireEvent.change(history, { target: { value: id } })
    await waitFor(() =>
      expect((screen.getByLabelText('Candle interval') as HTMLSelectElement).value).toBe(
        id === 'a' ? '9' : '5',
      ),
    )
    await screen.findByRole('button', { name: 'Move Bounce' })
    expect(screen.getAllByText('Advanced matching', { exact: false })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: /Run backtest/ })).toHaveLength(1)
  }
  const bounce = screen.getByRole('button', { name: 'Move Bounce' })
  fireEvent.keyDown(bounce, { key: 'ArrowUp' })
  await screen.findByText(/previous results/)
  const submit = screen.getByRole('button', { name: /Run backtest/ })
  await waitFor(() => expect((submit as HTMLButtonElement).disabled).toBe(false))
  fireEvent.click(submit)
  await waitFor(() => expect(visualResearch.search).toHaveBeenCalledOnce())
  expect(vi.mocked(visualResearch.search).mock.calls[0][0].shape).toHaveLength(129)
  await waitFor(() => expect(screen.queryByText(/previous results/)).toBeNull())
  expect(screen.getByRole('button', { name: 'Move Bounce' })).toBe(bounce)
  expect(screen.queryByText(/Recheck and save/)).toBeNull()
})
