import { readJsonReply } from '@/lib/jsonReply'
import type { Workspace } from '@/lib/researchWorkspaces'
import { researchArchive, validArchiveId } from './researchArchive'

export type Direction = 'asc' | 'desc'
export type Threshold = 'min_win' | 'max_dd' | 'min_trades' | 'min_sharpe' | 'min_mc'
export interface RankingMethod {
  id: string
  label: string
  metric: string
  direction: Direction
  description: string
  version: number
  filters?: Partial<Record<Threshold, number>>
}
export interface LeaderboardCohort {
  id: string
  generated?: number
  label: string
  description: string
  count: number
  file: string
  metrics: string[]
  sources: string[]
}
export interface LeaderboardManifest {
  version: 1
  generated: number
  total: number
  covered: number
  variants: number
  default_cohort: string
  methods: RankingMethod[]
  cohorts: LeaderboardCohort[]
  coverage: {
    id: string
    title: string
    source: string
    count: number
    reason: string
    status?: string
  }[]
}
export type Scenario = 'stress' | 'later' | 'later-stress'
export interface VariantReview {
  status?: string
  scenarios?: Partial<Record<Scenario, Record<string, number>>>
  curve?: { initial: number; sessions: number; points: [string, number, number, number][] }
}
export interface Validation {
  train_end: string
  test_start: string
  test_end: string
  locked_on?: string
  validation_kind: 'validation' | 'holdout' | 'retrospective'
  decision: 'passed' | 'failed' | 'reviewed'
  evidence: string
}
export interface Variant {
  id: string
  name: string
  source: string
  file: string
  line: number
  review?: VariantReview
  validation?: Validation
  [metric: string]: number | string | null | undefined | VariantReview | Validation
}
interface LeaderboardFile {
  version: 1
  generated: number
  groups: Record<string, Variant[]>
  reviews?: Record<string, Record<string, VariantReview>>
}

const recordId = 'local_strategy_leaderboard_v1'
const maxBytes = 64 * 1024 * 1024
const incompatible =
  'The saved leaderboard has changed or is incomplete. Refresh to load the current version.'
async function readFile<T extends LeaderboardManifest | LeaderboardFile>(
  file: string,
  signal: AbortSignal,
  workspace?: Workspace
) {
  if (typeof file !== 'string' || !/^\d+$/.test(file)) throw new Error(incompatible)
  const url = workspace
    ? '/scanner-research/api/library/leaderboard?workspace=' + workspace
    : researchArchive.file(recordId, file)
  const response = await fetch(url, {
    credentials: 'same-origin',
    mode: 'same-origin',
    redirect: 'error',
    cache: 'no-store',
    signal,
  })
  let bytes = 0
  const bounded = response.body?.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        bytes += chunk.byteLength
        if (bytes > maxBytes) throw new Error('The leaderboard file exceeds 64 MiB.')
        controller.enqueue(chunk)
      },
    })
  )
  const body = await readJsonReply<T | { status: 'error'; message?: string }>(
    bounded ? new Response(bounded, { status: response.status }) : response
  )
  if (!body || typeof body !== 'object') throw new Error(incompatible)
  if ('status' in body) throw new Error(body.message || 'The saved leaderboard is unavailable.')
  if (body.version !== 1 || !Number.isFinite(body.generated)) throw new Error(incompatible)
  return body as T
}
export async function loadLeaderboard(signal: AbortSignal, workspace?: Workspace) {
  const data = await readFile<LeaderboardManifest>('0', signal, workspace)
  if (
    !Array.isArray(data.cohorts) ||
    !Array.isArray(data.coverage) ||
    !Array.isArray(data.methods) ||
    data.cohorts.some(
      (c) => !Array.isArray(c.metrics) || !Array.isArray(c.sources) || typeof c.file !== 'string'
    ) ||
    data.methods.some((m) => !['asc', 'desc'].includes(m.direction))
  )
    throw new Error(incompatible)
  return data
}
export async function loadGroups(file: string, generated: number, signal: AbortSignal) {
  const data = await readFile<LeaderboardFile>(file, signal)
  if (data.generated !== generated || !data.groups || typeof data.groups !== 'object')
    throw new Error(incompatible)
  for (const [key, rows] of Object.entries(data.groups)) {
    const reviews = data.reviews?.[key]
    if (!reviews || !Array.isArray(rows)) continue
    for (const row of rows) {
      if (row && Object.hasOwn(reviews, row.id)) row.review = reviews[row.id]
    }
  }
  return data.groups
}
export function cohortRows(groups: Record<string, Variant[]>, cohort: LeaderboardCohort) {
  const rows = groups[cohort.id]
  const allowed = new Set(cohort.sources)
  if (
    !Array.isArray(rows) ||
    rows.length !== cohort.count ||
    rows.some(
      (row) =>
        !row ||
        typeof row.id !== 'string' ||
        typeof row.name !== 'string' ||
        typeof row.source !== 'string' ||
        !validArchiveId(row.source) ||
        !allowed.has(row.source)
    )
  )
    throw new Error(incompatible)
  return rows
}
