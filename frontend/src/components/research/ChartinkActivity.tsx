import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, CircleAlert, Clock3, Database, LoaderCircle } from 'lucide-react'
import { Link } from 'react-router'
import { loadResearchActivity, type ResearchActivityItem } from '@/api/researchLibrary'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/stores/authStore'

const kinds: Record<string, string> = {
  portfolio_backtest: 'Backtest',
  backtest: 'Backtest',
  portfolio_optimize: 'Optimisation',
  optimize: 'Optimisation',
  research: 'Optimisation',
  sensitivity: 'What-if',
  portfolio_prepare: 'Data preparation',
  prepare: 'Data preparation',
  acquire: 'Data download',
  portfolio_analysis: 'Report analysis',
  evidence_update: 'Updating evidence',
}

function progressLink(item: ResearchActivityItem) {
  const query = new URLSearchParams({ workspace: 'chartink' })
  if (item.kind === 'portfolio_prepare' || item.kind === 'portfolio_analysis') return null
  if (item.kind === 'portfolio_backtest' || item.kind === 'portfolio_optimize') {
    if (item.experiment_id) {
      query.set('experiment', item.experiment_id)
      query.set('view', 'results')
    }
  } else query.set('legacy', '1')
  query.set('job', item.id)
  return `/scanner-research?${query}`
}

function Run({ item }: { item: ResearchActivityItem }) {
  const running = item.status === 'running'
  const preparing = ['portfolio_prepare', 'prepare', 'acquire'].includes(item.kind)
  const Icon = running
    ? preparing
      ? Database
      : LoaderCircle
    : item.status === 'unconfirmed'
      ? CircleAlert
      : Clock3
  const link = progressLink(item)
  const state = {
    running: 'Running',
    queued: 'Queued',
    pausing: 'Pausing',
    cancelling: 'Cancelling',
    unconfirmed: 'Status unconfirmed',
  }[item.status]
  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3 text-sm">
      <span
        className={cn(
          'inline-flex items-center gap-2 font-medium',
          running && !preparing ? 'text-teal-700 dark:text-teal-300' : 'text-muted-foreground'
        )}
      >
        <Icon
          aria-hidden="true"
          className={cn(
            'size-4',
            running && !preparing && 'animate-spin motion-reduce:animate-none'
          )}
        />
        {running && preparing
          ? item.kind === 'acquire'
            ? 'Fetching data'
            : 'Preparing data'
          : `${kinds[item.kind] ?? 'Research'} · ${state}`}
      </span>
      <span className="min-w-0 basis-full [overflow-wrap:anywhere] sm:flex-1" title={item.name}>
        {item.name}
      </span>
      {running && (
        <span className="flex items-center gap-2 tabular-nums">
          <progress
            className="h-1.5 w-20 accent-teal-600"
            max="100"
            value={item.progress}
            aria-label={item.name}
          />
          {item.progress}%
        </span>
      )}
      {link && (
        <Link className="inline-flex items-center gap-1 font-medium hover:underline" to={link}>
          View progress <ArrowUpRight className="size-4" aria-hidden />
        </Link>
      )}
    </li>
  )
}

/** Only poll the signed-in account's research queue. Never start or manage a job here. */
export function ChartinkActivity({
  dashboard = false,
  experiment,
  displayed,
}: {
  dashboard?: boolean
  experiment?: string
  displayed?: Set<string>
}) {
  const owner = useAuthStore((s) => s.user?.username ?? 'account')
  const query = useQuery({
    queryKey: ['chartink-activity', owner],
    queryFn: ({ signal }) => loadResearchActivity(signal),
    retry: false,
    refetchInterval: (q) => (q.state.data?.total ? 5000 : 15000),
    refetchOnMount: 'always',
    refetchOnWindowFocus: 'always',
    gcTime: 0,
  })
  if (query.isError)
    return dashboard ? null : (
      <output className="block text-sm text-muted-foreground">
        Chartink activity unavailable.{' '}
        <button type="button" className="underline" onClick={() => void query.refetch()}>
          Retry
        </button>
      </output>
    )
  const jobs = query.data?.items.filter(
    (item) => (!experiment || item.experiment_id === experiment) && !displayed?.has(item.id)
  )
  if (!jobs?.length) return null
  return (
    <section
      aria-label="Chartink activity"
      className="rounded-xl border border-teal-600/30 bg-teal-500/5 px-4 pt-3"
    >
      <h2 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        Chartink CSV · Current activity
      </h2>
      {!query.data?.worker_online && jobs.some((item) => item.status === 'queued') && (
        <p className="pt-2 text-xs text-muted-foreground">
          Queued jobs are waiting for the research worker.
        </p>
      )}
      <ul className="divide-y">
        {jobs.map((item) => (
          <Run key={item.id} item={item} />
        ))}
      </ul>
    </section>
  )
}
