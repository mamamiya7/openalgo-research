import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, RefreshCw } from 'lucide-react'
import { useMemo, useState } from 'react'
import {
  modeNames,
  type PatternOutcome,
  type PatternSnapshot,
  visualResearch,
} from '@/api/visualResearch'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useResearchArchive } from '@/hooks/useResearchArchive'
import { researchError } from '@/hooks/useResearchExperiment'
import { archiveStudy } from '@/hooks/useResearchRecents'
import { archiveDate } from '@/lib/researchArchive'
import { workspaceHref } from '@/lib/researchWorkspaces'
import { useAuthStore } from '@/stores/authStore'

const metrics = {
  mean_pct: 'Mean move',
  median_pct: 'Median move',
  up_pct: 'Finished higher',
}
type Metric = keyof typeof metrics
const date = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata',
  dateStyle: 'medium',
  timeStyle: 'short',
})
const percent = (value: number | null) =>
  value !== null && Number.isFinite(value) ? `${value.toFixed(2)}%` : '—'

function scope(snapshot: PatternSnapshot) {
  const { first, last, interval, horizon } = snapshot.query
  return [`${first} – ${last}`, `${interval} min candles`, `${horizon} bars ahead`].join(' · ')
}

function studyGroups(items: PatternSnapshot[]) {
  const groups = new Map<string, PatternSnapshot[]>()
  for (const snapshot of items) {
    const { source, input_sha256, version } = snapshot
    const { exchange, symbol, first, last, interval, horizon } = snapshot.query
    if (!source || !version || !input_sha256 || !/^[0-9a-f]{64}$/.test(input_sha256)) continue
    if (!exchange || !symbol || !first || !last || !interval || !horizon) continue
    const id = JSON.stringify([
      source,
      version,
      input_sha256,
      exchange,
      symbol,
      first,
      last,
      interval,
      horizon,
    ])
    const current = groups.get(id)
    if (current) current.push(snapshot)
    else groups.set(id, [snapshot])
  }
  return groups
}

function SavedStudy({ study }: { study: PatternSnapshot }) {
  return (
    <div className="min-w-0">
      <a
        className="font-medium hover:underline [overflow-wrap:anywhere]"
        href={`/scanner-research?view=patterns&editW=${encodeURIComponent(study.id)}`}
      >
        {study.label} <ArrowUpRight className="inline size-3.5" aria-hidden />
      </a>
      <p className="mt-1 text-xs text-muted-foreground">
        {date.format(study.created_at * 1000)} IST · {study.id.slice(0, 8)}
      </p>
    </div>
  )
}

function ShowMore({ remaining, more }: { remaining: number; more: () => void }) {
  if (remaining <= 0) return null
  return (
    <Button size="sm" variant="outline" onClick={more}>
      Show more ({remaining} left)
    </Button>
  )
}

function PatternArchive({ items }: { items: PatternSnapshot[] }) {
  const [search, setSearch] = useState('')
  const [limit, setLimit] = useState(20)
  const query = search.trim().toLowerCase()
  const matches = items.filter((item) =>
    [item.label, item.id, item.query.pattern, item.query.exchange, item.query.symbol, scope(item)]
      .join(' ')
      .toLowerCase()
      .includes(query)
  )
  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <Input
          className="max-w-sm"
          type="search"
          value={search}
          placeholder="Search patterns, symbols or dates"
          aria-label="Search pattern archive"
          onChange={(e) => {
            setSearch(e.target.value)
            setLimit(20)
          }}
        />
        <span className="text-sm text-muted-foreground">
          {matches.length} of {items.length} saved searches
        </span>
      </div>
      <ul className="divide-y rounded-xl border bg-card text-sm">
        {matches.slice(0, limit).map((item) => (
          <li key={item.id} className="grid items-center gap-3 p-4 lg:grid-cols-2">
            <div>
              <SavedStudy study={item} />
              <p className="mt-2 text-xs text-muted-foreground">{scope(item)}</p>
            </div>
            <div className="space-y-1 text-xs">
              {item.outcomes.map((outcome) => (
                <p
                  key={outcome.mode}
                  className="flex flex-wrap justify-between gap-x-2 tabular-nums"
                >
                  <span>{modeNames[outcome.mode]}</span>
                  <span>
                    {outcome.count ?? '—'} usable · Mean move {percent(outcome.mean_pct)}
                  </span>
                </p>
              ))}
            </div>
          </li>
        ))}
        {!matches.length && <li className="p-5">No saved searches match these terms.</li>}
      </ul>
      <ShowMore remaining={matches.length - limit} more={() => setLimit(limit + 20)} />
    </>
  )
}

