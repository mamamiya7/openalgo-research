import { useSearchParams } from 'react-router'
import type { LeaderboardCohort, Variant } from '@/api/strategyLeaderboard'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { evidenceLink, recovery, scenarios, stage, variantLabel } from '@/lib/researchReview'
import { count, formatMetric, type Limits, metricName } from '@/lib/strategyLeaderboard'
import { cn } from '@/lib/utils'

const ink = ['#14b8a6', '#e79723', '#8b83ee', '#e06095']
const primary = [
  'net',
  'dd',
  'trades',
  'win',
  'sharpe',
  'mc',
  'p05',
  'dd95',
  'fees',
  'profit_dd',
  'joint',
]
const ddExceeded = (dd: unknown, limits: Limits) =>
  typeof dd === 'number' &&
  !!limits.max_dd &&
  (limits.strict_dd === '1' ? dd >= Number(limits.max_dd) : dd > Number(limits.max_dd))

function Plot({ rows, drawdown = false }: { rows: Variant[]; drawdown?: boolean }) {
  const lines = rows.map((row, i) => ({
    key: row.id,
    colour: ink[i],
    points:
      row.review?.curve?.points.map((p) => ({ x: Date.parse(p[0]), y: drawdown ? p[2] : p[1] })) ??
      [],
  }))
  const points = lines.flatMap((l) => l.points)
  if (!points.length) return null
  const xs = points.map((p) => p.x),
    ys = points.map((p) => p.y)
  const minX = Math.min(...xs),
    maxX = Math.max(...xs)
  const minY = Math.min(...ys),
    maxY = drawdown ? 0 : Math.max(...ys)
  const X = (n: number) => 86 + (682 * (n - minX)) / (maxX - minX || 1)
  const Y = (n: number) => 16 + (111 * (maxY - n)) / (maxY - minY || 1)
  const label = drawdown ? 'Drawdown from closing peak (%)' : 'Closing equity (₹)'
  const dates = [minX, ...(minX === maxX ? [] : [maxX])]
  const levels = minY === maxY ? [maxY] : [maxY, (minY + maxY) / 2, minY]
  return (
    <figure className="rounded-lg border bg-muted/20 p-3">
      <figcaption className="text-xs font-medium">{label}</figcaption>
      <svg
        viewBox="0 0 786 158"
        role="img"
        aria-label={label}
        className="mt-1 w-full text-[11px] tabular-nums text-muted-foreground"
      >
        <title>{label}</title>
        {levels.map((y) => (
          <g key={y}>
            <path d={'M86 ' + Y(y) + ' H768'} stroke="currentColor" opacity=".2" />
            <text x={78} y={Y(y) + 4} textAnchor="end" fill="currentColor">
              {count(y)}
            </text>
          </g>
        ))}
        {dates.map((x) => (
          <text
            key={x}
            x={X(x)}
            y="149"
            textAnchor={x === minX ? 'start' : 'end'}
            fill="currentColor"
          >
            {new Date(x).toISOString().slice(0, 10)}
          </text>
        ))}
        {lines.map(
          ({ key, points: series, colour }, i) =>
            series.length > 0 && (
              <g key={key}>
                <polyline
                  points={series.map((p) => X(p.x) + ',' + Y(p.y)).join(' ')}
                  stroke={colour}
                  strokeWidth="1.9"
                  fill="none"
                  strokeDasharray={['', '7 3', '3 2', '9 2 2 2'][i]}
                />
                <circle
                  fill={colour}
                  cx={X(series[series.length - 1].x)}
                  cy={Y(series[series.length - 1].y)}
                  r={3}
                />
              </g>
            )
        )}
      </svg>
    </figure>
  )
}

function Curves({ rows }: { rows: Variant[] }) {
  const curves = rows.filter((r) => r.review?.curve?.points.length)
  if (!curves.length)
    return (
      <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
        No reconciled closing curves are saved for this selection. The table uses the available
        summary results.
      </p>
    )
  return (
    <section className="space-y-2" aria-label="Closing curves">
      <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs">
        {rows.map((r, i) => (
          <span key={r.id} className="inline-flex items-center gap-2">
            <span className="size-2.5 rounded-full" style={{ backgroundColor: ink[i] }} />
            {variantLabel(r)} ·{' '}
            {r.review?.curve ? count(r.review.curve.sessions) + ' closes' : 'No curve'}
          </span>
        ))}
      </div>
      <Plot rows={rows} />
      <Plot rows={rows} drawdown />
      <p className="text-xs leading-relaxed text-muted-foreground">
        Plotted by date. Long series show sampled closes including extreme values. Drawdown uses
        every close and starting capital. Intraday drawdown can be larger.{' '}
        {rows.some((r) => Number(r.stale_closes) > 0) &&
          'Includes carried prices. See the stale closes count in Other measures.'}
      </p>
    </section>
  )
}

