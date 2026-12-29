import { gzipSync } from 'node:zlib'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  type ArchivePage,
  type ArchiveRecord,
  type ArchiveSummary,
  researchArchive,
} from '@/api/researchArchive'
import { readArchiveCsv } from '@/components/research/archiveCsv'
import { useAuthStore } from '@/stores/authStore'
import ResearchArchive from './ResearchArchive'

const first: ArchiveSummary = {
  id: 'local_first',
  title: 'Later entry',
  source: 'local',
  kind: 'what_if',
  status: 'Redundant',
  family: 'Opening range',
  summary: 'The timing shift left fills unchanged.',
  scope: 'First quarter',
  updated_at: 1700000000,
}
const second: ArchiveSummary = {
  ...first,
  id: 'local_second',
  title: 'Loss distribution',
  kind: 'monte_carlo',
  status: 'Simulated',
  summary: 'The sampled outcomes differed.',
}
const page: ArchivePage = {
  items: [first, second],
  total: 2,
  offset: 0,
  limit: 30,
  counts: { what_if: 1, monte_carlo: 1 },
  warnings: [],
}
const detail: ArchiveRecord = {
  ...first,
  basis: 'Matched the original fills.',
  revisit: 'Check again after a rule change.',
  table: [
    ['Timing', 'Trades'],
    ['Original', '27'],
    ['Later', '27'],
  ],
  related: [second],
  files: [
    { id: 'doc', label: 'Report', name: 'report.html', size: 2048, state: 'available' },
    { id: 'saved', label: 'Settings', name: 'settings.json', size: 50, state: 'missing' },
    { id: 'data', label: 'Ledger', name: 'trades.csv', size: 300, state: 'changed' },
  ],
  open_url: null,
}

