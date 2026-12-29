import { ImagePlus, TextCursorInput } from 'lucide-react'
import { type PointerEvent, useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import {
  type Crop,
  extractPath,
  fullCrop,
  parsePattern,
  type PatternQuery,
  templates,
} from './shape'
import { ScreenshotPreview } from './ScreenshotPreview'
import { deeperW, WControls } from './WGeometry'

export type { PatternQuery }

type Props = { onChange: (query: PatternQuery | null) => void; initial?: PatternQuery }

async function readChart(file: File) {
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 8 * 1024 * 1024)
    throw Error('Choose a PNG, JPEG or WebP chart up to 8 MB.')
  const image = await createImageBitmap(file)
  try {
    const scale = Math.min(1, 1400 / Math.max(image.width, image.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(image.width * scale))
    canvas.height = Math.max(1, Math.round(image.height * scale))
    const ctx = canvas.getContext('2d')
    if (!ctx) throw Error('This browser could not read the chart.')
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
    return ctx.getImageData(0, 0, canvas.width, canvas.height)
  } finally {
    image.close()
  }
}

function point(e: PointerEvent<HTMLCanvasElement>) {
  const b = e.currentTarget.getBoundingClientRect()
  const clamp = (v: number) => Math.min(1, Math.max(v, 0))
  return { x: clamp((e.clientX - b.left) / b.width), y: clamp((e.clientY - b.top) / b.height) }
}
function area(a: { x: number; y: number }, b: { x: number; y: number }): Crop {
  return {
    left: Math.min(a.x, b.x),
    top: Math.min(a.y, b.y),
    right: Math.max(a.x, b.x),
    bottom: Math.max(a.y, b.y),
  }
}

function ChartInput({ onChange, initial }: Props) {
  const [image, setImage] = useState<ImageData | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const [crop, setCrop] = useState(fullCrop)
  const [mode, setMode] = useState<'auto' | 'line' | 'candles'>('auto')
  const [draft, setDraft] = useState<Crop | null>(null)
  const anchor = useRef<{ x: number; y: number } | null>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const picker = useRef<HTMLInputElement>(null)
  const active = useRef(0)
  const trace = useMemo(() => (image ? extractPath(image, crop, mode) : null), [image, crop, mode])
  const saved = initial && !image && !pending
  useEffect(
    () => () => {
      active.current++
    },
    [],
  )
  useEffect(() => {
    if (!trace && !saved) onChange(null)
  }, [onChange, trace, saved])
  useEffect(() => {
    if (!canvas.current || !image) return
    const ctx = canvas.current.getContext('2d')
    if (!ctx) return
    const { width: w, height: h } = image
    ctx.putImageData(image, 0, 0)
    const { left, right, top, bottom } = draft ?? crop
    ctx.beginPath()
    ctx.rect(0, 0, w, h)
    ctx.rect(left * w, top * h, (right - left) * w, (bottom - top) * h)
    ctx.fillStyle = 'rgba(12,17,31,.6)'
    ctx.fill('evenodd')
    ctx.lineWidth = Math.max(1, w / 440)
    ctx.strokeStyle = '#3888ff'
    ctx.strokeRect(left * w, top * h, (right - left) * w, (bottom - top) * h)
    if (!trace || draft) return
    ctx.beginPath()
    for (const p of trace.points) ctx.lineTo(p.x, p.y)
    ctx.strokeStyle = '#19172a'
    ctx.lineWidth = Math.max(3, w / 110)
    ctx.stroke()
    ctx.lineWidth = Math.max(1.5, w / 230)
    ctx.strokeStyle = '#ffda36'
    ctx.stroke()
  }, [image, crop, draft, trace])
  const load = useCallback(async (file: File) => {
    const request = ++active.current
    setPending(true)
    setError('')
    setImage(null)
    setCrop(fullCrop)
    setDraft(null)
    anchor.current = null
    try {
      const result = await readChart(file)
      if (active.current === request) setImage(result)
    } catch (e) {
      if (active.current === request)
        setError(
          e instanceof Error && !(e instanceof DOMException)
            ? e.message
            : 'Cannot decode this image. Try another PNG or JPEG.',
        )
    } finally {
      if (active.current === request) setPending(false)
    }
  }, [])
  useEffect(() => {
    function paste(event: ClipboardEvent) {
      const data = event.clipboardData
      if (!data || event.defaultPrevented || picker.current?.matches(':disabled')) return
      const file =
        Array.from(data.files ?? []).find((f) => f.type.startsWith('image/')) ??
        Array.from(data.items ?? [])
          .find((item) => item.kind === 'file' && item.type.startsWith('image/'))
          ?.getAsFile()
      if (!file) return
      event.preventDefault()
      void load(file)
    }
    document.addEventListener('paste', paste)
    return () => document.removeEventListener('paste', paste)
  }, [load])
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <p className="text-xs">
          <kbd className="rounded border bg-muted px-1.5 py-0.5">Ctrl + V</kbd> to paste{' '}
          {saved || image ? 'a new chart' : 'a chart'}
        </p>
        <Button
          variant="outline"
          size="sm"
          type="button"
          disabled={pending}
          onClick={() => picker.current?.click()}
        >
          Choose file
        </Button>
      </div>
      <Input
        ref={picker}
        className="hidden"
        aria-label="Chart screenshot"
        type="file"
        disabled={pending}
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => {
          const file = e.target.files?.[0]
          e.target.value = ''
          if (file) void load(file)
        }}
      />
      {!image && !saved && (
        <p className="text-xs text-muted-foreground">
          PNG, JPEG or WebP up to 8 MB. Only the shape is saved.
        </p>
      )}
      {saved && (
        <ScreenshotPreview
          saved
          shape={initial.shape}
          onChange={onChange}
          initialFilter={initial.w_filter ?? null}
          initialPattern={initial.pattern}
        />
      )}
      {pending && <p role="status">Reading chart…</p>}
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      {image && (
        <>
          <details className="text-xs space-y-2" open={!trace}>
            <summary className="cursor-pointer">Crop or adjust chart colours</summary>
            <p className="text-sm">
              Drag over the price pattern only. Leave out indicators, volume and candles after the
              signal.
            </p>
            <canvas
              ref={canvas}
              width={image.width}
              height={image.height}
              aria-label="Crop the price chart. Yellow shows the detected price path."
              className="block mx-auto max-w-full max-h-80 touch-none cursor-crosshair rounded-md"
              style={{ width: '100%', maxWidth: (320 * image.width) / image.height }}
              onPointerDown={(e) => {
                if (!e.isPrimary) return
                e.currentTarget.setPointerCapture(e.pointerId)
                anchor.current = point(e)
              }}
              onPointerMove={(e) => {
                if (e.isPrimary && anchor.current) setDraft(area(anchor.current, point(e)))
              }}
              onPointerUp={(e) => {
                if (!e.isPrimary || !anchor.current) return
                const next = area(anchor.current, point(e))
                anchor.current = null
                setDraft(null)
                if (next.right - next.left > 0.01 && next.bottom - next.top > 0.01) setCrop(next)
              }}
              onLostPointerCapture={() => {
                anchor.current = null
                setDraft(null)
              }}
            />
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Chart colours"
                className="h-8 rounded-md border bg-background px-2 text-sm"
                value={mode}
                onChange={(e) => setMode(e.target.value as typeof mode)}
              >
                <option value="auto">All chart colours</option>
                <option value="candles">Red / green candles</option>
                <option value="line">Blue line</option>
              </select>
              <Button type="button" variant="outline" size="sm" onClick={() => setCrop(fullCrop)}>
                Reset crop
              </Button>
            </div>
            <details className="text-xs text-muted-foreground">
              <summary className="cursor-pointer">Adjust crop edges by percentage</summary>
              <div className="mt-2 grid grid-cols-2 gap-2">
                {(['left', 'right', 'top', 'bottom'] as const).map((edge) => (
                  <label key={edge} className="capitalize">
                    {edge} · {Math.round(crop[edge] * 100)}%
                    <input
                      className="block w-full"
                      type="range"
                      min={
                        edge === 'right'
                          ? Math.ceil(crop.left * 100)
                          : edge === 'bottom'
                            ? Math.ceil(crop.top * 100)
                            : 0
                      }
                      max={
                        edge === 'left'
                          ? Math.floor(crop.right * 100)
                          : edge === 'top'
                            ? Math.floor(crop.bottom * 100)
                            : 100
                      }
                      value={Math.round(crop[edge] * 100)}
                      onChange={(e) => setCrop({ ...crop, [edge]: Number(e.target.value) / 100 })}
                    />
                  </label>
                ))}
              </div>
            </details>
            <p role="status" className="text-xs text-muted-foreground">
              {trace
                ? 'Check that the yellow line follows the price. Refine the crop or colour filter if it picks up annotations. The trace estimates shape only.'
                : 'No clear trace. Crop closer around coloured candles or a coloured line, or change the colour filter.'}
            </p>
          </details>
          {trace && (
            <ScreenshotPreview
              key={[mode, crop.left, crop.top, crop.right, crop.bottom, ...trace.shape].join(',')}
              source={{ image, crop, points: trace.points }}
              shape={trace.shape}
              onChange={onChange}
            />
          )}
        </>
      )}
    </div>
  )
}

