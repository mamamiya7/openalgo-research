import type { Variant } from '@/api/strategyLeaderboard'

export function archiveStage(status: string) {
  const value = status.trim().toLowerCase()
  if (/^(rejected|failed|declined|discarded)\b/.test(value)) return 'Rejected'
  if (/^(inconclusive|insufficient|incomplete|unavailable|cancelled|canceled|error)\b/.test(value))
    return 'Inconclusive'
  if (/^(retrospective|historical check|previously seen)\b/.test(value)) return 'Retrospective'
  if (/^(independently validated|locked holdout passed)$/.test(value))
    return 'Independently validated'
  return 'Exploratory'
}
export function stage(row: Variant) {
  const v = row.validation
  if (v?.decision === 'failed' || row.test_passed === 0) return 'Rejected'
  if (v?.validation_kind === 'holdout') {
    if (
      v.decision === 'passed' &&
      v.locked_on &&
      v.train_end <= v.locked_on &&
      v.locked_on < v.test_start &&
      v.evidence?.trim()
    )
      return 'Independently validated'
    return 'Inconclusive'
  }
  if (v?.validation_kind === 'retrospective') return 'Retrospective'
  if (v?.validation_kind === 'validation') return 'Selection test'
  return archiveStage(row.review?.status ?? '')
}
export const scenarios = [
  ['stress', 'Higher slippage'],
  ['later', 'Later restart'],
  ['later-stress', 'Stressed restart'],
] as const

export function recovery(row: Variant) {
  if (typeof row.recovery_pending_sessions === 'number')
    return 'Open · ' + row.recovery_pending_sessions + ' sessions'
  if (typeof row.recovery_sessions === 'number') return row.recovery_sessions + ' sessions'
  return row.close_max_dd_pct === 0 ? 'No drawdown' : '—'
}

export function evidenceLink(row: Variant, group: string, current: URLSearchParams) {
  const search = new URLSearchParams({ view: 'archive', id: row.source })
  const workspace = current.get('workspace')
  if (workspace) search.set('workspace', workspace)
  if (workspace === 'patterns') search.set('source', 'local')
  const back = new URLSearchParams(current)
  back.set('view', 'leaderboard')
  back.set('cohort', group)
  search.set('variant', row.id)
  search.set('file', row.file)
  search.set('line', String(row.line))
  search.set('group', group)
  search.set('back', '/scanner-research?' + back.toString())
  return '/scanner-research?' + search.toString()
}
export function variantLabel(row: Variant) {
  return /^[a-f0-9]{32,}$/i.test(row.id) && row.name ? row.name : row.id
}
