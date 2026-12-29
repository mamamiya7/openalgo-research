import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router'
import type { LeaderboardCohort, RankingMethod, Variant } from '@/api/strategyLeaderboard'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { evidenceLink, recovery, scenarios, stage, variantLabel } from '@/lib/researchReview'
import {
  count,
  formatMetric,
  type Limits,
  lowerFirst,
  metricName,
  metricValue,
  orderRows,
  type Ranked,
  type Sort,
} from '@/lib/strategyLeaderboard'
import { cn } from '@/lib/utils'
import { ReviewComparison } from './ReviewComparison'

function CheckCell({ row, limits }: { row: Variant; limits: Limits }) {
  const tests = row.review?.scenarios
  const dd = Number(limits.max_dd)
  const breaches =
    !!limits.max_dd &&
    scenarios.find(([key]) => {
      const value = tests?.[key]?.dd
      return typeof value === 'number' && (limits.strict_dd === '1' ? value >= dd : value > dd)
    })
  const label = stage(row)
  return (
    <div className="text-xs leading-5">
      <span
        className={cn(
          'font-medium',
          label === 'Rejected' && 'text-rose-700 dark:text-rose-400',
          label === 'Independently validated' && 'text-teal-700 dark:text-teal-400'
        )}
      >
        {label}
      </span>
      {tests ? (
        <div
          className={cn(
            'text-muted-foreground',
            breaches && 'font-medium text-amber-700 dark:text-amber-300'
          )}
        >
          {breaches
            ? (breaches[0] === 'stress' ? 'Stress' : 'Restart') + ' DD limit breached'
            : 'Stress ' + formatMetric(tests.stress ?? {}, 'dd') + ' DD'}
        </div>
      ) : (
        <div className="text-muted-foreground">
          {row.validation?.decision ?? 'No stress result'}
        </div>
      )}
      {recovery(row) !== '—' && (
        <div className="text-muted-foreground">Recovery · {recovery(row)}</div>
      )}
    </div>
  )
}

function LeaderRisk({
  ranked,
  method,
  review,
  limits,
}: {
  ranked: Ranked[]
  method: RankingMethod
  review: (rows: Variant[]) => void
  limits: Limits
}) {
  const row = ranked[0].row
  const metric = method.metric
  const ties = ranked.reduce((n, x) => n + Number(x.row[metric] === row[metric]), 0)
  const tests = row.review?.scenarios
  const negative = (metricValue(row, 'mc') ?? 0) < 0
  const loss = (metricValue(row, 'net') ?? 0) < 0
  const scenariosWithData = scenarios.filter(([key]) => !!tests?.[key])
  const paired =
    row.correlation_reference && typeof row.correlation === 'number'
      ? String(row.correlation_reference) +
        ' · ' +
        formatMetric(row, 'paired_sessions') +
        ' paired intervals'
      : null
  return (
    <section
      aria-label="Top result and risk checks"
      className="overflow-hidden rounded-lg border bg-card"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3">
        <div className="min-w-0 flex-1">
          <div className="text-xs font-medium text-muted-foreground">
            Top by {method.label.toLowerCase()} {ties > 1 && ' · ' + count(ties) + ' tied'}
          </div>
          <div className="mt-1 flex flex-wrap items-baseline gap-x-3 text-lg font-semibold">
            <span className="[overflow-wrap:anywhere]">{variantLabel(row)}</span>
            <span className="tabular-nums text-teal-700 dark:text-teal-300">
              {formatMetric(row, metric)}
            </span>
          </div>
        </div>
        <div className="text-sm">
          <CheckCell row={row} limits={limits} />
        </div>
        <Button size="sm" variant="outline" onClick={() => review([row])}>
          Review result
        </Button>
      </div>
      <dl className="flex flex-wrap gap-x-7 gap-y-2 bg-muted/20 px-4 py-3 text-sm tabular-nums">
        {['net', 'dd', 'trades', ...(metric === 'joint' ? ['sharpe'] : []), 'mc', 'p05']
          .filter((k) => k !== metric && row[k] != null)
          .map((k) => (
            <div key={k}>
              <dt className="text-xs text-muted-foreground">
                {k === 'p05' ? '5th pct. return' : metricName(k)}
              </dt>
              <dd
                className={cn(
                  'mt-0.5 font-medium',
                  ((k === 'mc' && negative) || (k === 'p05' && Number(row[k]) < 0)) &&
                    'text-amber-800 dark:text-amber-300'
                )}
              >
                {formatMetric(row, k)}
              </dd>
            </div>
          ))}
        {scenariosWithData.map(([key, label]) => (
          <div key={key}>
            <dt className="text-xs text-muted-foreground">{label} DD</dt>
            <dd className="mt-0.5 font-medium">{formatMetric(tests?.[key] ?? {}, 'dd')}</dd>
          </div>
        ))}
      </dl>
      {(negative || loss || row.validation || paired) && (
        <p className="border-t px-4 py-2 text-xs leading-relaxed text-muted-foreground">
          {loss && (
            <strong className="mr-2 text-amber-800 dark:text-amber-300">
              Net loss after recorded costs.
            </strong>
          )}
          {negative && (
            <strong className="mr-2 text-amber-800 dark:text-amber-300">
              Negative Monte Carlo score.
            </strong>
          )}
          {row.validation?.validation_kind === 'retrospective'
            ? 'Restart uses previously seen dates. '
            : row.validation &&
              'Recorded ' +
                row.validation.validation_kind +
                ' decision · ' +
                row.validation.decision +
                '. '}
          {row.correlation_reference === row.id && 'Reference for group correlations.'}
          {paired && 'Correlation ' + formatMetric(row, 'correlation') + ' vs ' + paired + '.'}
        </p>
      )}
    </section>
  )
}

