import { useState } from 'react'
import { ChevronLeft, ChevronRight, RotateCcw } from 'lucide-react'
import {
  modeNames,
  type Example,
  type VisualRun,
  type ModeResult,
  type RecognitionMode,
} from '@/api/visualResearch'
import { Button } from '@/components/ui/button'
import { screenshotRules } from './shape'
import { WComparison } from './WGeometry'

const pct = (n: number | null, d = 3) =>
  n === null ? '—' : (n > 0 && d === 3 ? '+' : '') + n.toFixed(d) + '%'

export function Trace({ prices }: { prices: number[] }) {
  const min = Math.min(...prices),
    range = Math.max(...prices) - min || 1
  const coords = prices.map((v, i) => [
    6 + (288 * i) / (prices.length - 1),
    57 - (50 * (v - min)) / range,
  ])
  return (
    <svg viewBox="0 0 300 64" aria-label="Price shape" role="img" className="w-full max-h-24">
      {[8, 32, 56].map((y) => (
        <line key={y} x1="0" x2="300" y1={y} y2={y} stroke="currentColor" opacity=".1" />
      ))}
      <polyline
        points={coords.join(' ')}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinejoin="round"
        className="text-teal-600 dark:text-teal-400"
      />
    </svg>
  )
}

function Replay({
  event: e,
  interval,
  mode,
  pattern,
}: {
  event: Example
  interval: number
  mode: RecognitionMode
  pattern: string
}) {
  const [shown, set] = useState(0)
  const total = e.candles.length - e.split
  const bars = e.candles.slice(0, e.split + shown)
  const lo = Math.min(...bars.map((x) => x[mode === 'line' ? 3 : 2])),
    hi = Math.max(...bars.map((x) => x[mode === 'line' ? 3 : 1]))
  const mirrored = pattern === 'screenshot-m' || pattern === 'screenshot-hs'
  const wicks =
    mode === 'candle' &&
    ['inverse-head-shoulders', 'double-bottom', 'screenshot-w', 'screenshot-m'].includes(pattern)
  const peak = wicks ? (mirrored ? 2 : 1) : 3
  const dx = 610 / e.candles.length
  const x = (i: number) => 14 + (i + 0.5) * dx
  const y = (p: number) => 246 - (190 * (p - lo)) / (hi - lo || 1)
  const [left, a, head, b, right] = e.pivots
  const bottom = wicks ? (mirrored ? 1 : 2) : 3
  const marks = screenshotRules[pattern]?.marks ?? screenshotRules['screenshot-w'].marks
  const split = x(e.split) - dx / 2
  const close = bars[bars.length - 1][3]
  const clock = (i: number) => {
    const [h, m] = e.start.split(':').map(Number)
    const t = h * 60 + m + i * interval
    return String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0')
  }
  return (
    <div className="space-y-3">
      <div className="flex justify-between gap-3 text-sm">
        <b>
          {e.date} · {e.time} IST
        </b>
        <span>{e.score.toFixed(1)} / 100 similarity</span>
      </div>
      <div className="overflow-x-auto">
        <svg
          viewBox="0 0 714 304"
          role="img"
          aria-label={
            modeNames[mode] +
            ' replay with the match on the left and subsequent price movement on the right'
          }
          className="w-full min-w-[475px] text-xs"
        >
          <rect
            x={split}
            width={624 - split}
            y={32}
            height={240}
            fill="currentColor"
            opacity=".045"
          />
          {[0, 1, 2, 3, 4].map((i) => {
            const price = lo + (i * (hi - lo)) / 4
            return (
              <g key={i}>
                <path d={'M14 ' + y(price) + 'H624'} stroke="currentColor" opacity=".1" />
                <text x={632} y={y(price) + 4} fill="currentColor">
                  {price.toFixed(2)}
                </text>
              </g>
            )
          })}
          <line
            x1={split}
            x2={split}
            y1={30}
            y2={276}
            stroke="currentColor"
            strokeDasharray="3 4"
          />
          <text x={14} y={19} fill="currentColor">
            Match · {e.split} candles
          </text>
          <text x={624} y={19} textAnchor="end" fill="currentColor">
            {shown} of {total} revealed
          </text>
          {mode !== 'candle' && (
            <polyline
              points={bars.map((bar, i) => [x(i), y(bar[3])]).join(' ')}
              stroke={mode === 'line' ? '#0d9488' : '#6480e6'}
              strokeWidth={mode === 'line' ? 2.2 : 1.6}
              fill="none"
            />
          )}
          {bars.map(([o, h, l, c], i) => (
            <g key={clock(i)} fill={c >= o ? '#0d9488' : '#e06455'}>
              {mode === 'line' ? (
                <circle cx={x(i)} cy={y(c)} r={Math.min(3, dx * 0.35)} fill="#0d9488">
                  <title>
                    {clock(i)} · Close {c}
                  </title>
                </circle>
              ) : (
                <>
                  <title>
                    {clock(i)} · O {o} H {h} L {l} C {c}
                  </title>
                  <rect x={x(i) - 0.6} y={y(h)} width={1.2} height={Math.max(1, y(l) - y(h))} />
                  <rect
                    x={x(i) - dx * 0.32}
                    y={y(Math.max(o, c))}
                    width={dx * 0.64}
                    height={Math.max(1.5, Math.abs(y(o) - y(c)))}
                  />
                </>
              )}
              {i % Math.ceil(67 / dx) === 0 && (
                <text
                  x={x(i)}
                  y={298}
                  textAnchor={i === 0 ? 'start' : 'middle'}
                  fill="currentColor"
                >
                  {clock(i)}
                </text>
              )}
            </g>
          ))}
          {e.pivots.length === 3 && (
            <g aria-label="Pattern pivots">
              {pattern !== 'screenshot-retest' && (
                <line
                  x1={x(left)}
                  y1={y(bars[a][peak])}
                  x2={split}
                  y2={y(bars[a][peak])}
                  stroke="#c5781a"
                  strokeWidth={1.8}
                  strokeDasharray="5 3"
                />
              )}
              {e.pivots.map((i, j) => {
                const py = y(bars[i][j === 1 ? peak : bottom])
                const above =
                  pattern === 'screenshot-retest' ? j !== 2 : mirrored ? j !== 1 : j === 1
                return (
                  <g key={i}>
                    <circle cx={x(i)} cy={py} r={4.5} fill="#c5781a" stroke="white" />
                    <text
                      x={x(i)}
                      y={py + (above ? -11 : 18)}
                      fill="currentColor"
                      textAnchor="middle"
                      fontWeight="bold"
                    >
                      {marks[j]}
                    </text>
                  </g>
                )
              })}
            </g>
          )}
          {e.pivots.length === 5 && (
            <g>
              <line
                x1={x(a)}
                y1={y(bars[a][peak])}
                x2={x(e.split - 1)}
                y2={y(
                  bars[a][peak] + ((bars[b][peak] - bars[a][peak]) * (e.split - 1 - a)) / (b - a),
                )}
                stroke="#6480e6"
                strokeWidth={2}
                strokeDasharray="6 3"
              />
              {[left, head, right].map((i, j) => (
                <text
                  key={i}
                  x={x(i)}
                  y={y(bars[i][bottom]) + (mirrored ? -10 : 17)}
                  textAnchor="middle"
                  fill="currentColor"
                >
                  {['Left', 'Head', 'Right'][j]}
                </text>
              ))}
            </g>
          )}
        </svg>
      </div>
      <div className="flex flex-wrap gap-2 items-center">
        <Button type="button" size="sm" disabled={shown === total} onClick={() => set(shown + 1)}>
          Next candle <ChevronRight />
        </Button>
        <Button type="button" variant="outline" size="sm" onClick={() => set(total)}>
          Reveal all
        </Button>
        <Button type="button" variant="ghost" size="sm" onClick={() => set(0)}>
          <RotateCcw />
          Reset
        </Button>
      </div>
      <p aria-live="polite" className="rounded-lg bg-muted p-3 text-sm tabular-nums">
        {shown === 0 ? (
          'Later candles are hidden. Reveal them one at a time or see the full move.'
        ) : (
          <>
            Next open {e.entry.toFixed(2)} → {clock(bars.length)} close {close.toFixed(2)} ·{' '}
            <strong>{pct((close / e.entry - 1) * 100)}</strong>
            {shown === total && (
              <>
                {' '}
                · High {pct(e.high_pct)} · Low {pct(e.low_pct)}
              </>
            )}
          </>
        )}
      </p>
    </div>
  )
}