export function PatternInput({ onChange, initial }: Props) {
  const screenshot = initial?.pattern.startsWith('screenshot') ? initial : undefined
  const [limits, setLimits] = useState<typeof deeperW | undefined>(
    initial?.pattern === 'double-bottom' ? initial.w_filter : deeperW,
  )
  const [mode, setMode] = useState(screenshot ? 'image' : 'description')
  const [text, setText] = useState(
    initial?.pattern === 'custom'
      ? initial.shape.join(', ')
      : (templates.find((t) => t.pattern === initial?.pattern)?.label ?? templates[0].label),
  )
  const query = useMemo(() => parsePattern(text), [text])
  const id = useId()
  const notify = useRef(onChange)
  useEffect(() => {
    notify.current = onChange
  }, [onChange])
  useEffect(() => {
    if (mode === 'description')
      notify.current(
        query?.pattern === 'double-bottom' && limits ? { ...query, w_filter: limits } : query,
      )
  }, [mode, query, limits])
  const report = useMemo(() => (q: PatternQuery | null) => notify.current(q), [])
  return (
    <Tabs value={mode} onValueChange={setMode}>
      <TabsList className="w-full">
        <TabsTrigger value="description">
          <TextCursorInput />
          Describe
        </TabsTrigger>
        <TabsTrigger value="image">
          <ImagePlus />
          Screenshot
        </TabsTrigger>
      </TabsList>
      <TabsContent value="description" className="mt-2 space-y-2.5">
        <label htmlFor={id} className="text-sm font-medium">
          Describe a shape
        </label>
        <Textarea
          id={id}
          rows={2}
          className="min-h-16 resize-y"
          value={text}
          maxLength={500}
          onChange={(e) => setText(e.target.value)}
          placeholder="Two similar lows, then a breakout"
        />
        <div className="flex flex-wrap gap-1.5">
          {templates.map((t) => (
            <button
              key={t.pattern}
              type="button"
              aria-pressed={t.pattern === query?.pattern}
              className="rounded-full border px-2.5 py-1 text-xs hover:bg-muted aria-pressed:border-primary/40 aria-pressed:bg-primary/10 aria-pressed:text-primary"
              onClick={() => setText(t.label)}
            >
              {t.label}
            </button>
          ))}
        </div>
        <p role="status" className="text-xs text-muted-foreground">
          {query ? 'Using ' + query.label + '. ' : 'No recognised shape yet. '}
          Names select templates. Extra rules like volume or timing are ignored. For a custom shape,
          try “sharp drop, bounce, smaller dip, strong rise” or enter 5–64 prices.
        </p>
        {query?.pattern === 'double-bottom' && <WControls value={limits} change={setLimits} />}
      </TabsContent>
      <TabsContent value="image" className="mt-2">
        <ChartInput onChange={report} initial={screenshot} />
      </TabsContent>
    </Tabs>
  )
}