function comparisonValue(row: Variant, key: string, limits: Limits) {
  if (key === 'stage') return stage(row)
  if (key === 'recovery') return recovery(row)
  if (key === 'reference') return String(row.correlation_reference ?? '—')
  const scenario = scenarios.find(([id]) => key === id)
  if (scenario) {
    const s = row.review?.scenarios?.[scenario[0]]
    if (!s) return '—'
    const over = ddExceeded(s.dd, limits)
    return (
      <div
        className={cn('space-y-0.5', over && 'font-semibold text-amber-800 dark:text-amber-300')}
      >
        <div>
          {formatMetric(s, 'net')} · {formatMetric(s, 'dd')} DD
        </div>
        <div className="text-xs">
          {formatMetric(s, 'trades')} trades · MC {formatMetric(s, 'mc')}
        </div>
        <div className="text-xs">
          Fees {formatMetric(s, 'fees')}
          {over && ' · DD limit breached'}
        </div>
      </div>
    )
  }
  return formatMetric(row, key)
}

export function ReviewComparison({
  rows,
  cohort,
  limits,
  close,
}: {
  rows: Variant[]
  cohort: LeaderboardCohort
  limits: Limits
  close: () => void
}) {
  const [params] = useSearchParams()
  if (!rows.length) return null
  const peers = rows.length > 1
  const metrics = cohort.metrics
  const checks = scenarios.filter(([key]) => rows.some((r) => r.review?.scenarios?.[key]))
  const groups: [string, (readonly [string, string])[]][] = [
    [
      'Base results',
      primary
        .filter((k) => metrics.includes(k) || k === 'fees')
        .map((k) => [k, metricName(k)] as const),
    ],
    [
      'Risk checks',
      [
        ['stage', 'Evidence'],
        ['recovery', 'Recovery from trough'],
        ...checks,
        ...(metrics.includes('correlation') ? [['reference', 'Correlation vs'] as const] : []),
      ],
    ],
    [
      'Other measures',
      metrics
        .filter(
          (k) =>
            !primary.includes(k) && !['recovery_sessions', 'recovery_pending_sessions'].includes(k)
        )
        .map((k) => [k, metricName(k)] as const),
    ],
  ]
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) close()
      }}
    >
      <DialogContent className="flex max-h-[90dvh] flex-col gap-3 overflow-hidden p-0 sm:max-w-5xl">
        <DialogHeader className="px-5 pt-5 pr-12 text-left">
          <DialogTitle>
            {peers ? 'Compare ' + rows.length + ' variants' : 'Review ' + variantLabel(rows[0])}
          </DialogTitle>
          <DialogDescription>
            {cohort.label} · A dash means the evidence is unavailable.
          </DialogDescription>
        </DialogHeader>
        <div className="min-h-0 space-y-4 overflow-y-auto px-5 pb-5">
          <div className="overflow-x-auto rounded-lg border">
            <table
              className="w-full text-right text-sm tabular-nums"
              aria-label="Variant comparison"
            >
              <thead>
                <tr className="bg-muted/40">
                  <th className="p-3 text-left font-medium">Variant</th>
                  {rows.map((r, i) => (
                    <th key={r.id} scope="col" className="min-w-44 max-w-60 p-3 align-top">
                      <a
                        className="underline underline-offset-4"
                        href={evidenceLink(r, cohort.id, params)}
                      >
                        <span style={{ color: ink[i] }}>● </span>
                        {variantLabel(r)}
                      </a>
                      <div className="mt-1 text-xs font-normal text-muted-foreground [overflow-wrap:anywhere]">
                        {variantLabel(r) === r.name ? '' : r.name}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              {groups.map(
                ([label, items]) =>
                  items.length > 0 && (
                    <tbody key={label}>
                      <tr>
                        <th
                          scope="rowgroup"
                          colSpan={1 + rows.length}
                          className="bg-muted/60 px-3 py-1.5 text-left text-xs"
                        >
                          {label}
                        </th>
                      </tr>
                      {items.map(([key, name]) => (
                        <tr key={key} className="border-t">
                          <th
                            scope="row"
                            className="p-2 pl-3 text-left font-normal text-muted-foreground"
                          >
                            {name}
                          </th>
                          {rows.map((r) => (
                            <td key={r.id} className="p-2 pr-3">
                              {comparisonValue(r, key, limits)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  )
              )}
            </table>
          </div>
          {checks.length > 0 && (
            <p className="text-xs text-muted-foreground">
              Scenarios use separate runs. Restarts use previously examined dates from January 2025
              to May 2026. DD means maximum drawdown. MC means Monte Carlo score.
            </p>
          )}
          <Curves rows={rows} />
          {rows.map((r) => (
            <div key={r.id} className="border-t pt-3 text-sm">
              <a
                className="font-medium underline underline-offset-4"
                href={evidenceLink(r, cohort.id, params)}
              >
                Open evidence for {variantLabel(r)}
              </a>
              <span className="ml-2 text-xs text-muted-foreground">
                {r.file}
                {r.line > 0 ? ' · line ' + count(r.line) : ''}
              </span>
              {r.validation && (
                <div className="mt-1 text-xs leading-relaxed text-muted-foreground">
                  <p>
                    {r.validation.validation_kind} · {r.validation.decision} ·{' '}
                    {r.validation.test_start} to {r.validation.test_end}
                    {r.validation.locked_on && ' · Locked ' + r.validation.locked_on}
                  </p>
                  <p>{r.validation.evidence}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  )
}
