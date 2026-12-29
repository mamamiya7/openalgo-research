import { gzipSync } from 'node:zlib'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import type { ArchiveFile, ArchiveRecord } from '@/api/researchArchive'
import { ArchiveRecordDetail } from './ArchiveRecordDetail'
import { canPreviewCsv, parseArchiveCsv, readArchiveCsv } from './archiveCsv'

const file = (id: string, name: string, size = 256): ArchiveFile => ({
  id,
  name,
  label: name,
  size,
  state: 'available',
})
const csv = file('rows', 'shortlist.csv')
const record: ArchiveRecord = {
  id: 'saved_1',
  title: 'Exit study',
  source: 'local',
  family: 'Options',
  status: 'Saved',
  summary: '',
  basis: '',
  revisit: '',
  table: [],
  related: [],
  open_url: null,
  updated_at: 0,
  scope: '',
  kind: 'comparison',
  files: [
    file('report', 'index.html'),
    csv,
    file('scores', 'comparison.csv'),
    file('effects', 'exit_effects.csv'),
    file('large', 'full.csv', 4400000),
  ],
}
const headers = { 'Content-Type': 'application/octet-stream' }
const url = '/scanner-research/api/library/archive/saved_1/files/'
function show() {
  const client = new QueryClient()
  render(
    <QueryClientProvider client={client}>
      <ArchiveRecordDetail record={record} open={vi.fn()} />
    </QueryClientProvider>
  )
  return userEvent.setup()
}
afterEach(() => vi.unstubAllGlobals())

it('selects the correct metric values in wide tables and lets readers see other columns', async () => {
  const fields = [
    'variant',
    'view',
    ...Array.from({ length: 12 }, (_, i) => `other_${i}`),
    'trades',
    'period',
    'score',
  ]
  const values = ['A', 'Base', ...Array(12).fill('10'), '75', 'later', '1.093']
  const raw = [fields.join(','), values.join(',')].join('\n')
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(raw, { headers })))
  const user = show()
  await user.click(screen.getByRole('button', { name: 'Preview shortlist.csv' }))
  const dialog = within(screen.getByRole('dialog'))
  expect(await dialog.findByText('1.093')).toBeVisible()
  expect(dialog.queryByText('other_1')).toBeNull()
  await user.click(dialog.getByRole('button', { name: 'All 17 columns' }))
  expect(dialog.getByText('other_1')).toBeVisible()
  expect(dialog.getByText('1.093')).toBeVisible()
})

it('keeps original links, opens only sandboxed HTML and previews verified CSV evidence', async () => {
  const mock = vi
    .fn()
    .mockResolvedValue(
      new Response('case,period\r\n"=1+1",Later\r\n"<img src=x>",Earlier', { headers })
    )
  vi.stubGlobal('fetch', mock)
  const user = show()
  const trigger = screen.getByRole('link', { name: 'Preview index.html' })
  expect(trigger).toHaveAttribute('href', `${url}report?preview=1`)
  expect(trigger).toHaveAttribute('target', '_blank')
  expect(screen.getByText(/scripts disabled/i)).toBeVisible()
  expect(mock).not.toHaveBeenCalled()
  await user.click(screen.getByRole('button', { name: 'View data for index.html' }))
  const dialog = within(screen.getByRole('dialog', { name: record.title }))
  expect(dialog.getByRole('link', { name: 'Preview index.html' })).toHaveAttribute(
    'target',
    '_blank'
  )
  expect(document.querySelector('iframe')).toBeNull()
  expect(dialog.getByRole('button', { name: 'exit_effects.csv' })).toBeVisible()
  expect(dialog.queryByRole('option', { name: 'full.csv' })).toBeNull()
  expect(await dialog.findByText('=1+1')).toBeVisible()
  expect(dialog.getByText('<img src=x>')).toBeVisible()
  expect(dialog.queryByRole('img')).toBeNull()
  expect(mock).toHaveBeenCalledWith(
    `${url}rows`,
    expect.objectContaining({
      credentials: 'same-origin',
      redirect: 'error',
      signal: expect.anything(),
    })
  )
  await user.type(dialog.getByLabelText('Filter preview rows'), 'later')
  expect(dialog.queryByText('Earlier')).toBeNull()
  expect(dialog.getByRole('link', { name: 'Download original' })).toHaveAttribute(
    'download',
    csv.name
  )
  await user.click(dialog.getByRole('button', { name: 'Close' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
})

it('aborts the download when another file is chosen and never renders a failed reply', async () => {
  const mock = vi
    .fn()
    .mockImplementationOnce(() => new Promise(() => {}))
    .mockResolvedValueOnce(
      new Response('private HTML sign-in page', {
        status: 200,
        headers: { 'content-type': 'text/html' },
      })
    )
  vi.stubGlobal('fetch', mock)
  const user = show()
  await user.click(screen.getByRole('button', { name: 'Preview shortlist.csv' }))
  const dialog = within(screen.getByRole('dialog'))
  expect(mock.mock.calls[0][1].signal.aborted).toBe(false)
  await user.click(dialog.getByRole('button', { name: 'comparison.csv' }))
  expect(await dialog.findByRole('alert')).toHaveTextContent('could not be previewed')
  expect(mock.mock.calls[0][1].signal.aborted).toBe(true)
  expect(dialog.queryByText('private HTML sign-in page')).toBeNull()
})

it('handles quoted columns and multiline text, with a strict preview bound', () => {
  expect(parseArchiveCsv('a,"b,c"\n002,"line\n""quoted"""').data).toEqual([
    ['002', 'line\n"quoted"'],
  ])
  const limited = parseArchiveCsv(`n\n${'13\n'.repeat(2010)}`)
  expect(limited.truncated).toBe(true)
  expect(limited.data).toHaveLength(2000)
  expect(parseArchiveCsv('n\n10\n"20', true).data).toEqual([['10']])
  expect(() => parseArchiveCsv('a,b\n1')).toThrow()
  expect(() => parseArchiveCsv('a\n"unclosed')).toThrow()
  expect(canPreviewCsv(file('a', 'data.csv.gz', 4194305))).toBe(false)
  expect(canPreviewCsv({ ...csv, state: 'changed' })).toBe(false)
})

it('handles compressed CSV, rejects unsafe IDs before fetching', async () => {
  const mock = vi
    .fn()
    .mockResolvedValue(new Response(gzipSync('case,number\nA,02.00'), { headers }))
  vi.stubGlobal('fetch', mock)
  const signal = new AbortController().signal
  await expect(readArchiveCsv('../other', csv, signal)).rejects.toThrow()
  expect(mock).not.toHaveBeenCalled()
  const result = await readArchiveCsv(record.id, file('source', 'results.csv.gz'), signal)
  expect(result.data).toEqual([['A', '02.00']])
})
