import { useQuery } from '@tanstack/react-query'
import {
  Archive,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  Search,
  Trophy,
} from 'lucide-react'
import { useSearchParams } from 'react-router'
import { type ArchivePage, researchArchive } from '@/api/researchArchive'
import { ArchiveRecordDetail, RecordType } from '@/components/research/ArchiveRecordDetail'
import {
  ArchiveSelection,
  ReturnToLeaderboard,
  selectionParams,
} from '@/components/research/ArchiveSelection'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useResearchArchive } from '@/hooks/useResearchArchive'
import { researchError } from '@/hooks/useResearchExperiment'
import { useRememberArchive } from '@/hooks/useResearchRecents'
import { archiveDate, archiveKinds, archiveSources, labelFor } from '@/lib/researchArchive'
import { archiveStage } from '@/lib/researchReview'
import { readWorkspace, workspaceNames } from '@/lib/researchWorkspaces'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/stores/authStore'

const pageSize = 30
const amount = (n: number) => n.toLocaleString('en-IN')
const selectStyle =
  'h-9 min-w-0 rounded-md border border-input bg-background px-2 text-sm shadow-xs focus-visible:outline-2 focus-visible:outline-ring'

function ArchiveList({
  page,
  selected,
  open,
  changePage,
  clear,
}: {
  page: ArchivePage
  selected: string
  open: (id: string) => void
  changePage: (offset: number) => void
  clear: () => void
}) {
  const { items, offset, limit, total } = page
  const end = offset + items.length
  return (
    <div className="overflow-hidden rounded-xl border bg-card">
      <div className="flex items-center justify-between gap-2 border-b px-4 py-2">
        <output className="text-xs font-medium tabular-nums text-muted-foreground">
          {items.length
            ? `${amount(offset + 1)}–${amount(end)} of ${amount(total)} records`
            : 'No records on this page'}
        </output>
        <div className="flex gap-1">
          <Button
            variant="outline"
            size="icon-sm"
            aria-label="Previous page"
            disabled={!offset}
            onClick={() => changePage(Math.max(0, offset - limit))}
          >
            <ChevronLeft aria-hidden="true" />
          </Button>
          <Button
            variant="outline"
            size="icon-sm"
            aria-label="Next page"
            disabled={end >= total || !items.length}
            onClick={() => changePage(offset + limit)}
          >
            <ChevronRight aria-hidden="true" />
          </Button>
        </div>
      </div>
      {!items.length && (
        <div className="space-y-3 p-5">
          <p className="text-sm text-muted-foreground">
            No matching records. Try another keyword or clear the filters.
          </p>
          <Button variant="outline" size="sm" onClick={clear}>
            Clear filters
          </Button>
        </div>
      )}
      <ul className="max-h-[65dvh] divide-y overflow-y-auto overscroll-contain">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              aria-current={item.id === selected ? 'true' : undefined}
              onClick={() => open(item.id)}
              className={cn(
                'block w-full space-y-1.5 border-l-[3px] px-4 py-3 text-left [overflow-wrap:anywhere] hover:bg-accent/60 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring',
                item.id === selected ? 'border-l-primary bg-primary/5' : 'border-l-transparent'
              )}
            >
              <span className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
                <span className="flex flex-wrap items-center gap-2">
                  <RecordType kind={item.kind} />
                  <span>{archiveStage(item.status)}</span>
                </span>
                <span className="shrink-0">{archiveDate(item.updated_at)}</span>
              </span>{' '}
              <span className="line-clamp-2 text-sm font-semibold">{item.title}</span>{' '}
              <span className="block truncate text-xs text-muted-foreground">
                {Array.from(
                  new Set([item.family, labelFor(archiveSources, item.source)].filter(Boolean))
                ).join(' · ')}
              </span>{' '}
              {item.status && <span className="block text-xs font-medium">{item.status}</span>}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function ArchiveFilters({
  scoped,
  q,
  kind,
  source,
  counts,
  update,
}: {
  scoped: boolean
  q: string
  kind: string
  source: string
  counts?: ArchivePage['counts']
  update: (field: string, value: string) => void
}) {
  return (
    <div
      className={cn(
        'grid grid-cols-2 gap-2',
        scoped ? 'sm:grid-cols-[minmax(0,1fr)_auto]' : 'sm:grid-cols-[minmax(0,1fr)_auto_auto]'
      )}
    >
      <div className="relative col-span-2 sm:col-span-1">
        <Search
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-2.5 size-4 text-muted-foreground"
        />
        <Input
          aria-label="Search archive"
          type="search"
          maxLength={200}
          value={q}
          onChange={(event) => update('q', event.target.value)}
          className="pl-9"
          placeholder="Search strategies, rules or findings"
        />
      </div>
      <select
        className={selectStyle}
        aria-label="Record type"
        value={kind}
        onChange={(event) => update('kind', event.target.value)}
      >
        <option value="">All types</option>
        {Object.entries(archiveKinds).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
            {counts ? ` (${amount(counts[value] ?? 0)})` : ''}
          </option>
        ))}
      </select>
      {!scoped && (
        <select
          className={selectStyle}
          aria-label="Source"
          value={source}
          onChange={(event) => update('source', event.target.value)}
        >
          <option value="">All sources</option>
          {Object.entries(archiveSources).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      )}
    </div>
  )
}

export default function ResearchArchive() {
  const owner = useAuthStore((state) => state.user?.username ?? 'account')
  const [params, setParams] = useSearchParams()
  const workspace = readWorkspace(params)
  const q = (params.get('q') ?? '').slice(0, 200)
  const kind = params.get('kind') ?? ''
  const source = workspace ? '' : (params.get('source') ?? '')
  const id = params.get('id') ?? ''
  const focused = Boolean(id && params.has('variant'))
  const offset = Math.min(
    10_000_000,
    Math.max(0, Number.parseInt(params.get('offset') ?? '', 10) || 0)
  )
  const page = useResearchArchive(owner, {
    workspace,
    q: q.trim(),
    offset,
    limit: pageSize,
    kind: Object.hasOwn(archiveKinds, kind) ? kind : undefined,
    source: Object.hasOwn(archiveSources, source) ? source : undefined,
  })
  const selected = id || page.data?.items[0]?.id || ''
  const detail = useQuery({
    queryKey: ['research-archive', owner, workspace, 'item', selected],
    queryFn: ({ signal }) =>
      workspace
        ? researchArchive.get(selected, signal, workspace)
        : researchArchive.get(selected, signal),
    enabled: Boolean(selected),
    retry: false,
    staleTime: 0,
    refetchOnMount: 'always',
  })

  useRememberArchive(owner, workspace, id, detail.isSuccess ? detail.data : undefined, params)

  function update(key: string, value: string) {
    const next = new URLSearchParams(params)
    for (const field of selectionParams) next.delete(field)
    if (key !== 'id') next.delete('id')
    if (!['id', 'offset'].includes(key)) next.delete('offset')
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: key === 'q' })
  }
  const open = (recordId: string) => update('id', recordId)
  const clear = () =>
    setParams({
      view: 'archive',
      ...(workspace && { workspace }),
      ...(workspace === 'patterns' && { source: 'local' }),
    })
  const busy = page.isFetching || detail.isFetching
  return (
    <section className="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6">
      <header className="space-y-3">
        {!workspace && (
          <Button asChild variant="link" size="sm" className="p-0">
            <a href="/scanner-research">
              <ArrowLeft aria-hidden="true" />
              Backtest &amp; Optimize
            </a>
          </Button>
        )}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="mr-auto flex items-center gap-2 text-2xl font-semibold tracking-tight">
            <Archive aria-hidden="true" className="size-6 text-primary" />{' '}
            {workspace
              ? workspace === 'patterns'
                ? 'Supporting studies'
                : `${workspaceNames[workspace]} archive`
              : 'Research archive'}
          </h1>
          {focused && <ReturnToLeaderboard params={params} />}
          {!workspace && (
            <Button size="sm" variant="outline" asChild>
              <a href="/scanner-research?view=leaderboard">
                <Trophy aria-hidden="true" />
                Strategy Leaderboard
              </a>
            </Button>
          )}
          <Button
            variant="outline"
            size="sm"
            disabled={busy || page.isPending}
            onClick={() => {
              void page.refetch()
              if (selected) void detail.refetch()
            }}
          >
            <RefreshCw
              aria-hidden="true"
              className={cn(busy && 'animate-spin motion-reduce:animate-none')}
            />
            Refresh
          </Button>
        </div>
        <p className="text-sm text-muted-foreground">
          {workspace === 'python'
            ? 'Browse saved local Python studies, simulations and reports. New results appear here after the research archive syncs.'
            : workspace === 'chartink'
              ? 'Find previous signal runs, optimisations and their saved reports.'
              : 'Review previous backtests, what-if scenarios and simulations before starting a new study.'}
        </p>
      </header>
      <ArchiveFilters
        scoped={Boolean(workspace)}
        q={q}
        kind={kind}
        source={source}
        counts={page.data?.counts}
        update={update}
      />
      {page.data?.warnings.map((warning) => (
        <Alert key={warning} variant="warning">
          <AlertDescription>{warning}</AlertDescription>
        </Alert>
      ))}
      {page.isError && (
        <Alert variant="destructive">
          <AlertDescription>{researchError(page.error)}</AlertDescription>
        </Alert>
      )}
      <div className="grid min-w-0 items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className={cn('min-w-0', id && 'hidden lg:block')}>
          {page.isPending && (
            <output className="text-sm text-muted-foreground">Searching research…</output>
          )}
          {page.data && (
            <ArchiveList
              key={JSON.stringify([owner, q, source, kind, offset])}
              page={page.data}
              selected={selected}
              open={open}
              clear={clear}
              changePage={(value) => update('offset', String(value))}
            />
          )}
        </div>
        {selected && (
          <div
            className={cn(
              'min-w-0 space-y-4 rounded-xl border bg-card p-4 sm:p-6',
              !id && 'hidden lg:block'
            )}
          >
            <Button variant="outline" size="sm" className="lg:hidden" onClick={() => open('')}>
              <ArrowLeft aria-hidden="true" />
              Back to results
            </Button>
            {detail.isPending && (
              <output className="text-sm text-muted-foreground">Opening saved record…</output>
            )}
            {detail.isError && (
              <Alert variant="destructive">
                <AlertDescription>{researchError(detail.error)}</AlertDescription>
              </Alert>
            )}
            {focused && detail.isSuccess && !detail.isFetching && (
              <ArchiveSelection record={detail.data} params={params} />
            )}
            {detail.isSuccess && (
              <ArchiveRecordDetail record={detail.data} open={open} focused={focused} />
            )}
          </div>
        )}
      </div>
    </section>
  )
}
