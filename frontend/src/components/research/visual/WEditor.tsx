import { useEffect, useMemo, useRef, useState } from 'react'
import type { Crop } from './shape'

type Point = { x: number; y: number }
export type ChartSource = { image: ImageData; crop: Crop; points: Point[] }
const names = ['Start', 'Low 1', 'Bounce', 'Low 2', 'End']
const marks = ['S', '1', '2', '3', 'E']
const clamp = (n: number, low = 0, high = 1) => Math.max(low, Math.min(n, high))

// Sample the edited four straight legs on an even time grid. Snap the
// interior anchors to that same grid so no extremum lands between samples.
export function sampleW(handles: Point[]) {
  const steps = 128
  const width = handles[4].x - handles[0].x
  const xs = handles.map((p) => Math.round((steps * (p.x - handles[0].x)) / width))
  const top = Math.min(...handles.map((p) => p.y))
  const height = Math.max(...handles.map((p) => p.y)) - top
  if (!height || width <= 0 || xs.some((v, i) => i && v <= xs[i - 1])) return []
  const levels = handles.map((p) => 1 - (p.y - top) / height)
  return Array.from({ length: steps + 1 }, (_, i) => {
    const b = xs.findIndex((x) => x >= i)
    if (xs[b] === i) return levels[b]
    const t = (i - xs[b - 1]) / (xs[b] - xs[b - 1])
    return clamp((1 - t) * levels[b - 1] + t * levels[b])
  })
}

function background(source: ChartSource) {
  const { image, crop } = source
  const x = Math.round(crop.left * image.width),
    y = Math.round(crop.top * image.height)
  return {
    x,
    y,
    width: Math.round(crop.right * image.width) - x,
    height: Math.round(crop.bottom * image.height) - y,
  }
}

