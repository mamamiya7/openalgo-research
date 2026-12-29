import { useEffect, useState } from 'react'
import type { ArchiveSummary } from '@/api/researchArchive'
import type { ExperimentSummary } from '@/api/researchLibrary'
import type { Summary } from '@/api/visualResearch'
import { archiveKinds, labelFor } from '@/lib/researchArchive'
import { type Workspace, workspaceHref } from '@/lib/researchWorkspaces'
import { useAuthStore } from '@/stores/authStore'

export type RecentStudy = {
  title: string
  kind: string
  href: string
  timestamp: number
}

// One shortcut per workspace and signed-in tab. Never retain a report, draft or run payload.
function storageKey(owner: string, workspace: Workspace) {
  return `research:last:${workspace}:${owner}`
}

function useRemember(owner: string, workspace: Workspace | undefined, item?: RecentStudy) {
  const { title, kind, href } = item ?? {}
  useEffect(() => {
    const user = useAuthStore.getState().user
    if (!workspace || !href || !title || !kind || (user?.username ?? 'account') !== owner) return
    try {
      sessionStorage.setItem(
        storageKey(owner, workspace),
        JSON.stringify({ title, kind, href, timestamp: Date.now() / 1000 })
      )
    } catch {
      // The latest saved research is still available with browser storage disabled.
    }
  }, [owner, workspace, title, kind, href])
}

export function recentStudy(owner: string, workspace: Workspace): RecentStudy | undefined {
  try {
    const raw = sessionStorage.getItem(storageKey(owner, workspace))
    if (!raw) return
    const item = JSON.parse(raw)
    const user = useAuthStore.getState().user
    if (
      (user?.username ?? 'account') === owner &&
      typeof item?.href === 'string' &&
      item.href.startsWith(`/scanner-research?workspace=${workspace}&`) &&
      typeof item.title === 'string' &&
      typeof item.kind === 'string' &&
      Number.isFinite(new Date(item.timestamp * 1000).getTime())
    )
      return item
  } catch {
    // Missing or invalid browser state is equivalent to a first visit.
  }
}

export function archiveStudy(workspace: Workspace, item: ArchiveSummary, params?: URLSearchParams) {
  const target = new URLSearchParams({ workspace, view: 'archive', id: item.id })
  if (workspace === 'patterns') target.set('source', 'local')
  for (const key of ['variant', 'line', 'file', 'group', 'back']) {
    const value = params?.get(key)
    if (value) target.set(key, value)
  }
  const variant = target.get('variant')
  return {
    title: variant && !/^[a-f0-9]{32,}$/i.test(variant) ? `${variant} · ${item.title}` : item.title,
    kind: workspace === 'patterns' ? 'Supporting study' : labelFor(archiveKinds, item.kind),
    href: '/scanner-research?' + target.toString(),
    timestamp: item.updated_at,
  }
}

export function useRememberArchive(
  owner: string,
  workspace: Workspace | undefined,
  id: string,
  item: ArchiveSummary | undefined,
  params: URLSearchParams
) {
  // Ignore default list previews and failed deep links.
  useRemember(
    owner,
    workspace,
    workspace && item?.id === id ? archiveStudy(workspace, item, params) : undefined
  )
}

export function patternStudy(item: Summary): RecentStudy {
  return {
    title: item.label,
    kind: 'Pattern search',
    href: workspaceHref('patterns') + '&editW=' + encodeURIComponent(item.id),
    timestamp: item.created_at,
  }
}

export function useRememberPattern(item: Summary | null) {
  // A previously opened chart cannot become the next signed-in user's shortcut.
  const [owner] = useState(() => useAuthStore.getState().user?.username ?? 'account')
  useRemember(owner, 'patterns', item ? patternStudy(item) : undefined)
}

export function useRememberExperiment(
  owner: string,
  item: ExperimentSummary,
  view: string,
  params: URLSearchParams
) {
  const target = new URLSearchParams({ workspace: 'chartink', experiment: item.id, view })
  for (const key of ['job', 'version', 'comparison', 'decision', 'shortlist']) {
    const value = params.get(key)
    if (value) target.set(key, value)
  }
  useRemember(owner, 'chartink', {
    title: item.chosen_setup?.name || item.name,
    kind: 'Experiment',
    href: '/scanner-research?' + target.toString(),
    timestamp: item.updated_at,
  })
}
