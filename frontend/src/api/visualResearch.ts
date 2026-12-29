import type { PatternQuery } from '@/components/research/visual/PatternInput'
import { webClient } from './client'

export type Series = { symbol: string; exchange: string; first: string; last: string }
export type RecognitionMode = 'line' | 'candle' | 'hybrid'
export type SearchMode = RecognitionMode | 'compare'
export type WFilter = { angle_tolerance: number; min_depth: number }
export type WGeometry = { angles: number[]; depths: number[]; points: [number, number][] }
export const modeNames = {
  line: 'Closing-price line',
  candle: 'Candlestick',
  hybrid: 'Hybrid',
  compare: 'Compare all three',
} as const
export type VisualQuery = PatternQuery &
  Series & {
    interval: number
    window: number
    horizon: number
    threshold: number
    mode?: SearchMode
  }
export type Example = {
  w_geometry?: WGeometry
  date: string
  start: string
  time: string
  score: number
  split: number
  pivots: number[]
  candles: number[][]
  entry: number
  change_pct: number
  high_pct: number
  low_pct: number
}
export type Summary = { id: string; label: string; created_at: number }
export type Overview = { series: Series[]; recent: Summary[]; source: string }
export type PatternOutcome = Pick<
  ModeResult,
  'count' | 'up_pct' | 'mean_pct' | 'median_pct' | 'baseline_pct'
> & { mode: RecognitionMode }
export type PatternSnapshot = Summary & {
  query: Series & Pick<VisualQuery, 'interval' | 'horizon' | 'pattern' | 'mode'>
  input_sha256: string | null
  version: number | null
  source: string | null
  outcomes: PatternOutcome[]
}
type PatternPage = { items: PatternSnapshot[]; next: string | null }
export type VisualRun = Summary & {
  query: VisualQuery
  rows: number
  source: string
  input_sha256: string
  results: ModeResult & { alternatives?: Record<'candle' | 'hybrid', ModeResult> }
}
export type ModeResult = {
  w_reference?: WGeometry
  mode?: RecognitionMode
  sessions: number
  excluded_sessions: number
  matches: number
  count: number
  up: number
  first_date: string | null
  last_date: string | null
  up_pct: number | null
  mean_pct: number | null
  median_pct: number | null
  baseline_pct: number | null
  baseline_up_pct: number | null
  mean_path_pct: number[]
  examples: Example[]
}
const base = '/scanner-research/api/patterns'
export const visualResearch = {
  async history(signal: AbortSignal) {
    const saved: PatternSnapshot[] = []
    const cursors = new Set<string>()
    let before: string | undefined
    // Finish the snapshot before ranking so a partial page cannot produce a winner.
    do {
      const { data }: { data: PatternPage } = await webClient.get<PatternPage>(`${base}/history`, {
        params: { before },
        signal,
        timeout: 30000,
      })
      if (
        !Array.isArray(data.items) ||
        data.items.length > 100 ||
        (data.next !== null &&
          (!data.next || data.next !== data.items.at(-1)?.id || cursors.has(data.next)))
      ) {
        throw new Error('The saved search list changed. Refresh the history.')
      }
      saved.push(...data.items)
      before = data.next ?? undefined
      if (before) cursors.add(before)
    } while (before)
    return saved
  },
  recognise: async (shape: number[], signal: AbortSignal) =>
    (
      await webClient.post<{ pattern: string; pivots: number[]; geometry?: WGeometry }[]>(
        `${base}/recognise`,
        shape,
        {
          signal,
          timeout: 10000,
        }
      )
    ).data,
  overview: async (signal: AbortSignal) => (await webClient.get<Overview>(base, { signal })).data,
  search: async (query: VisualQuery) =>
    (await webClient.post<VisualRun>(base, query, { timeout: 65000 })).data,
  reopen: async (id: string) =>
    (await webClient.get<VisualRun>(`${base}/${encodeURIComponent(id)}`)).data,
}
