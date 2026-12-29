import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, RefreshCw, Trophy } from 'lucide-react'
import { useMemo } from 'react'
import { useSearchParams } from 'react-router'
import {
  cohortRows,
  type LeaderboardCohort,
  type LeaderboardManifest,
  loadGroups,
  loadLeaderboard,
  type RankingMethod,
  type Variant,
} from '@/api/strategyLeaderboard'
import {
  CohortPicker,
  Coverage,
  MethodPicker,
  VariantFilters,
} from '@/components/research/LeaderboardControls'
import { LeaderboardResults } from '@/components/research/LeaderboardResults'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { stage } from '@/lib/researchReview'
import { readWorkspace, workspaceNames } from '@/lib/researchWorkspaces'
import {
  count,
  type Limits,
  matchingRows,
  rankRows,
  type Sort,
  thresholdFields,
} from '@/lib/strategyLeaderboard'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/stores/authStore'

function Notice({ error }: { error: Error }) {
  return (
    <Alert variant="warning">
      <AlertDescription>
        {error.message || 'Could not load the saved rankings.'} Check the archive connection and
        refresh.
      </AlertDescription>
    </Alert>
  )
}

const filterKeys: (keyof Limits)[] = [
  ...thresholdFields.map((f) => f.key),
  'strict_dd',
  'strict_mc',
]
function LeaderboardPanel({
  rows,
  cohort,
  method,
}: {
  rows: Variant[]
  cohort: LeaderboardCohort
  method: RankingMethod
}) {
  const [params, setParams] = useSearchParams()
  const search = params.get('find') ?? ''
  const focus = params.get('evidence') ?? ''
  const page = Math.max(0, Number.parseInt(params.get('page') ?? '0', 10) || 0)
  const keys = params.getAll('pick').slice(0, 4)
  const sortKey = params.get('sort') ?? ''
  const sort: Sort | null = cohort.metrics.includes(sortKey)
    ? { metric: sortKey, direction: params.get('order') === 'asc' ? 'asc' : 'desc' }
    : null
  const limits: Limits = {}
  for (const k of filterKeys) {
    const value =
      params.get(k) ??
      (k in (method.filters ?? {})
        ? String(method.filters?.[k as keyof typeof method.filters])
        : '')
    if (value !== '' && Number.isFinite(Number(value))) limits[k] = value
  }
  function update(values: Record<string, string>, restart = true) {
    const next = new URLSearchParams(params)
    if (restart) next.delete('page')
    for (const [key, value] of Object.entries(values)) {
      if (value === '' && !(key in (method.filters ?? {}))) next.delete(key)
      else next.set(key, value)
    }
    setParams(next, { replace: true, preventScrollReset: true })
  }
  function pick(ids: string[]) {
    const next = new URLSearchParams(params)
    next.delete('pick')
    for (const id of ids) next.append('pick', id)
    setParams(next, { replace: true, preventScrollReset: true })
  }
  const byId = useMemo(() => new Map(rows.map((r) => [r.id, r])), [rows])
  const selected = Array.from(new Set(keys)).flatMap((k) => {
    const row = byId.get(k)
    return row ? [row] : []
  })
  const options = useMemo(() => {
    const levels = new Map<string, number>()
    let curves = 0
    for (const r of rows) {
      const label = stage(r)
      levels.set(label, (levels.get(label) ?? 0) + 1)
      if (r.review?.curve) curves++
    }
    return { levels, curves }
  }, [rows])
  const filterText = JSON.stringify(limits)
  const filtered = useMemo(() => {
    const subset = matchingRows(rows, search, JSON.parse(filterText))
    return focus
      ? subset.filter((r) => (focus === 'curve' ? r.review?.curve : stage(r) === focus))
      : subset
  }, [rows, search, focus, filterText])
  const ranked = useMemo(() => rankRows(filtered, method), [filtered, method])
  return (
    <>
      <div className="space-y-2.5">
        <VariantFilters
          query={search}
          search={(find) => update({ find })}
          limits={limits}
          set={(key, value) => update({ [key]: value })}
          metrics={cohort.metrics}
          reset={() => {
            const next = new URLSearchParams(params)
            for (const k of [...filterKeys, 'find', 'evidence', 'page', 'sort', 'order'])
              next.delete(k)
            setParams(next, { replace: true })
          }}
        />
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <label className="inline-flex items-center gap-2 font-medium">
            Evidence
            <select
              className="h-8 rounded-md border border-input bg-background px-2 font-normal"
              value={focus}
              onChange={(event) => update({ evidence: event.target.value })}
            >
              <option value="">All stages</option>
              {Array.from(options.levels, ([key, n]) => (
                <option key={key} value={key}>
                  {key} · {count(n)}
                </option>
              ))}
              <option value="curve" disabled={!options.curves}>
                With closing curve · {count(options.curves)}
              </option>
            </select>
          </label>
          <output className="text-muted-foreground">
            {count(filtered.length)} match the filters · {count(filtered.length - ranked.length)}{' '}
            missing the ranking metric. A dash means unavailable.
          </output>
        </div>
      </div>
      <LeaderboardResults
        key={cohort.id}
        ranked={ranked}
        cohort={cohort}
        method={method}
        limits={limits}
        selected={selected}
        toggle={(r) =>
          pick(keys.includes(r.id) ? keys.filter((k) => k !== r.id) : [...keys, r.id].slice(0, 4))
        }
        clear={() => pick([])}
        page={page}
        changePage={(p) => update({ page: String(p) }, false)}
        sort={sort}
        changeSort={(s) => update({ sort: s?.metric ?? '', order: s?.direction ?? '' })}
      />
    </>
  )
}