export function WEditor({
  shape,
  pivots,
  source,
  onEdit,
  disabled,
}: {
  shape: number[]
  pivots: number[]
  source?: ChartSource
  onEdit: (prices: number[] | null) => void
  disabled?: boolean
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const plot = useRef<HTMLDivElement>(null)
  const drag = useRef<{ index: number; id: number; from: Point[]; x: number; y: number } | null>(
    null,
  )
  const [draft, setDraft] = useState<Point[] | null>(null)
  const [history, save] = useState<Point[][]>([])
  const rect = source && background(source)
  const trace = useMemo(() => {
    if (!source)
      return shape.map((price, i) => ({ x: i / (shape.length - 1), y: 0.08 + 0.84 * (1 - price) }))
    const box = background(source)
    return source.points.map((p) => ({
      x: (p.x - box.x) / box.width,
      y: (p.y - box.y) / box.height,
    }))
  }, [shape, source])
  const original = [0, ...pivots, shape.length - 1].map((i) => trace[i])
  const handles = draft ?? history.at(-1) ?? original
  const edited = !!draft || history.length > 0
  const ratio = rect ? rect.width / rect.height : 1
  useEffect(() => {
    if (!source || !canvas.current) return
    const box = background(source)
    canvas.current.getContext('2d')?.putImageData(source.image, -box.x, -box.y)
  }, [source])
  const commit = (next: Point[]) => {
    save([...history.slice(-39), next])
    onEdit(sampleW(next))
  }
  const restore = (entries: Point[][]) => {
    save(entries)
    const last = entries.at(-1)
    onEdit(last ? sampleW(last) : null)
  }
  function moved(from: Point[], i: number, dx: number, dy: number) {
    const gap = Math.min(0.025, (from[4].x - from[0].x) / 12)
    const x = clamp(from[i].x + dx, i ? from[i - 1].x + gap : 0, i < 4 ? from[i + 1].x - gap : 1)
    return from.map((p, j) => (i === j ? { x, y: clamp(p.y + dy) } : p))
  }
  function move(id: number, x: number, y: number) {
    const d = drag.current
    const bounds = plot.current?.getBoundingClientRect()
    if (!d || d.id !== id || !bounds?.width || !bounds.height) return null
    return moved(d.from, d.index, (x - d.x) / bounds.width, (y - d.y) / bounds.height)
  }
  const points = (path: Point[]) => path.map((p) => [100 * p.x, 100 * p.y]).join(' ')
  return (
    <div className="space-y-2 rounded-lg border bg-background p-3 text-xs">
      <div className="flex items-center justify-between gap-1 flex-wrap">
        <b>Drag the dots to adjust</b>
        <div className="flex gap-3">
          <button
            type="button"
            className="underline disabled:opacity-40"
            disabled={!history.length}
            onClick={() => restore(history.slice(0, -1))}
          >
            Undo
          </button>
          <button
            type="button"
            className="underline disabled:opacity-40"
            disabled={!history.length}
            onClick={() => restore([])}
          >
            Reset points
          </button>
        </div>
      </div>
      <div className="px-2 py-4">
        <div
          ref={plot}
          className="relative mx-auto w-full rounded bg-muted select-none"
          style={{ aspectRatio: ratio, maxWidth: Math.max(168, Math.min(440, ratio * 485)) }}
        >
          {rect && (
            <canvas
              aria-hidden="true"
              ref={canvas}
              width={rect.width}
              height={rect.height}
              className="absolute inset-0 h-full w-full rounded"
            />
          )}
          <svg
            aria-label="W turning points"
            role="img"
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            className="absolute inset-0 h-full w-full overflow-visible"
          >
            <path
              d={'M0 ' + 100 * handles[2].y + 'H100'}
              stroke="#d97706"
              strokeDasharray="4 4"
              vectorEffect="non-scaling-stroke"
            />
            {edited && (
              <polyline
                points={points(trace)}
                fill="none"
                stroke={source ? 'white' : 'currentColor'}
                strokeDasharray="3 3"
                opacity=".6"
                strokeWidth="1.5"
                vectorEffect="non-scaling-stroke"
              />
            )}
            <polyline
              points={points(edited ? handles : trace)}
              fill="none"
              stroke={source ? '#ffdf36' : '#0d9488'}
              strokeWidth="2.5"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          {handles.map((p, i) => (
            <button
              key={i}
              type="button"
              disabled={disabled}
              aria-label={'Move ' + names[i]}
              title={names[i] + ' · drag or use arrow keys'}
              className="absolute size-6 -translate-x-1/2 -translate-y-1/2 rounded-full touch-none cursor-grab active:cursor-grabbing border-2 border-white text-white font-semibold shadow-md focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:z-10"
              style={{
                left: 100 * p.x + '%',
                top: 100 * p.y + '%',
                backgroundColor: i === 0 || i === 4 ? '#334155' : '#92400e',
              }}
              onPointerDown={(e) => {
                if (!e.isPrimary || e.button !== 0 || drag.current) return
                e.currentTarget.setPointerCapture(e.pointerId)
                drag.current = {
                  index: i,
                  id: e.pointerId,
                  from: handles,
                  x: e.clientX,
                  y: e.clientY,
                }
              }}
              onPointerMove={(e) => {
                const next = move(e.pointerId, e.clientX, e.clientY)
                if (next) setDraft(next)
              }}
              onPointerUp={(e) => {
                const next = move(e.pointerId, e.clientX, e.clientY)
                const d = drag.current
                if (!next || !d) return
                drag.current = null
                setDraft(null)
                if (next[i].x !== d.from[i].x || next[i].y !== d.from[i].y) commit(next)
              }}
              onLostPointerCapture={(e) => {
                if (drag.current?.id === e.pointerId) {
                  drag.current = null
                  setDraft(null)
                }
              }}
              onKeyDown={(e) => {
                const step = e.shiftKey ? 0.05 : 0.01
                const dx = e.key === 'ArrowRight' ? step : e.key === 'ArrowLeft' ? -step : 0
                const dy = e.key === 'ArrowDown' ? step : e.key === 'ArrowUp' ? -step : 0
                if (!dx && !dy) return
                e.preventDefault()
                commit(moved(handles, i, dx, dy))
              }}
            >
              {marks[i]}
            </button>
          ))}
        </div>
      </div>
      <ol className="flex flex-wrap justify-center gap-x-3 gap-y-1">
        {names.slice(1, 4).map((name, i) => (
          <li key={name}>
            <b>{i + 1}</b> <span>{name}</span>
          </li>
        ))}
      </ol>
      {edited && (
        <p className="text-muted-foreground">Solid line · your edit. Dashed line · original.</p>
      )}
    </div>
  )
}
