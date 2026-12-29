import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, render, renderHook, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router'
import { beforeEach, expect, it, vi } from 'vitest'
import { webClient } from '@/api/client'
import { type ArchiveSummary, researchArchive } from '@/api/researchArchive'
import { loadResearchActivity, type ResearchActivityItem } from '@/api/researchLibrary'
import { ChartinkActivity } from '@/components/research/ChartinkActivity'
import { recentStudy, useRememberArchive, useRememberPattern } from '@/hooks/useResearchRecents'
import ResearchEntry from './ResearchEntry'

vi.mock('@/api/client', () => ({ webClient: { get: vi.fn() } }))
vi.mock('@/api/researchLibrary', () => ({ loadResearchActivity: vi.fn() }))
vi.mock('@/api/researchArchive', async (original) => ({
  ...(await original<typeof import('@/api/researchArchive')>()),
  researchArchive: { list: vi.fn(), get: vi.fn() },
}))

const job: ResearchActivityItem = {
  id: 'j1',
  experiment_id: 'e1',
  kind: 'portfolio_backtest',
  name: 'Breakout sample',
  status: 'running',
  progress: 43,
  updated_at: 1,
}
const activity = (items: ResearchActivityItem[]) => ({
  items,
  total: items.length,
  worker_online: true,
})
beforeEach(() => {
  vi.resetAllMocks()
  sessionStorage.clear()
  vi.mocked(webClient.get).mockResolvedValue({ data: { items: [], next: null } })
  vi.mocked(loadResearchActivity).mockResolvedValue(activity([]))
  vi.mocked(researchArchive.list).mockResolvedValue({
    items: [],
    total: 0,
    offset: 0,
    limit: 30,
    counts: {},
    warnings: [],
  })
})
function Location() {
  const location = useLocation()
  return <span data-testid="url">{location.search}</span>
}
function show(dashboard = false) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/scanner-research']}>
        {dashboard ? <ChartinkActivity dashboard /> : <ResearchEntry />}
        <Location />
      </MemoryRouter>
    </QueryClientProvider>
  )
  return client
}

it('keeps each archive and leaderboard scoped, including a direct Python search and reset', async () => {
  const user = userEvent.setup()
  show()
  for (const [name, id] of [
    ['Chartink CSV', 'chartink'],
    ['Python strategies', 'python'],
    ['Visual patterns', 'patterns'],
  ]) {
    const card = within(screen.getByRole('region', { name }))
    for (const label of ['Archive', 'Leaderboard']) {
      expect(card.getByRole('link', { name: label + ' · ' + name })).toHaveAttribute(
        'href',
        '/scanner-research?workspace=' + id + '&view=' + label.toLowerCase()
      )
    }
  }
  expect(researchArchive.list).toHaveBeenCalledTimes(3)
  expect(vi.mocked(researchArchive.list).mock.calls.map(([filter]) => filter)).toEqual(
    ['chartink', 'python', 'patterns'].map((workspace) => ({ workspace, q: '', limit: 1 }))
  )
  expect(researchArchive.get).not.toHaveBeenCalled()
  await user.type(screen.getByRole('searchbox'), 'BTST & RSI{Enter}')
  expect(await screen.findByText(/No matching records/)).toBeVisible()
  expect(researchArchive.list).toHaveBeenLastCalledWith(
    expect.objectContaining({ workspace: 'python', q: 'BTST & RSI' }),
    expect.any(AbortSignal)
  )
  expect(screen.queryByLabelText('Source')).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(screen.getByTestId('url')).toHaveTextContent('workspace=python')
  expect(screen.getByTestId('url')).not.toHaveTextContent('q=')
  expect(screen.getByRole('link', { name: 'Leaderboard' })).toHaveAttribute(
    'href',
    '/scanner-research?workspace=python&view=leaderboard'
  )
})

const study = (workspace = 'python'): ArchiveSummary => ({
  id: 'local_' + workspace,
  title: workspace + ' record',
  source: 'local',
  family: 'Example',
  kind: 'backtest',
  status: 'Saved',
  summary: 'Example only',
  scope: '',
  updated_at: 1,
})