function SelectedGroup({
  manifest,
  owner,
  cohort,
  requested,
  choose,
}: {
  manifest: LeaderboardManifest
  owner: string
  cohort: LeaderboardCohort
  requested: string
  choose: (cohort: string, method: string) => void
}) {
  const generated = cohort.generated ?? manifest.generated
  const groups = useQuery({
    queryKey: ['strategy-leaderboard', owner, generated, cohort.file],
    queryFn: ({ signal }) => loadGroups(cohort.file, generated, signal),
    select: useMemo(
      () => (payload: Record<string, Variant[]>) => {
        const status = new Map(manifest.coverage.map((r) => [r.id, r.status]))
        return cohortRows(payload, cohort).map((r) => {
          const value = status.get(r.source)
          return value && !['Saved', 'completed'].includes(value)
            ? { ...r, review: { ...r.review, status: value } }
            : r
        })
      },
      [cohort, manifest]
    ),
    gcTime: 0,
    staleTime: Infinity,
    retry: false,
    structuralSharing: false,
  })
  const methods = useMemo(() => {
    const available = new Set(cohort.metrics)
    return manifest.methods.filter((m) => available.has(m.metric))
  }, [cohort, manifest])
  const method =
    methods.find((m) => m.id === requested) ?? methods.find((m) => m.id === 'win') ?? methods[0]
  const chooseMethod = (id: string) => choose(cohort.id, id)
  return (
    <>
      <div className="space-y-3 rounded-xl border bg-card p-4">
        <div className="grid gap-3 md:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
          <div className="min-w-0 space-y-1.5">
            <p className="text-xs font-medium">Comparison group · {count(cohort.count)} variants</p>
            <CohortPicker
              choices={manifest.cohorts}
              selected={cohort}
              choose={(id) => choose(id, method?.id ?? 'win')}
            />
          </div>
          {method && <MethodPicker choices={methods} selected={method} choose={chooseMethod} />}
        </div>
        <div className="text-xs text-muted-foreground [overflow-wrap:anywhere]">
          {cohort.description.split(/\.\s/)[0].slice(0, 160)}
        </div>
        {method && (
          <details className="text-sm">
            <summary className="cursor-pointer font-medium">
              How ranking works · {method.label} v{method.version}
            </summary>
            <div className="mt-2 space-y-2 text-muted-foreground">
              <p>{cohort.description}</p>
              <p>
                Exploratory means no qualifying check is recorded. Retrospective checks reuse seen
                dates. Selection tests informed research. Independent validation requires a passed,
                locked holdout. Rejected and inconclusive results remain visible. The first result
                is a rank, not an approval.
              </p>
              <p>
                {method.description} {method.direction === 'desc' ? 'Higher' : 'Lower'} values rank
                first within this group.
              </p>
              <p>
                Filters exclude rows without the requested value. The saved Sharpe and Monte Carlo
                ranks stay fixed when filtering.{' '}
                {method.metric === 'joint' && 'Ties first use the lower sum of these two ranks. '}
                Remaining ties use higher Monte Carlo score, higher win rate, higher net profit,
                lower drawdown, then variant ID.
              </p>
              <p>
                MC means Monte Carlo. DD means drawdown. Profit per DD point uses rupees per
                percentage point of drawdown. Open a variant to check its source and assumptions.
              </p>
            </div>
          </details>
        )}
        {method && method.id !== requested && (
          <p className="text-xs text-muted-foreground">
            The requested method is unavailable for this group. Showing {method.label}.
          </p>
        )}
      </div>
      {groups.isError ? (
        <Notice error={groups.error} />
      ) : groups.isPending ? (
        <output className="block py-8 text-center text-sm text-muted-foreground">
          Loading comparison group…
        </output>
      ) : method ? (
        <LeaderboardPanel
          key={JSON.stringify([cohort.id, method.filters])}
          rows={groups.data}
          method={method}
          cohort={cohort}
        />
      ) : (
        <p className="text-sm text-muted-foreground">
          No ranking method covers these metrics. Choose another comparison group.
        </p>
      )}
    </>
  )
}

