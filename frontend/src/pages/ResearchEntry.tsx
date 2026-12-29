import { lazy } from 'react'
import { useSearchParams } from 'react-router'
import { readWorkspace } from '@/lib/researchWorkspaces'
import ResearchHome, { WorkspaceNav } from '@/pages/ResearchHome'

const ResearchLibrary = lazy(() => import('@/pages/ResearchLibrary'))
const ResearchArchive = lazy(() => import('@/pages/ResearchArchive'))
const StrategyLeaderboard = lazy(() => import('@/pages/StrategyLeaderboard'))
const VisualPatterns = lazy(() => import('@/pages/VisualPatterns'))
const ScannerResearch = lazy(() => import('@/pages/ScannerResearch'))
const PatternHistory = lazy(() => import('@/pages/PatternHistory'))

export default function ResearchEntry() {
  const [params] = useSearchParams()
  const view = params.get('view')
  const workspace = readWorkspace(params)
  if (view === 'archive' || view === 'leaderboard' || workspace === 'python') {
    const mode = view === 'leaderboard' ? 'leaderboard' : 'archive'
    const nativePatterns = workspace === 'patterns' && params.get('source') !== 'local'
    return (
      <>
        {workspace && <WorkspaceNav workspace={workspace} selected={mode} />}
        {workspace === 'patterns' && mode === 'archive' && (
          <nav
            className="mx-auto flex max-w-7xl gap-4 px-4 pt-4 text-sm sm:px-6"
            aria-label="Pattern history"
          >
            <a
              aria-current={nativePatterns ? 'page' : undefined}
              className="aria-[current=page]:font-semibold hover:underline"
              href="/scanner-research?workspace=patterns&view=archive"
            >
              Saved searches
            </a>
            <a
              aria-current={!nativePatterns ? 'page' : undefined}
              className="aria-[current=page]:font-semibold hover:underline"
              href="/scanner-research?workspace=patterns&view=archive&source=local"
            >
              Supporting studies
            </a>
          </nav>
        )}
        {nativePatterns ? (
          <PatternHistory key={mode} mode={mode} />
        ) : mode === 'archive' ? (
          <ResearchArchive key={workspace} />
        ) : (
          <StrategyLeaderboard key={workspace} />
        )}
      </>
    )
  }
  if (view === 'patterns' || workspace === 'patterns')
    return (
      <>
        <WorkspaceNav workspace="patterns" selected="work" />
        <VisualPatterns />
      </>
    )
  if (params.get('legacy') === '1') return <ScannerResearch />
  if (
    workspace === 'chartink' ||
    ['experiment', 'chartink_import', 'job', 'library', 'q', 'offset', 'cursor', 'view'].some(
      (key) => params.has(key)
    )
  )
    return <ResearchLibrary />
  return <ResearchHome />
}