export function PatternReport({ run }: { run: VisualRun }) {
  const { results, query: q } = run
  const [selected, setSelected] = useState<RecognitionMode>(
    results.mode ?? (q.pattern === 'inverse-head-shoulders' ? 'candle' : 'line'),
  )
  const others = results.alternatives
  const active = others && selected !== 'line' ? others[selected] : results
  const modes = ['line', 'candle', 'hybrid'] as const
  const palette = { line: '#0d9488', candle: '#6377da', hybrid: '#c5781a' }
  const series = others ? { line: results, ...others } : null
  const max = series
    ? Math.max(0.00001, ...modes.flatMap((m) => series[m].mean_path_pct.map(Math.abs)))
    : 1
  return (
    <div className="space-y-4">
      {series && (
        <section className="space-y-3 rounded-xl border bg-card p-5">
          <h2 className="font-semibold">
            Saved results · {q.symbol} · {q.interval} min
          </h2>
          <p className="text-sm text-muted-foreground">
            {q.label} · {q.first} to {q.last} · Next {q.horizon * q.interval} min
          </p>
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-right tabular-nums text-sm">
              <thead className="text-xs text-muted-foreground">
                <tr>
                  {['Recognition', 'Higher / usable', 'Higher', 'Usual¹', 'Mean', 'Median'].map(
                    (label, i) => (
                      <th key={label} className={i ? 'p-2' : 'p-2 text-left'}>
                        {label}
                      </th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {modes.map((m) => {
                  const r = series[m]
                  return (
                    <tr key={m} className={selected === m ? 'bg-muted border-t' : 'border-t'}>
                      <th className="text-left font-medium">
                        <button
                          className="p-2 flex items-center gap-2 hover:underline"
                          type="button"
                          aria-pressed={selected === m}
                          onClick={() => setSelected(m)}
                        >
                          <span
                            className="size-2.5 rounded-full"
                            style={{ background: palette[m] }}
                          />
                          {modeNames[m]}
                        </button>
                      </th>
                      <td className="p-2">
                        {r.up} / {r.count}
                      </td>
                      <td className="p-2">{pct(r.up_pct, 1)}</td>
                      <td className="p-2">{pct(r.baseline_up_pct, 1)}</td>
                      <td className="p-2">{pct(r.mean_pct)}</td>
                      <td className="p-2">{pct(r.median_pct)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-muted-foreground">
            ¹ Usual is the share finishing higher at the same clock times across all complete
            sessions. Select a method above to replay its examples.
          </p>
          {modes.some((m) => series[m].count > 0) && (
            <div>
              <p className="text-xs font-medium">Average move from next open · shared scale</p>
              <svg
                viewBox="0 0 560 145"
                className="w-full"
                role="img"
                aria-label="Average return paths for the three modes"
              >
                {[-1, 0, 1].map((n) => (
                  <g key={n}>
                    <line
                      x1={68}
                      x2={549}
                      y1={65 - n * 51}
                      y2={65 - n * 51}
                      stroke="currentColor"
                      opacity={n ? 0.1 : 0.35}
                    />
                    <text x={0} y={69 - n * 51} fill="currentColor" fontSize={11}>
                      {pct(n * max)}
                    </text>
                  </g>
                ))}
                {modes.map(
                  (m) =>
                    series[m].count > 0 && (
                      <polyline
                        key={m}
                        points={[0, ...series[m].mean_path_pct]
                          .map((v, i) => [68 + (481 * i) / q.horizon, 65 - (51 * v) / max])
                          .join(' ')}
                        stroke={palette[m]}
                        strokeWidth={selected === m ? 3 : 1.7}
                        fill="none"
                      >
                        <title>{modeNames[m]}</title>
                      </polyline>
                    ),
                )}
                <text x={68} y={139} fill="currentColor" fontSize={11}>
                  Open
                </text>
                <text x={549} y={139} textAnchor="end" fill="currentColor" fontSize={11}>
                  {q.interval * q.horizon} min
                </text>
              </svg>
            </div>
          )}
          {modes.some((m) => series[m].count < 30) && (
            <p className="text-sm text-amber-700 dark:text-amber-400">
              Small sample. A few sessions can change the result substantially.
            </p>
          )}
        </section>
      )}
      <ModeReport key={selected} run={run} mode={selected} result={active} />
    </div>
  )
}

function ModeReport({
  run,
  mode,
  result: r,
}: {
  run: VisualRun
  mode: RecognitionMode
  result: ModeResult
}) {
  const q = run.query
  const [index, select] = useState(0)
  const [rank, setRank] = useState(
    r.count > r.examples.length || r.examples[0]?.pivots.length === 3,
  )
  const events = rank ? [...r.examples].sort((a, b) => b.score - a.score) : r.examples
  const e = events[index]
  const span = q.horizon * q.interval
  return (
    <div className="space-y-4">
      <details
        className="rounded-xl border bg-card p-4 space-y-4"
        open={!run.results.alternatives || !r.count}
      >
        <summary className="cursor-pointer text-sm font-medium">
          {modeNames[mode]} · Study details
        </summary>
        <div>
          <div className="text-xs font-semibold tracking-wide text-muted-foreground">
            SAVED STUDY · {run.source}
          </div>
          <h2 className="mt-1 text-xl font-semibold">
            {modeNames[mode]} · {q.symbol} · {q.interval}m
          </h2>
          <p className="text-sm">{q.label}</p>
          {q.w_filter && (
            <p className="text-sm font-medium">
              W filter · depth ≥{q.w_filter.min_depth}% on each side · all four angles within ±
              {q.w_filter.angle_tolerance}°
            </p>
          )}
          <p className="text-sm text-muted-foreground">
            {q.exchange} · {q.first} to {q.last} · {r.sessions.toLocaleString()} complete sessions ·{' '}
            {r.excluded_sessions} partial or invalid
          </p>
        </div>
        <details className="text-sm">
          <summary className="cursor-pointer">Search shape and settings</summary>
          <Trace prices={q.shape} />
          <p>
            {q.pattern === 'inverse-head-shoulders'
              ? 'Adaptive neckline breakout'
              : q.window + ' candles'}{' '}
            · Minimum score {q.threshold} · {q.horizon} later candles · {run.rows.toLocaleString()}{' '}
            input minutes
          </p>
          <p className="text-xs break-all text-muted-foreground">
            Input SHA-256 {run.input_sha256}
          </p>
        </details>
        {r.count > 0 ? (
          <>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              {[
                [r.count, 'Usable matches'],
                [pct(r.up_pct, 1), 'Higher after ' + span + 'm'],
                [pct(r.mean_pct), 'Mean move'],
                [pct(r.median_pct), 'Median move'],
              ].map(([v, label]) => (
                <div key={label}>
                  <div className="font-semibold text-xl tabular-nums">{v}</div>
                  <div className="text-xs text-muted-foreground">{label}</div>
                </div>
              ))}
            </div>
            <p className="text-sm">
              {r.up} of {r.count} finished higher. At the same times across all sessions,{' '}
              {pct(r.baseline_up_pct, 1)} finished higher and the mean move was{' '}
              {pct(r.baseline_pct)}.
            </p>
            <div className="rounded-lg bg-muted/50 px-3 py-2">
              <div className="text-xs font-medium">
                Mean move from next open to each subsequent close
              </div>
              <Trace prices={[0, ...r.mean_path_pct]} />
              <div className="flex justify-between text-xs">
                <span>Open · 0%</span>
                <span>
                  {span} min · {pct(r.mean_pct)}
                </span>
              </div>
            </div>
            {r.count < 30 && (
              <p className="text-sm text-amber-700 dark:text-amber-400">
                Small sample. A few sessions can change the result substantially.
              </p>
            )}
          </>
        ) : (
          <p role="status">
            {!r.sessions
              ? 'No complete sessions in this range. Check one-minute data coverage.'
              : q.w_filter
                ? 'No usable matches. Try lowering the minimum depth or widening the angle tolerance.'
                : 'No usable matches. Try lowering similarity, shortening the horizon or widening the dates.'}
          </p>
        )}
        <p className="text-xs text-muted-foreground">
          {r.matches - r.count} matches lacked enough time before the close. Moves are underlying
          prices before costs, measured from the next open. This is not option profit.
        </p>
      </details>
      {e && (
        <section className="rounded-xl border bg-card p-5 space-y-4">
          <div className="flex justify-between items-center flex-wrap gap-2">
            <h2 className="font-semibold">
              Replay · {modeNames[mode]} · {index + 1} / {events.length}
            </h2>
            <select
              aria-label="Sort occurrences"
              className="rounded-md border bg-background p-2 text-sm"
              value={rank ? 'score' : 'date'}
              onChange={(v) => {
                setRank(v.target.value === 'score')
                select(0)
              }}
            >
              <option value="date">Newest first</option>
              <option value="score">Closest first</option>
            </select>
          </div>
          {r.count > events.length && (
            <p className="text-xs">
              Showing the {events.length} closest examples. The summary includes all {r.count}.
            </p>
          )}
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="icon"
              aria-label="Previous occurrence"
              disabled={!index}
              onClick={() => select(index - 1)}
            >
              <ChevronLeft />
            </Button>
            <select
              className="min-w-0 flex-1 rounded-md border bg-background px-2 text-sm"
              aria-label="Occurrence"
              value={index}
              onChange={(v) => select(Number(v.target.value))}
            >
              {events.map((z, i) => (
                <option key={z.date + z.time} value={i}>
                  {z.date} · {z.time} · {z.score.toFixed(1)}
                </option>
              ))}
            </select>
            <Button
              variant="outline"
              size="icon"
              aria-label="Next occurrence"
              disabled={index === events.length - 1}
              onClick={() => select(index + 1)}
            >
              <ChevronRight />
            </Button>
          </div>
          {(q.pattern.startsWith('screenshot') || q.pattern === 'double-bottom') && (
            <details className="text-sm">
              <summary className="cursor-pointer">
                Compare shapes{r.w_reference && e.w_geometry ? ' and angles' : ''}
              </summary>
              {r.w_reference && e.w_geometry ? (
                <WComparison
                  reference={r.w_reference}
                  match={e.w_geometry}
                  shape={q.shape}
                  closes={
                    mode === 'candle' ? undefined : e.candles.slice(0, e.split).map((bar) => bar[3])
                  }
                />
              ) : (
                (q.pattern.startsWith('screenshot') || q.pattern === 'double-bottom') && (
                  <div className="grid grid-cols-2 gap-4 rounded-lg bg-muted/50 p-3 text-xs font-medium">
                    <div>
                      {q.pattern.startsWith('screenshot')
                        ? 'Your screenshot trace'
                        : 'Search shape'}
                      <Trace prices={q.shape} />
                    </div>
                    <div>
                      Historical closes
                      <Trace prices={e.candles.slice(0, e.split).map((bar) => bar[3])} />
                    </div>
                  </div>
                )
              )}
              {e.pivots.length > 0 &&
                (q.pattern.startsWith('screenshot') || q.pattern === 'double-bottom') && (
                  <p className="text-xs text-muted-foreground">
                    {(screenshotRules[q.pattern] ?? screenshotRules['screenshot-w']).explanation}{' '}
                    Pivots use{' '}
                    {mode === 'candle' &&
                    ['screenshot-w', 'screenshot-m', 'double-bottom'].includes(q.pattern)
                      ? 'wicks'
                      : 'closes'}
                    .
                  </p>
                )}
            </details>
          )}
          <Replay
            key={e.date + e.time}
            event={e}
            interval={q.interval}
            mode={mode}
            pattern={q.pattern}
          />
        </section>
      )}
      <Button
        variant="outline"
        onClick={() => {
          const url = URL.createObjectURL(
            new Blob([JSON.stringify(run)], { type: 'application/json' }),
          )
          const a = document.createElement('a')
          a.href = url
          a.download = 'visual-' + run.id + '.json'
          a.click()
          setTimeout(() => URL.revokeObjectURL(url), 1000)
        }}
      >
        Export saved results
      </Button>
    </div>
  )
}