const pageSize = 25
export function LeaderboardResults({
  ranked,
  method,
  cohort,
  limits,
  selected,
  toggle,
  clear,
  page,
  changePage,
  sort,
  changeSort,
}: {
  ranked: Ranked[]
  method: RankingMethod
  cohort: LeaderboardCohort
  limits: Limits
  selected: Variant[]
  toggle: (r: Variant) => void
  clear: () => void
  page: number
  changePage: (n: number) => void
  sort: Sort | null
  changeSort: (s: Sort | null) => void
}) {
  const [params] = useSearchParams()
  const [open, setOpen] = useState<Variant[]>([])
  const ordered = useMemo(() => orderRows(ranked, sort), [ranked, sort])
  const columns = Array.from(
    new Set([
      method.metric,
      ...(method.metric === 'joint' && cohort.metrics.includes('win') ? ['win'] : []),
      ...['net', 'dd', 'trades', 'mc', 'win', 'sharpe', 'ret', 'pf'].filter((k) =>
        cohort.metrics.includes(k)
      ),
    ])
  ).slice(0, 5)
  const start = Math.min(page, Math.max(0, Math.floor((ordered.length - 1) / pageSize))) * pageSize
  const active = sort ?? method
  function sortBy(metric: string) {
    const first = metric === method.metric ? method.direction : lowerFirst(metric) ? 'asc' : 'desc'
    const direction =
      active.metric === metric ? (active.direction === 'asc' ? 'desc' : 'asc') : first
    changeSort(
      metric === method.metric && direction === method.direction ? null : { metric, direction }
    )
  }
  return (
    <>
      {!!ranked.length && (
        <LeaderRisk ranked={ranked} method={method} review={setOpen} limits={limits} />
      )}
      <section aria-label="Ranked variants" className="min-w-0 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <Button size="sm" disabled={selected.length < 2} onClick={() => setOpen(selected)}>
              Compare ({selected.length}/4)
            </Button>
            {selected.length > 0 ? (
              <Button variant="ghost" size="sm" onClick={clear}>
                Clear selection
              </Button>
            ) : (
              <span className="text-xs text-muted-foreground">Select 2–4 in this group</span>
            )}
            {sort && (
              <Button variant="link" size="sm" onClick={() => changeSort(null)}>
                Restore rank order
              </Button>
            )}
          </div>
          <div className="flex items-center gap-2 text-xs tabular-nums">
            {ranked.length > 0 && (
              <output>
                {count(start + 1)}–{count(Math.min(start + pageSize, ranked.length))} of{' '}
                {count(ranked.length)} ranked
              </output>
            )}
            <Button
              size="icon-sm"
              aria-label="Previous rankings"
              variant="outline"
              disabled={!start}
              onClick={() => changePage(start / pageSize - 1)}
            >
              <ChevronLeft />
            </Button>
            <Button
              size="icon-sm"
              aria-label="Next rankings"
              variant="outline"
              disabled={start + pageSize >= ordered.length}
              onClick={() => changePage(start / pageSize + 1)}
            >
              <ChevronRight />
            </Button>
          </div>
        </div>
        {selected.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {selected.map((r) => (
              <button
                className="rounded-md border px-2 py-1 text-xs hover:bg-muted"
                type="button"
                key={r.id}
                aria-label={'Remove ' + variantLabel(r)}
                onClick={() => toggle(r)}
              >
                {variantLabel(r)} ×
              </button>
            ))}
          </div>
        )}
        {!ranked.length ? (
          <p className="rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
            No eligible variants. Change the ranking method or clear your filters.
          </p>
        ) : (
          <div className="overflow-hidden rounded-lg border bg-card">
            <Table aria-label="Strategy rankings" className="tabular-nums">
              <TableHeader>
                <TableRow className="bg-muted/50">
                  <TableHead className="sticky left-0 z-10 w-44 min-w-40 bg-muted px-3 sm:w-64">
                    Rank · Variant
                  </TableHead>
                  {columns.map((metric) => {
                    const sorted = active.metric === metric
                    const Icon = sorted
                      ? active.direction === 'asc'
                        ? ArrowUp
                        : ArrowDown
                      : ArrowUpDown
                    return (
                      <TableHead
                        key={metric}
                        aria-sort={
                          sorted
                            ? active.direction === 'asc'
                              ? 'ascending'
                              : 'descending'
                            : 'none'
                        }
                        className="text-right"
                      >
                        <button
                          type="button"
                          className="inline-flex items-center gap-1 rounded py-2 text-xs hover:underline"
                          onClick={() => sortBy(metric)}
                        >
                          {metric === 'mc' ? 'MC score' : metricName(metric)}{' '}
                          <Icon className={cn('size-3', !sorted && 'opacity-40')} aria-hidden />
                        </button>
                      </TableHead>
                    )
                  })}
                  <TableHead>Evidence & risk</TableHead>
                  <TableHead className="text-right pr-3">Details</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {ordered.slice(start, start + pageSize).map(({ rank, row }) => {
                  const checked = selected.some((r) => r.id === row.id)
                  return (
                    <TableRow
                      key={row.id}
                      data-state={checked ? 'selected' : undefined}
                      className="group"
                    >
                      <TableCell className="sticky left-0 z-10 max-w-44 bg-card px-3 py-2 whitespace-normal group-hover:bg-muted sm:max-w-64">
                        <div className="flex items-start gap-2">
                          <input
                            type="checkbox"
                            className="mt-1 size-4 shrink-0 cursor-pointer accent-teal-600 disabled:cursor-not-allowed"
                            aria-label={'Compare ' + variantLabel(row)}
                            checked={checked}
                            disabled={!checked && selected.length >= 4}
                            onChange={() => toggle(row)}
                          />
                          <span className="text-xs leading-6 text-muted-foreground">
                            {count(rank)}
                          </span>
                          <a
                            className="min-w-0 hover:underline"
                            title={row.name}
                            aria-label={row.name}
                            href={evidenceLink(row, cohort.id, params)}
                          >
                            {variantLabel(row) !== row.name && (
                              <span className="block truncate font-semibold">
                                {variantLabel(row)}
                              </span>
                            )}
                            <span
                              className={cn(
                                'line-clamp-2 [overflow-wrap:anywhere]',
                                variantLabel(row) !== row.name && 'text-xs text-muted-foreground'
                              )}
                            >
                              {row.name}
                            </span>
                          </a>
                        </div>
                      </TableCell>
                      {columns.map((k) => (
                        <TableCell
                          key={k}
                          className={cn(
                            'text-right',
                            k === method.metric &&
                              'bg-teal-500/5 font-semibold text-teal-800 dark:text-teal-300',
                            ['net', 'mc'].includes(k) &&
                              Number(row[k]) < 0 &&
                              'text-amber-800 dark:text-amber-300'
                          )}
                        >
                          {formatMetric(row, k)}
                        </TableCell>
                      ))}
                      <TableCell>
                        <CheckCell row={row} limits={limits} />
                      </TableCell>
                      <TableCell className="text-right">
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label={'Review ' + variantLabel(row)}
                          onClick={() => setOpen([row])}
                        >
                          Review
                        </Button>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </div>
        )}
      </section>
      <ReviewComparison rows={open} cohort={cohort} limits={limits} close={() => setOpen([])} />
    </>
  )
}
