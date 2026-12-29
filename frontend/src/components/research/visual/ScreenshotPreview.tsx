import { useEffect, useLayoutEffect, useState } from 'react'
import { visualResearch, type WGeometry, type WFilter } from '@/api/visualResearch'
import { deeperW, WControls } from './WGeometry'
import { WEditor, type ChartSource } from './WEditor'
import { type PatternQuery, screenshotRules } from './shape'

type Detection = { pattern: string; pivots: number[]; geometry?: WGeometry }

function MarkedTrace({ shape, match }: { shape: number[]; match?: Detection }) {
  const low = Math.min(...shape)
  const range = Math.max(...shape) - low || 1
  const x = (i: number) => 14 + (292 * i) / (shape.length - 1)
  const height = match?.geometry ? 292 : 93
  const y = (i: number) => 16 + height - (height * (shape[i] - low)) / range
  const labels = match ? screenshotRules[match.pattern].marks : []
  return (
    <div className="rounded-md border bg-background p-2">
      <svg
        viewBox={'0 0 320 ' + (height + 33)}
        className="block w-full max-h-72"
        role="img"
        aria-label={'Extracted trace' + (match ? ' · ' + labels.join(', ') : '')}
      >
        {[16, 16 + height / 3, 16 + (height * 2) / 3, 16 + height].map((row) => (
          <path key={row} d={'M10 ' + row + 'H310'} stroke="currentColor" opacity=".09" />
        ))}
        {match && ['screenshot-w', 'screenshot-m'].includes(match.pattern) && (
          <path
            d={'M' + x(match.pivots[0]) + ' ' + y(match.pivots[1]) + 'H306'}
            stroke="#c5781a"
            strokeDasharray="4 3"
          />
        )}
        <polyline
          points={shape.map((_, i) => [x(i), y(i)]).join(' ')}
          stroke="currentColor"
          className="text-teal-600 dark:text-teal-400"
          fill="none"
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
        {match?.pivots.map((i, j) => (
          <g key={i}>
            <circle cx={x(i)} cy={y(i)} r="8.5" stroke="white" fill="#92400e" />
            <text
              x={x(i)}
              y={y(i) + 3.6}
              textAnchor="middle"
              fill="white"
              fontSize="10.5"
              fontWeight="bold"
            >
              {j + 1}
            </text>
          </g>
        ))}
      </svg>
      {match && (
        <ol className="flex flex-wrap gap-x-3 gap-y-1 justify-center text-xs">
          {labels.map((mark, i) => (
            <li key={mark} className="flex items-center gap-1">
              <span className="rounded-full bg-amber-800 text-white text-center size-4">
                {i + 1}
              </span>
              {mark}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

export function ScreenshotPreview({
  shape,
  onChange,
  saved = false,
  initialFilter = deeperW,
  initialPattern,
  source,
}: {
  shape: number[]
  onChange: (value: PatternQuery | null) => void
  saved?: boolean
  initialFilter?: WFilter | null
  initialPattern?: string
  source?: ChartSource
}) {
  const [limits, setLimits] = useState<WFilter | undefined>(initialFilter ?? undefined)
  const [result, setResult] = useState<{
    shape: number[]
    matches: Detection[]
    failed?: boolean
  }>()
  const [override, choose] = useState(initialPattern ?? 'auto')
  const [retry, again] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => {
      visualResearch
        .recognise(shape, controller.signal)
        .then((matches) => {
          if (!controller.signal.aborted) setResult({ shape, matches })
        })
        .catch(() => {
          if (!controller.signal.aborted) setResult({ shape, matches: [], failed: true })
        })
    }, 150)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [shape, retry])
  const ready = result?.shape === shape
  const matches = ready ? result.matches : []
  const detected = matches.length === 1 ? matches[0] : undefined
  const selected = override === 'auto' ? (detected?.pattern ?? 'screenshot') : override
  const rule = screenshotRules[selected]
  const matched = matches.find((m) => m.pattern === selected)
  const [edit, setEdit] = useState<number[] | null>(null)
  const [checked, check] = useState<{ prices: number[]; geometry?: WGeometry; failed?: boolean }>()
  const active = selected === 'screenshot-w' ? edit : null
  useEffect(() => {
    if (!active) return
    const controller = new AbortController()
    const timer = setTimeout(() => {
      if (!active.length) {
        check({ prices: active })
        return
      }
      visualResearch
        .recognise(active, controller.signal)
        .then((hits) => {
          if (!controller.signal.aborted)
            check({
              prices: active,
              geometry: hits.find((m) => m.pattern === 'screenshot-w')?.geometry,
            })
        })
        .catch(() => {
          if (!controller.signal.aborted) check({ prices: active, failed: true })
        })
    }, 120)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [active, retry])
  const geometry = active
    ? checked?.prices === active
      ? checked.geometry
      : undefined
    : matched?.geometry
  const waiting = !ready || (result.failed && override === 'auto') || (!!active && !geometry)
  useLayoutEffect(() => {
    onChange(
      waiting
        ? null
        : {
            pattern: selected,
            label: active
              ? 'W · Edited screenshot'
              : rule
                ? rule.name + ' · Chart screenshot'
                : 'Chart screenshot',
            shape: active ?? shape,
            ...(geometry && limits ? { w_filter: limits } : {}),
          },
    )
  }, [shape, selected, rule, waiting, onChange, geometry, limits, active])
  const title = !ready
    ? 'Reading the shape…'
    : result.failed
      ? 'Recognition unavailable'
      : detected
        ? screenshotRules[detected.pattern].name
        : matches.length
          ? 'Several possible patterns'
          : 'No clear named pattern'
  return (
    <section
      className="rounded-lg bg-muted/50 p-3 space-y-2 text-sm"
      aria-label={saved ? 'Saved trace preview' : 'Screenshot preview'}
    >
      <div role="status">
        <h3 className="text-base font-semibold">{active ? 'W · Edited' : (rule?.name ?? title)}</h3>
        {matches.length > 1 && (
          <p>{matches.map((m) => screenshotRules[m.pattern].name).join(' or ')}</p>
        )}
      </div>
      {ready && selected === 'screenshot-w' ? (
        <WEditor
          shape={shape}
          source={source}
          pivots={
            matched?.pivots ?? [0.25, 0.5, 0.75].map((f) => Math.round((shape.length - 1) * f))
          }
          onEdit={setEdit}
        />
      ) : (
        <MarkedTrace shape={shape} match={matched ?? detected} />
      )}
      {active && !geometry && (
        <p role="status" className="text-xs font-medium text-amber-800 dark:text-amber-300">
          {checked?.prices !== active ? (
            'Checking edited W…'
          ) : checked.failed ? (
            <>
              Could not verify the correction.{' '}
              <button className="underline" type="button" onClick={() => again((n) => n + 1)}>
                Retry
              </button>
            </>
          ) : (
            'Adjust the W before searching. Keep the two lows at similar heights in opposite halves, with a clear bounce below the start and end.'
          )}
        </p>
      )}
      {ready && (
        <>
          {result.failed && (
            <p>
              Choose a rule or{' '}
              <button
                type="button"
                className="underline"
                onClick={() => {
                  setResult(undefined)
                  again((n) => n + 1)
                }}
              >
                try detection again
              </button>
              .
            </p>
          )}
          <details className="text-xs space-y-2">
            <summary className="cursor-pointer">
              {rule ? 'Change pattern' : 'Choose pattern · overall shape'}
            </summary>
            <label className="block text-xs font-medium">
              Pattern to backtest
              <select
                className="mt-1 w-full rounded-md border h-9 bg-background px-1 text-sm"
                value={override}
                onChange={(e) => {
                  choose(e.target.value)
                  if (
                    e.target.value !== 'screenshot-w' &&
                    !(e.target.value === 'auto' && detected?.pattern === 'screenshot-w')
                  )
                    setEdit(null)
                }}
              >
                <option value="auto">
                  Auto ·{' '}
                  {result.failed
                    ? 'Unavailable'
                    : detected
                      ? screenshotRules[detected.pattern].name
                      : 'Overall shape'}
                </option>
                <option value="screenshot">Overall shape only</option>
                {Object.entries(screenshotRules).map(([id, r]) => (
                  <option key={id} value={id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </label>
            {!waiting && (
              <div className="text-xs space-y-1">
                {rule && !matched && !active && (
                  <p className="font-medium text-amber-800 dark:text-amber-300">
                    Manual choice · this rule was not detected in the trace.
                  </p>
                )}
                <p>
                  {rule?.explanation ??
                    'Search by overall shape without requiring a named pattern.'}
                </p>
              </div>
            )}
          </details>
          {geometry && (
            <WControls reference={geometry} value={limits} change={setLimits} edited={!!active} />
          )}
        </>
      )}
    </section>
  )
}
