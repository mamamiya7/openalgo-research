import { useQuery } from '@tanstack/react-query'
import {
  Archive,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  ChartSpline,
  FileSpreadsheet,
  History,
  SquareCode,
  Trophy,
} from 'lucide-react'
import { Link, useNavigate } from 'react-router'
import { webClient } from '@/api/client'
import type { Summary } from '@/api/visualResearch'
import { ChartinkActivity } from '@/components/research/ChartinkActivity'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useResearchArchive } from '@/hooks/useResearchArchive'
import { archiveStudy, patternStudy, recentStudy } from '@/hooks/useResearchRecents'
import { archiveDate } from '@/lib/researchArchive'
import {
  type Destination,
  type Workspace,
  workspaceHref,
  workspaceNames,
} from '@/lib/researchWorkspaces'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/stores/authStore'

const choices = [
  {
    id: 'chartink',
    icon: FileSpreadsheet,
    color: 'bg-teal-500/10 text-teal-700 dark:text-teal-300',
    description: 'Import scanner signals or refine a saved CSV backtest.',
    action: 'Open backtests',
  },
  {
    id: 'python',
    icon: SquareCode,
    color: 'bg-sky-500/10 text-sky-700 dark:text-sky-300',
    description: 'Find saved backtests, what-if studies and Monte Carlo simulations.',
    action: 'Browse studies',
  },
  {
    id: 'patterns',
    icon: ChartSpline,
    color: 'bg-violet-500/10 text-violet-700 dark:text-violet-300',
    description: 'Draw a wave or upload a chart to study what happened next.',
    action: 'Open pattern editor',
  },
] as const

function RecentRow({ workspace }: { workspace: Workspace }) {
  const owner = useAuthStore((state) => state.user?.username ?? 'account')
  const opened = recentStudy(owner, workspace)
  const archive = useResearchArchive(owner, { workspace, q: '', limit: 1 }, !opened)
  const patterns = useQuery({
    queryKey: ['recent-pattern-search', owner],
    // One page of saved summaries. Opening the editor's overview would also open Historify.
    queryFn: async ({ signal }) => {
      const { data } = await webClient.get<{ items: Summary[] }>(
        '/scanner-research/api/patterns/history',
        { signal, timeout: 10000 }
      )
      return data.items[0] ?? null
    },
    enabled: workspace === 'patterns' && !opened,
    retry: false,
    refetchOnWindowFocus: false,
    gcTime: 0,
  })
  const saved = archive.data?.items[0]
  const native = workspace === 'patterns' && patterns.data
  const study =
    opened ??
    (native && (!saved || native.created_at >= saved.updated_at)
      ? patternStudy(native)
      : saved && archiveStudy(workspace, saved))
  const name = workspaceNames[workspace]
  const row =
    'grid gap-1 px-4 py-3 text-sm sm:grid-cols-[10rem_minmax(0,1fr)_auto] sm:items-center sm:gap-4'
  const label = <span className="text-sm text-muted-foreground">{name}</span>
  if (!study) {
    const loading = archive.isFetching || (workspace === 'patterns' && patterns.isFetching)
    const missing =
      archive.isError ||
      archive.data?.warnings.length ||
      (workspace === 'patterns' && patterns.isError)
    return (
      <div className={row}>
        {label}
        <span className="text-muted-foreground">
          {loading
            ? 'Checking recent research…'
            : missing
              ? 'Recent research unavailable'
              : 'No saved research yet'}
        </span>
      </div>
    )
  }
  return (
    <Link
      className={cn(
        row,
        'group hover:bg-muted/50 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring'
      )}
      to={study.href}
    >
      {label}
      <span className="min-w-0">
        <span className="block truncate font-medium group-hover:underline" title={study.title}>
          {study.title}
        </span>
        <span className="mt-0.5 block text-xs text-muted-foreground">
          {study.kind} · {opened ? 'Opened' : 'Saved'} {archiveDate(study.timestamp)}
        </span>
      </span>
      <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
        {opened ? 'Resume' : 'Open'} <ArrowUpRight className="size-4" aria-hidden />
      </span>
    </Link>
  )
}

