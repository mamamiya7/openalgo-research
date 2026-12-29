import type { Direction, RankingMethod, Threshold, Variant } from '@/api/strategyLeaderboard'
import type { Workspace } from '@/lib/researchWorkspaces'

export const metricLabels: Record<string, string> = {
  win: 'Win rate',
  trades: 'Trades',
  wins: 'Wins',
  net: 'Net profit',
  dd: 'Max drawdown',
  sharpe: 'Sharpe',
  mc: 'Monte Carlo score',
  profit_dd: 'Profit / DD point',
  joint: 'Joint rank',
  sum_rank: 'Rank sum',
  sharpe_rank: 'Sharpe rank',
  mc_rank: 'Monte Carlo rank',
  ret: 'Return',
  p05: '5th percentile',
  dd95: '95th percentile DD',
  loss: 'Loss frequency',
  pf: 'Profit factor',
  cagr: 'CAGR',
  sortino: 'Sortino',
  day_dd: 'Daily DD',
  calmar: 'Calmar',
  avg_win: 'Avg. win',
  avg_loss: 'Avg. loss',
  fees: 'Recorded fees',
  later_return_pct: 'Restart return',
  validation_return_pct: 'Selection return',
  oos_return_pct: 'Holdout return',
  recovery_sessions: 'Recovery (sessions)',
  recovery_pending_sessions: 'Open recovery (sessions)',
  underwater_sessions: 'Underwater (sessions)',
  close_max_dd_pct: 'Closing drawdown',
  peak_to_recovery_sessions: 'Peak to recovery (sessions)',
  correlation: 'Correlation',
  abs_correlation: 'Absolute correlation',
  paired_sessions: 'Paired intervals',
  stale_closes: 'Stale closes',
  test_drawdown_pct: 'Test drawdown',
  test_passed: 'Test passed',
  test_trades: 'Test trades',
}

export const thresholdFields: { key: Threshold; label: string; metric: string }[] = [
  { key: 'min_win', label: 'Min. win (%)', metric: 'win' },
  { key: 'max_dd', label: 'Max. DD (%)', metric: 'dd' },
  { key: 'min_trades', label: 'Min. trades', metric: 'trades' },
  { key: 'min_sharpe', label: 'Min. Sharpe', metric: 'sharpe' },
  { key: 'min_mc', label: 'Min. MC score', metric: 'mc' },
]

export type Limits = Partial<Record<Threshold | 'strict_dd' | 'strict_mc', string>>
export type Sort = { metric: string; direction: Direction }
export type Ranked = { row: Variant; rank: number }
const percentages = new Set([
  'win',
  'dd',
  'ret',
  'p05',
  'dd95',
  'loss',
  'cagr',
  'day_dd',
  'test_drawdown_pct',
  'validation_return_pct',
  'oos_return_pct',
  'later_return_pct',
  'close_max_dd_pct',
])
const currency = new Set(['net', 'profit_dd', 'avg_win', 'avg_loss', 'fees'])
const amount = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })
const score = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 4 })
export const count = (n: number) => amount.format(n)
export function metricName(metric: string) {
  return Object.hasOwn(metricLabels, metric) ? metricLabels[metric] : metric.replaceAll('_', ' ')
}
export function metricValue(row: Variant | Record<string, number>, metric: string) {
  const value = row[metric]
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}
export function formatMetric(row: Variant | Record<string, number>, metric: string) {
  const value = metricValue(row, metric)
  if (value === null) return '—'
  if (percentages.has(metric)) return `${count(value)}%`
  if (currency.has(metric)) return (value < 0 ? '−₹' : '₹') + count(Math.abs(value))
  return score.format(value)
}
export const archiveHref = (id: string, workspace?: Workspace) =>
  `/scanner-research?view=archive&id=${encodeURIComponent(id)}` +
  (workspace ? '&workspace=' + workspace : '')
export const lowerFirst = (metric: string) =>
  [
    'dd',
    'day_dd',
    'dd95',
    'joint',
    'sum_rank',
    'sharpe_rank',
    'mc_rank',
    'loss',
    'abs_correlation',
    'recovery_sessions',
    'recovery_pending_sessions',
    'test_drawdown_pct',
    'close_max_dd_pct',
    'stale_closes',
    'underwater_sessions',
    'peak_to_recovery_sessions',
    'fees',
  ].includes(metric)

function compare(a: Variant, b: Variant, metric: string, direction: Direction) {
  const x = metricValue(a, metric),
    y = metricValue(b, metric)
  if (x === null) return y === null ? 0 : 1
  if (y === null) return -1
  return direction === 'asc' ? x - y : y - x
}

export function byMethod(method: RankingMethod) {
  return (a: Variant, b: Variant) =>
    compare(a, b, method.metric, method.direction) ||
    (method.metric === 'joint' ? compare(a, b, 'sum_rank', 'asc') : 0) ||
    compare(a, b, 'mc', 'desc') ||
    compare(a, b, 'win', 'desc') ||
    compare(a, b, 'net', 'desc') ||
    compare(a, b, 'dd', 'asc') ||
    (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)
}

export function matchingRows(rows: Variant[], search: string, limits: Limits) {
  const terms = search.toLowerCase().trim().split(/\s+/).filter(Boolean)
  const active = thresholdFields.filter(({ key }) => limits[key]?.trim())
  if (!terms.length && !active.length) return rows
  return rows.filter((row) => {
    if (terms.length) {
      const text = [row.name, row.id, row.file].join(' ').toLowerCase()
      if (!terms.every((term) => text.includes(term))) return false
    }
    return active.every(({ key, metric }) => {
      const value = metricValue(row, metric)
      if (value === null) return false
      const threshold = Number(limits[key])
      if (key === 'max_dd' && limits.strict_dd === '1') return value < threshold
      if (key === 'min_mc' && limits.strict_mc === '1') return value > threshold
      return key === 'max_dd' ? value <= threshold : value >= threshold
    })
  })
}

// Sort a copy. Joint scores and their component ranks always refer to the original cohort.
export function rankRows(rows: Variant[], method: RankingMethod): Ranked[] {
  return rows
    .filter((row) => metricValue(row, method.metric) !== null)
    .sort(byMethod(method))
    .map((row, index) => ({ row, rank: index + 1 }))
}

export function leader(rows: Variant[], method: RankingMethod) {
  const earlier = byMethod(method)
  let best: Variant | undefined
  for (const row of rows) {
    if (metricValue(row, method.metric) !== null && (!best || earlier(row, best) < 0)) best = row
  }
  return best
}

export function orderRows(ranked: Ranked[], sort: Sort | null) {
  if (!sort) return ranked
  return [...ranked].sort(
    (a, b) => compare(a.row, b.row, sort.metric, sort.direction) || a.rank - b.rank
  )
}