it('opens a scoped saved record in each workspace on first visit without running a test', async () => {
  vi.mocked(researchArchive.list).mockImplementation(async ({ workspace }) => ({
    items: [study(workspace)],
    total: 1,
    offset: 0,
    limit: 1,
    counts: {},
    warnings: [],
  }))
  show()
  for (const workspace of ['chartink', 'python', 'patterns']) {
    const link = await screen.findByRole('link', { name: new RegExp(workspace + ' record') })
    expect(link).toHaveAttribute(
      'href',
      `/scanner-research?workspace=${workspace}&view=archive&id=local_${workspace}` +
        (workspace === 'patterns' ? '&source=local' : '')
    )
  }
  expect(researchArchive.get).not.toHaveBeenCalled()
  expect(webClient.get).toHaveBeenCalledWith(
    '/scanner-research/api/patterns/history',
    expect.any(Object)
  )
})

it('prefers the newest native pattern over an older supporting study', async () => {
  vi.mocked(webClient.get).mockResolvedValue({
    data: { items: [{ id: 'a'.repeat(32), label: 'Newer pattern', created_at: 2 }], next: null },
  })
  vi.mocked(researchArchive.list).mockImplementation(async ({ workspace }) => ({
    items: [study(workspace)],
    total: 1,
    offset: 0,
    limit: 1,
    counts: {},
    warnings: [],
  }))
  show()
  expect(await screen.findByRole('link', { name: /Newer pattern/ })).toHaveAttribute(
    'href',
    '/scanner-research?workspace=patterns&view=patterns&editW=' + 'a'.repeat(32)
  )
  expect(screen.queryByText('patterns record')).toBeNull()
})

it('resumes an explicitly opened variant and pattern privately, with no extra archive fetch', async () => {
  const params = new URLSearchParams({
    file: 'first.csv',
    variant: 'R1',
    line: '14',
    group: 'abc',
    back: 'method=net',
    q: 'never store this',
  })
  renderHook(() => useRememberArchive('account', 'python', '', study(), params))
  expect(recentStudy('account', 'python')).toBeUndefined()
  renderHook(() => useRememberArchive('account', 'python', 'local_python', study(), params))
  renderHook(() => useRememberPattern({ id: 'b'.repeat(32), label: 'Wave', created_at: 1 }))
  expect(recentStudy('someone else', 'python')).toBeUndefined()
  show()
  const resume = screen.getByRole('link', { name: /R1 · python record.*Resume/ })
  expect(resume).toHaveAttribute(
    'href',
    '/scanner-research?workspace=python&view=archive&id=local_python&variant=R1&line=14&file=first.csv&group=abc&back=method%3Dnet'
  )
  expect(screen.getByRole('link', { name: /Wave.*Resume/ })).toHaveAttribute(
    'href',
    '/scanner-research?workspace=patterns&view=patterns&editW=' + 'b'.repeat(32)
  )
  expect(researchArchive.list).toHaveBeenCalledTimes(1)
  expect(webClient.get).not.toHaveBeenCalled()
  await screen.findByText('No saved research yet')
})

it.each([
  true,
  false,
])('shows a linked running icon only while confirmed, including on dashboard %s', async (dashboard) => {
  vi.mocked(loadResearchActivity).mockResolvedValueOnce(activity([job]))
  const client = show(dashboard)
  const running = await screen.findByText('Backtest · Running')
  expect(running.querySelector('svg')).toHaveClass('animate-spin', 'motion-reduce:animate-none')
  expect(screen.getByRole('progressbar')).toHaveAttribute('value', '43')
  expect(screen.getByRole('link', { name: 'View progress' })).toHaveAttribute(
    'href',
    '/scanner-research?workspace=chartink&experiment=e1&view=results&job=j1'
  )
  await act(async () => {
    await client.invalidateQueries({ queryKey: ['chartink-activity'] })
  })
  await waitFor(() =>
    expect(screen.queryByRole('region', { name: 'Chartink activity' })).toBeNull()
  )
})

it('distinguishes preparation, queued jobs and missing worker confirmations', async () => {
  vi.mocked(loadResearchActivity).mockResolvedValue(
    activity([
      { ...job, kind: 'portfolio_prepare' },
      { ...job, id: 'j2', status: 'unconfirmed' },
      { ...job, id: 'j3', status: 'queued', kind: 'portfolio_optimize' },
    ])
  )
  show()
  const prep = await screen.findByText('Preparing data')
  expect(prep).toBeVisible()
  expect(prep.querySelector('svg')).not.toHaveClass('animate-spin')
  expect(screen.getByText('Backtest · Status unconfirmed')).toBeVisible()
  expect(screen.getByText('Optimisation · Queued')).toBeVisible()
  expect(screen.queryByText('Backtest · Running')).toBeNull()
  expect(screen.getAllByRole('link', { name: 'View progress' })).toHaveLength(2)
})