export function WorkspaceNav({
  workspace,
  selected,
}: {
  workspace: Workspace
  selected: Destination
}) {
  const links: [Destination, string][] = []
  if (workspace !== 'python')
    links.push(['work', workspace === 'chartink' ? 'Backtests' : 'Pattern editor'])
  links.push(['archive', 'Archive'], ['leaderboard', 'Leaderboard'])
  return (
    <div className="mx-auto max-w-7xl space-y-3 px-4 pt-5 sm:px-6">
      <Link
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:underline"
        to="/scanner-research"
      >
        <ArrowLeft aria-hidden className="size-4" /> Backtest &amp; Optimize
      </Link>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b pb-3">
        <span className="text-lg font-semibold">{workspaceNames[workspace]}</span>
        <nav className="flex flex-wrap gap-1" aria-label={workspaceNames[workspace]}>
          {links.map(([key, label]) => (
            <Button key={key} variant={key === selected ? 'secondary' : 'ghost'} size="sm" asChild>
              <Link
                to={workspaceHref(workspace, key)}
                aria-current={key === selected ? 'page' : undefined}
              >
                {label}
              </Link>
            </Button>
          ))}
        </nav>
      </div>
    </div>
  )
}

export default function ResearchHome() {
  const navigate = useNavigate()
  return (
    <section className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6 sm:py-9">
      <header className="space-y-1.5">
        <h1 className="text-2xl font-semibold tracking-tight">Backtest &amp; Optimize</h1>
        <p className="text-sm text-muted-foreground">
          Test ideas and review saved results. Manage running strategies separately under Automate.
        </p>
      </header>
      <ChartinkActivity />
      <div className="grid gap-4 lg:grid-cols-3">
        {choices.map(({ id, icon: Icon, color, action, description }) => (
          <section
            aria-label={workspaceNames[id]}
            key={id}
            className="flex min-w-0 flex-col overflow-hidden rounded-xl border bg-card shadow-sm"
          >
            <div className="flex flex-1 flex-col gap-3 p-4">
              <div className="flex items-center gap-2.5">
                <div className={cn('flex size-9 items-center justify-center rounded-lg', color)}>
                  <Icon className="size-5" aria-hidden />
                </div>
                <h2 className="text-lg font-semibold tracking-tight">{workspaceNames[id]}</h2>
              </div>
              <p className="flex-1 text-sm leading-relaxed text-muted-foreground">{description}</p>
              {id === 'python' ? (
                <form
                  className="flex gap-1.5"
                  onSubmit={(event) => {
                    event.preventDefault()
                    const q = String(new FormData(event.currentTarget).get('q') ?? '').trim()
                    navigate(
                      workspaceHref('python', 'archive') + (q ? '&q=' + encodeURIComponent(q) : '')
                    )
                  }}
                >
                  <Input
                    type="search"
                    name="q"
                    placeholder="Search saved research"
                    aria-label="Find a Python strategy"
                    maxLength={200}
                  />
                  <Button type="submit" variant="outline" size="icon" aria-label={action}>
                    <ArrowRight aria-hidden />
                  </Button>
                </form>
              ) : (
                <Button variant="outline" asChild>
                  <Link to={workspaceHref(id)} className="justify-between">
                    {action} <ArrowRight className="size-4" aria-hidden />
                  </Link>
                </Button>
              )}
            </div>
            <div className="flex items-center justify-around gap-1 border-t bg-muted/25 px-2 py-2">
              <Button variant="ghost" size="sm" asChild>
                <Link
                  to={workspaceHref(id, 'archive')}
                  aria-label={`Archive · ${workspaceNames[id]}`}
                >
                  <Archive aria-hidden />
                  Archive
                </Link>
              </Button>
              <Button variant="ghost" size="sm" asChild>
                <Link
                  to={workspaceHref(id, 'leaderboard')}
                  aria-label={`Leaderboard · ${workspaceNames[id]}`}
                >
                  <Trophy aria-hidden />
                  Leaderboard
                </Link>
              </Button>
            </div>
          </section>
        ))}
      </div>
      <section aria-label="Recent research" className="space-y-2.5">
        <h2 className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <History aria-hidden className="size-4 text-muted-foreground" />
          Recent research
        </h2>
        <div className="divide-y overflow-hidden rounded-xl border bg-card">
          {choices.map(({ id }) => (
            <RecentRow key={id} workspace={id} />
          ))}
        </div>
      </section>
    </section>
  )
}