function ManifestView({ owner, manifest }: { owner: string; manifest: LeaderboardManifest }) {
  const [params, setParams] = useSearchParams()
  const workspace = readWorkspace(params)
  const requested = params.get('cohort') ?? manifest.default_cohort
  const cohort =
    manifest.cohorts.find((c) => c.id === requested) ??
    manifest.cohorts.find((c) => c.id === manifest.default_cohort) ??
    manifest.cohorts[0]
  return (
    <>
      {cohort ? (
        <>
          {requested !== cohort.id && (
            <p className="text-sm text-muted-foreground">
              The requested group is unavailable. Showing {cohort.label}.
            </p>
          )}
          <SelectedGroup
            owner={owner}
            manifest={manifest}
            cohort={cohort}
            requested={params.get('method') || 'win'}
            choose={(group, nextMethod) => {
              const next = group === cohort.id ? new URLSearchParams(params) : new URLSearchParams()
              if (workspace) next.set('workspace', workspace)
              next.set('view', 'leaderboard')
              next.set('cohort', group)
              next.set('method', nextMethod)
              for (const key of ['sort', 'order', 'page']) next.delete(key)
              setParams(next)
            }}
          />
        </>
      ) : (
        <p className="py-5">No comparable strategy variants were found in the saved research.</p>
      )}
      <Coverage manifest={manifest} />
    </>
  )
}

export default function StrategyLeaderboard() {
  const owner = useAuthStore((s) => s.user?.username ?? 'account')
  const [params] = useSearchParams()
  const workspace = readWorkspace(params)
  const query = useQuery({
    queryKey: ['strategy-leaderboard', owner, 'manifest', workspace],
    queryFn: ({ signal }) => loadLeaderboard(signal, workspace),
    retry: false,
    refetchOnMount: 'always',
    refetchOnWindowFocus: false,
    gcTime: 0,
  })
  return (
    <section className="mx-auto max-w-7xl min-w-0 space-y-4 px-4 py-5 sm:px-6">
      {!workspace && (
        <a
          href="/scanner-research?view=archive"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:underline"
        >
          <ArrowLeft className="size-4" aria-hidden /> Research archive
        </a>
      )}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
          <Trophy aria-hidden className="size-6 text-teal-700 dark:text-teal-400" />
          {workspace ? workspaceNames[workspace] + ' leaderboard' : 'Strategy Leaderboard'}
        </h1>
        <div className="flex items-center gap-3">
          {query.data && (
            <span className="text-xs text-muted-foreground">
              Updated{' '}
              {new Date(query.data.generated * 1000).toLocaleString('en-IN', {
                timeZone: 'Asia/Kolkata',
                dateStyle: 'medium',
                timeStyle: 'short',
              })}{' '}
              IST
            </span>
          )}
          <Button
            size="sm"
            variant="outline"
            disabled={query.isFetching}
            onClick={() => void query.refetch()}
          >
            <RefreshCw
              aria-hidden
              className={cn(query.isFetching && 'animate-spin motion-reduce:animate-none')}
            />
            Refresh
          </Button>
        </div>
      </div>
      {query.isFetching ? (
        <output className="block py-10 text-center text-sm text-muted-foreground">
          Loading saved rankings…
        </output>
      ) : query.isError ? (
        <Notice error={query.error} />
      ) : (
        query.data && <ManifestView key={owner} owner={owner} manifest={query.data} />
      )}
    </section>
  )
}
