export const workspaceNames = {
  chartink: 'Chartink CSV',
  python: 'Python strategies',
  patterns: 'Visual patterns',
} as const

export type Workspace = keyof typeof workspaceNames
export type Destination = 'work' | 'archive' | 'leaderboard'

export function readWorkspace(params: URLSearchParams): Workspace | undefined {
  const value = params.get('workspace')
  return value && Object.hasOwn(workspaceNames, value) ? (value as Workspace) : undefined
}

export function workspaceHref(workspace: Workspace, destination: Destination = 'work') {
  const params = new URLSearchParams({ workspace })
  if (destination !== 'work') params.set('view', destination)
  else if (workspace === 'patterns') params.set('view', 'patterns')
  else if (workspace === 'python') params.set('view', 'archive')
  return '/scanner-research?' + params.toString()
}