function Location() {
  const { search } = useLocation()
  return <output data-testid="query">{search}</output>
}
function show(search = '') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/scanner-research?view=archive${search}`]}>
        <ResearchArchive />
        <Location />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

beforeEach(() => {
  vi.spyOn(researchArchive, 'list').mockResolvedValue(page)
  vi.spyOn(researchArchive, 'get').mockImplementation(async (id) =>
    id === first.id
      ? detail
      : {
          ...detail,
          ...second,
          files: [],
          related: [],
          table: [],
          open_url: '/scanner-research?job=example',
        }
  )
})
afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  sessionStorage.clear()
  useAuthStore.setState({ user: null })
})

describe('Research archive', () => {
  const rowPath =
    '&workspace=python&id=local_first&group=n1018-common&variant=003-38&line=2503&file=grid/followup.csv.gz'
  const source = {
    id: '0',
    label: 'Results',
    name: 'followup.csv.gz',
    size: 512,
    state: 'available' as const,
  }
  function installCsv() {
    const rows =
      'key,period,net,notes\r\n' +
      '003-38,training,0,"prior\r\nrows"\r\n'.repeat(2501) +
      '003-38,common,123456.2700,"one, ""two"""\r\n'
    vi.mocked(researchArchive.get).mockResolvedValue({ ...detail, files: [source] })
    const mock = vi.fn().mockImplementation(() =>
      Promise.resolve(
        new Response(gzipSync(rows), {
          headers: { 'content-type': 'application/octet-stream' },
        })
      )
    )
    vi.stubGlobal('fetch', mock)
    return mock
  }

  it('opens the exact logical row beyond preview limits, keeps precision and restores ranking filters', async () => {
    const user = userEvent.setup()
    const mock = installCsv()
    const back = '/scanner-research?workspace=python&view=leaderboard&min_trades=300'
    show(`${rowPath}&back=${encodeURIComponent(back)}`)
    expect(await screen.findByText('Selected source row')).toBeVisible()
    expect(screen.getByText(/Line 2,503 · common/)).toBeVisible()
    expect(screen.getByText('1,23,456.27')).toBeVisible()
    expect(screen.getByRole('link', { name: 'Back to leaderboard' })).toHaveAttribute('href', back)
    expect(screen.getByRole('link', { name: 'Original CSV' })).toHaveAttribute(
      'download',
      source.name
    )
    expect(screen.getAllByText('Exploratory')[0]).toBeVisible()
    await user.click(screen.getByText(/source fields at saved precision/))
    expect(screen.getByText('123456.2700')).toBeVisible()
    expect(screen.getByText('one, "two"')).toBeVisible()
    expect(mock).toHaveBeenCalledWith(
      '/scanner-research/api/library/archive/local_first/files/0',
      expect.objectContaining({ redirect: 'error' })
    )
    await user.click(screen.getByRole('button', { name: 'Back to results' }))
    expect(screen.getByTestId('query')).not.toHaveTextContent(/group=|file=|variant=|line=|back=/)
    expect(screen.queryByText('Selected source row')).toBeNull()
  })

  it.each([
    ['common', 'later'],
    ['003-38', '003-37'],
    ['2503', '2504'],
  ])('rejects an unmatched %s selection', async (term, replacement) => {
    installCsv()
    show(`${rowPath.replace(term, replacement)}&back=//outside.invalid`)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not verify the selected row')
    expect(screen.queryByText('123456.2700')).toBeNull()
    expect(screen.getByRole('link', { name: 'Back to leaderboard' }).getAttribute('href')).toMatch(
      /^\/scanner-research\?view=leaderboard/
    )
  })

  it('refuses a changed file without downloading it', async () => {
    const mock = installCsv()
    vi.mocked(researchArchive.get).mockResolvedValue({
      ...detail,
      files: [{ ...source, state: 'changed' }],
    })
    show(rowPath)
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not verify the selected row')
    expect(mock).not.toHaveBeenCalled()
  })

  it('streams a large lookup across split quotes, releasing the reader once the row is complete', async () => {
    const cancel = vi.fn()
    const encoder = new TextEncoder()
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(encoder.encode('key,notes\r\n'))
        controller.enqueue(encoder.encode(`prior,${'x'.repeat(5000)}\r\n`.repeat(900)))
        controller.enqueue(encoder.encode('042,"first line\r\n"'))
        controller.enqueue(encoder.encode('"second"" line"\r\n'))
      },
      cancel,
    })
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(body, {
          headers: { 'content-type': 'application/octet-stream' },
        })
      )
    )
    const file = { ...source, name: 'grid.csv', size: 5_000_000 }
    const signal = new AbortController().signal
    await expect(readArchiveCsv('local_first', file, signal, 250002)).rejects.toThrow()
    const result = await readArchiveCsv('local_first', file, signal, 902)
    expect(result.data).toEqual([['042', 'first line\r\n"second" line']])
    expect(cancel).toHaveBeenCalledOnce()
  })

  it('shows the exact indexed result for native studies without claiming to read a CSV', async () => {
    vi.mocked(researchArchive.get).mockResolvedValue({
      ...detail,
      source: 'research',
      id: 'research_2',
      files: [],
    })
    const manifest = {
      version: 1,
      generated: 1,
      methods: [],
      coverage: [],
      cohorts: [
        {
          id: 'native-test',
          count: 1,
          sources: ['research_2'],
          metrics: ['net'],
          file: '3',
        },
      ],
    }
    const payload = {
      version: 1,
      generated: 1,
      groups: {
        'native-test': [
          { id: 'saved', name: 'Full', source: 'research_2', file: 'Report', line: 0, net: 22 },
        ],
      },
    }
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(Response.json(manifest))
        .mockResolvedValueOnce(Response.json(payload))
    )
    show('&workspace=chartink&id=research_2&group=native-test&variant=saved&line=0&file=Report')
    expect(await screen.findByText('Selected leaderboard result')).toBeVisible()
    expect(screen.getAllByText('22')[0]).toBeVisible()
    expect(screen.queryByText('Selected source row')).toBeNull()
  })

  it('opens the saved evidence, suppresses unavailable links and follows related records', async () => {
    const user = userEvent.setup()
    show()
    expect(await screen.findByText(first.summary)).toBeVisible()
    expect(screen.getByText(detail.basis)).toBeVisible()
    expect(screen.getByText(detail.revisit)).toBeVisible()
    expect(screen.getByRole('table', { name: 'Saved results' })).toHaveTextContent(
      'Original27Later27'
    )
    const fileUrl = '/scanner-research/api/library/archive/local_first/files/doc'
    expect(screen.getByRole('link', { name: 'Preview report.html' })).toHaveAttribute(
      'href',
      `${fileUrl}?preview=1`
    )
    expect(screen.getByRole('link', { name: 'Download report.html' })).toHaveAttribute(
      'href',
      fileUrl
    )
    expect(screen.getByRole('link', { name: 'Download report.html' })).toHaveAttribute(
      'download',
      'report.html'
    )
    expect(screen.getByText('Changed since indexing')).toBeVisible()
    expect(screen.getByText('File missing')).toBeVisible()
    expect(screen.queryByRole('link', { name: /Download (settings|trades)/ })).toBeNull()
    await user.click(screen.getByRole('button', { name: /^Loss distribution Simulated/ }))
    expect(await screen.findByText(second.summary)).toBeVisible()
    expect(screen.getByTestId('query')).toHaveTextContent('id=local_second')
    expect(screen.getByRole('link', { name: 'Open saved run' })).toHaveAttribute(
      'href',
      '/scanner-research?job=example'
    )
    expect(screen.queryByText(first.summary)).toBeNull()
    await user.click(screen.getByRole('button', { name: 'Back to results' }))
    expect(await screen.findByText(first.summary)).toBeVisible()
  })

  it('restores a deep link, filters with a fresh offset, and handles an empty result', async () => {
    const user = userEvent.setup()
    show('&id=local_second&source=local&offset=30')
    expect(await screen.findByText(second.summary)).toBeVisible()
    vi.mocked(researchArchive.list).mockResolvedValue({ ...page, items: [], total: 0, counts: {} })
    await user.selectOptions(screen.getByLabelText('Record type'), 'monte_carlo')
    await user.type(screen.getByLabelText('Search archive'), 'Absent')
    await waitFor(() =>
      expect(researchArchive.list).toHaveBeenLastCalledWith(
        {
          kind: 'monte_carlo',
          source: 'local',
          offset: 0,
          limit: 30,
          q: 'Absent',
        },
        expect.any(AbortSignal)
      )
    )
    expect(screen.getByTestId('query')).not.toHaveTextContent(/id=|offset=/)
    expect(await screen.findByText(/No matching records/)).toBeVisible()
    vi.mocked(researchArchive.list).mockResolvedValue(page)
    await user.click(screen.getByRole('button', { name: 'Clear filters' }))
    expect(await screen.findByText(first.summary)).toBeVisible()
  })

  it('pages through saved studies, preserves warnings and refreshes the current selection', async () => {
    const user = userEvent.setup()
    vi.mocked(researchArchive.list).mockImplementation(async ({ offset }) => ({
      ...page,
      items: offset ? [second] : [first],
      offset: offset || 0,
      limit: 1,
      warnings: ['One source could not be opened.'],
    }))
    show()
    expect(await screen.findByText(first.summary)).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Next page' }))
    expect(await screen.findByText(second.summary)).toBeVisible()
    expect(screen.getByRole('alert')).toHaveTextContent('One source could not be opened.')
    expect(screen.getByRole('button', { name: 'Next page' })).toBeDisabled()
    vi.mocked(researchArchive.get).mockResolvedValue({ ...detail, ...second, summary: 'New note' })
    await user.click(screen.getByRole('button', { name: 'Refresh' }))
    expect(await screen.findByText('New note')).toBeVisible()
  })

  it('does not retain prior evidence across accounts or link to an external origin', async () => {
    vi.mocked(researchArchive.get).mockResolvedValue({
      ...detail,
      open_url: '//outside.invalid/test',
    })
    show()
    expect(await screen.findByText(first.summary)).toBeVisible()
    expect(screen.queryByRole('link', { name: 'Open saved run' })).toBeNull()
    vi.mocked(researchArchive.list).mockRejectedValue(new Error('Archive unavailable'))
    act(() => useAuthStore.getState().login('another-account', 'test'))
    expect(await screen.findByRole('alert')).toHaveTextContent('Archive unavailable')
    expect(screen.queryByText(first.summary)).toBeNull()
  })
})