function compare(rows: PatternSnapshot[], metric: Metric) {
  const ranked: { study: PatternSnapshot; outcome: PatternOutcome; score: number; rank: number }[] =
    []
  let skipped = 0
  for (const study of rows) {
    for (const outcome of study.outcomes) {
      const score = outcome[metric]
      if (outcome.count > 0 && score !== null && Number.isFinite(score)) {
        ranked.push({ study, outcome, score, rank: 0 })
      } else skipped++
    }
  }
  ranked.sort((a, b) => b.score - a.score)
  ranked.forEach((item, i) => {
    const previous = ranked[i - 1]
    item.rank = previous?.score === item.score ? previous.rank : i + 1
  })
  return { ranked, skipped }
}

function PatternRanks({ items }: { items: PatternSnapshot[] }) {
  const [id, setId] = useState('')
  const [metric, setMetric] = useState<Metric>('mean_pct')
  const [limit, setLimit] = useState(20)
  const groups = useMemo(() => studyGroups(items), [items])
  const selected = groups.has(id) ? id : groups.keys().next().value
  const readings = useMemo(
    () => compare(groups.get(selected ?? '') ?? [], metric),
    [groups, selected, metric]
  )
  const missing = items.length - Array.from(groups.values()).reduce((n, g) => n + g.length, 0)
  if (!selected) return <p>No searches have the saved data and settings needed for comparison.</p>
  return (
    <>
      <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto]">
        <label className="min-w-0 text-sm font-medium">
          Comparison group
          <select
            className="mt-1 block h-9 w-full rounded-md border bg-background px-2 font-normal"
            value={selected}
            onChange={(e) => {
              setId(e.target.value)
              setLimit(20)
            }}
          >
            {Array.from(groups, ([key, snapshots]) => {
              const item = snapshots[0]
              return (
                <option key={key} value={key}>
                  {item.query.exchange} · {item.query.symbol} · {scope(item)} · {item.source} v
                  {item.version} · {item.input_sha256?.slice(0, 8)}
                </option>
              )
            })}
          </select>
        </label>
        <label className="text-sm font-medium">
          Rank by
          <select
            className="mt-1 block h-9 w-full rounded-md border bg-background px-2 font-normal"
            value={metric}
            onChange={(e) => {
              setMetric(e.target.value as Metric)
              setLimit(20)
            }}
          >
            {Object.entries(metrics).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="text-sm text-muted-foreground">
        Each row pairs a pattern with a recognition mode. Rows share the same instrument, period,
        candle interval, horizon and data snapshot. Higher values rank first. Ties share a rank.
        {missing > 0 && ` Missing comparison details in ${missing} saved searches.`}
        {readings.skipped > 0 && ` Missing samples or metric for ${readings.skipped} rows.`}
      </p>
      {readings.ranked.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border bg-card">
          <table className="w-full text-right text-sm tabular-nums">
            <thead className="whitespace-nowrap bg-muted/40 text-xs text-muted-foreground">
              <tr>
                <th className="p-3">Rank</th>
                <th className="p-3 text-left">Pattern</th>
                <th className="p-3">Usable matches</th>
                {Object.entries(metrics).map(([key, label]) => (
                  <th
                    key={key}
                    className="p-3"
                    aria-sort={metric === key ? 'descending' : undefined}
                  >
                    {label}
                    {metric === key ? ' ↓' : ''}
                  </th>
                ))}
                <th className="p-3">Baseline mean</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {readings.ranked.slice(0, limit).map(({ study, outcome, rank }) => (
                <tr key={study.id + outcome.mode}>
                  <td className="p-3">{rank}</td>
                  <td className="min-w-60 p-3 text-left">
                    <SavedStudy study={study} />
                    <p className="mt-1 text-xs text-primary">{modeNames[outcome.mode]}</p>
                  </td>
                  <td className="p-3">
                    {outcome.count}
                    {outcome.count < 30 && (
                      <p className="text-xs text-amber-700 dark:text-amber-400">Small sample</p>
                    )}
                  </td>
                  <td className="p-3">{percent(outcome.mean_pct)}</td>
                  <td className="p-3">{percent(outcome.median_pct)}</td>
                  <td className="p-3">{percent(outcome.up_pct)}</td>
                  <td className="p-3">{percent(outcome.baseline_pct)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p>No usable results for this metric in the selected group.</p>
      )}
      <ShowMore remaining={readings.ranked.length - limit} more={() => setLimit(limit + 20)} />
    </>
  )
}

function EmptyPatternHistory({ owner }: { owner: string }) {
  const supporting = useResearchArchive(owner, { workspace: 'patterns', q: '', limit: 3 })
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-muted/20 p-4">
        <div>
          <p className="font-medium">No saved pattern searches yet.</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Run a search in the pattern editor to add it to the archive and compare its outcomes.
          </p>
        </div>
        <Button variant="outline" size="sm" asChild>
          <a href={workspaceHref('patterns')}>
            Open pattern editor <ArrowUpRight aria-hidden />
          </a>
        </Button>
      </div>
      {supporting.isError || supporting.data?.warnings.length ? (
        <p className="text-sm text-muted-foreground">Supporting studies may be incomplete.</p>
      ) : null}
      {!!supporting.data?.total && (
        <section aria-label="Earlier pattern research" className="space-y-2">
          <h2 className="font-semibold">Supporting studies ({supporting.data.total})</h2>
          <p className="text-sm text-muted-foreground">
            Earlier research is available separately from saved pattern searches.
          </p>
          <ul className="divide-y rounded-xl border bg-card">
            {supporting.data.items.map((study) => (
              <li key={study.id}>
                <a
                  className="flex items-center justify-between gap-3 px-4 py-3 text-sm hover:underline"
                  href={archiveStudy('patterns', study).href}
                >
                  <span className="min-w-0 truncate font-medium">{study.title}</span>
                  <span className="shrink-0 text-xs text-muted-foreground">
                    {archiveDate(study.updated_at)}
                  </span>
                  <ArrowUpRight className="size-4 shrink-0" aria-hidden />
                </a>
              </li>
            ))}
          </ul>
        </section>
      )}
      {supporting.isError || supporting.data?.total || supporting.data?.warnings.length ? (
        <a
          className="inline-flex items-center gap-1 text-sm font-medium hover:underline"
          href={workspaceHref('patterns', 'archive') + '&source=local'}
        >
          View all supporting studies <ArrowUpRight className="size-4" aria-hidden />
        </a>
      ) : null}
    </div>
  )
}

export default function PatternHistory({ mode }: { mode: 'archive' | 'leaderboard' }) {
  const owner = useAuthStore((s) => s.user?.username ?? 'account')
  const query = useQuery({
    queryKey: ['visual-pattern-history', owner],
    queryFn: ({ signal }) => visualResearch.history(signal),
    refetchOnMount: 'always',
    refetchOnWindowFocus: false,
    retry: false,
    gcTime: 0,
  })
  return (
    <section className="mx-auto max-w-7xl min-w-0 space-y-4 px-4 py-5 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">
          {mode === 'archive' ? 'Pattern archive' : 'Pattern leaderboard'}
        </h1>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void query.refetch()}
          disabled={query.isFetching}
        >
          <RefreshCw aria-hidden className={query.isFetching ? 'motion-safe:animate-spin' : ''} />
          Refresh
        </Button>
      </header>
      <p className="text-sm text-muted-foreground">
        Forward moves show how the underlying price changed from the next candle’s open through the
        selected horizon. They exclude costs and do not measure trading profit.
      </p>
      {query.isPending ? (
        <output>Loading saved pattern searches…</output>
      ) : query.isError ? (
        <p role="alert">{researchError(query.error)}</p>
      ) : !query.data.length ? (
        <EmptyPatternHistory owner={owner} />
      ) : mode === 'archive' ? (
        <PatternArchive key={owner} items={query.data} />
      ) : (
        <PatternRanks key={owner} items={query.data} />
      )}
    </section>
  )
}
