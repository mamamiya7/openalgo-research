import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, Download } from 'lucide-react'
import { useState } from 'react'
import {
  type ArchiveFile,
  type ArchiveRecord,
  researchArchive,
  validArchiveId,
} from '@/api/researchArchive'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { keyedRows } from '@/lib/rowKeys'
import { useAuthStore } from '@/stores/authStore'
import { canPreviewCsv, readArchiveCsv } from './archiveCsv'

type PreviewProps = { record: ArchiveRecord; file: ArchiveFile }
const preferred = [
  'shortlist.csv',
  'comparison.csv',
  'exit_effects.csv',
  'results.csv',
  'summary.csv',
  'monte-carlo.csv',
  'trades.csv',
]
const pageSize = 25
const keyMetrics = new Set([
  'variant',
  'view',
  'period',
  'key',
  'name',
  'plan',
  'label',
  'symbol',
  'book',
  'rule',
  'trades',
  'closed_trades',
  'win_pct',
  'return_pct',
  'net_pnl',
  'net',
  'day_dd_pct',
  'dd_pct',
  'max_drawdown_pct',
  'score',
  'rescore',
  'mc_loss_pct',
  'mc_dd_p95',
  'loss_pct',
  'dd_pct95',
])

function CsvPreview({ record, file }: PreviewProps) {
  const owner = useAuthStore((state) => state.user?.username ?? 'account')
  const [filter, setFilter] = useState('')
  const [offset, setOffset] = useState(0)
  const [all, setAll] = useState(false)
  const csv = useQuery({
    queryKey: ['research-archive', owner, 'csv', record.id, file.id],
    queryFn: ({ signal }) => readArchiveCsv(record.id, file, signal),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: false,
  })
  if (csv.isPending) return <output>Loading saved rows…</output>
  if (csv.isError)
    return (
      <p role="alert">
        This table could not be previewed. Check the saved file or download the original.
      </p>
    )
  const { data, headers, truncated } = csv.data
  const columns = keyedRows(headers, (value) => JSON.stringify(value)).map((column, index) => ({
    ...column,
    index,
  }))
  const metrics = columns.filter(({ row }) => keyMetrics.has(row.toLowerCase()))
  const compact = columns.length > 16 && metrics.length >= 5 && metrics.length < columns.length
  const shown = compact && !all ? metrics : columns
  const words = filter.toLowerCase().split(/\s+/).filter(Boolean)
  const matches = words.length
    ? data.filter((row) => {
        const line = row.join(' ').toLowerCase()
        return words.every((word) => line.includes(word))
      })
    : data
  const visible = matches.slice(offset, offset + pageSize)
  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <Input
          type="search"
          maxLength={120}
          aria-label="Filter preview rows"
          placeholder="Filter rows by variant, period or value"
          className="w-full sm:max-w-xs"
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value)
            setOffset(0)
          }}
        />
        <output className="flex-1 whitespace-nowrap text-xs text-muted-foreground">
          {matches.length
            ? `${offset + 1}–${offset + visible.length} of ${matches.length}`
            : 'No matching rows'}
          {truncated && ` · First ${data.length} rows only`}
        </output>
        {compact && (
          <Button size="sm" variant="outline" onClick={() => setAll(!all)}>
            {all ? 'Key metrics' : `All ${columns.length} columns`}
          </Button>
        )}
        <Button
          size="sm"
          variant="outline"
          disabled={!offset}
          onClick={() => setOffset(offset - pageSize)}
        >
          Previous
        </Button>
        <Button
          size="sm"
          variant="outline"
          disabled={offset + pageSize >= matches.length}
          onClick={() => setOffset(offset + pageSize)}
        >
          Next
        </Button>
      </div>
      <div className="min-h-0 overflow-auto rounded-md border">
        <table
          aria-label={file.name}
          className="w-full border-separate border-spacing-0 text-left text-xs tabular-nums"
        >
          <thead className="sticky top-0 z-10 bg-muted">
            <tr>
              {shown.map(({ key, row }) => (
                <th
                  key={key}
                  scope="col"
                  className="border-b bg-muted px-3 py-2 whitespace-nowrap first:sticky first:left-0"
                >
                  {row}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {keyedRows(visible, (row) => JSON.stringify(row)).map(({ key, row }) => (
              <tr key={key} className="group">
                {shown.map(({ key: column, index }) => (
                  <td
                    key={column}
                    className="min-w-24 max-w-80 border-b bg-background px-3 py-2 whitespace-pre-wrap [overflow-wrap:anywhere] first:sticky first:left-0 first:font-medium group-hover:bg-muted"
                  >
                    {row[index]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function PreviewBody({ record, file }: PreviewProps) {
  const [activeId, setActiveId] = useState(file.id)
  const report = /\.html$/i.test(file.name)
    ? file
    : record.files.find(
        (f) => f.state === 'available' && validArchiveId(f.id) && /\.html$/i.test(f.name)
      )
  const csv = record.files.filter(canPreviewCsv)
  const quick = preferred
    .flatMap((name) => csv.filter((f) => f.name.toLowerCase() === name))
    .slice(0, 3)
  const active = csv.find((f) => f.id === activeId) ?? quick[0] ?? csv[0]
  if (!active) return null
  const src = researchArchive.file(record.id, active.id)
  return (
    <>
      <div className="space-y-1 pr-8">
        <DialogTitle className="truncate leading-snug">{record.title}</DialogTitle>
        <DialogDescription>
          Saved values in source order. Preview shows up to 2,000 rows or 4 MB. Download the
          original for the full file.
        </DialogDescription>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <select
          aria-label="Select saved evidence"
          className="h-8 min-w-0 max-w-full flex-1 rounded-md border border-input bg-background px-2 text-sm sm:max-w-xs"
          value={active.id}
          onChange={(e) => setActiveId(e.target.value)}
        >
          {csv.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <Button size="sm" variant="outline" asChild>
          <a href={src} download={active.name}>
            <Download aria-hidden="true" /> Download original
          </a>
        </Button>
        {report && <ReportLink record={record} file={report} />}
        {quick.map((item) => (
          <Button
            key={item.id}
            size="sm"
            variant={active.id === item.id ? 'secondary' : 'ghost'}
            aria-pressed={active.id === item.id}
            onClick={() => setActiveId(item.id)}
          >
            {item.name}
          </Button>
        ))}
      </div>
      <CsvPreview key={active.id} file={active} record={record} />
    </>
  )
}

// OpenAlgo prevents framing its reports. Keep the script-disabled top-level preview.
function ReportLink({ record, file }: PreviewProps) {
  return (
    <Button variant="ghost" size="sm" asChild>
      <a
        href={`${researchArchive.file(record.id, file.id)}?preview=1`}
        target="_blank"
        rel="noopener noreferrer"
        aria-label={`Preview ${file.name}`}
        title="Open static report in a new tab"
      >
        Report <ArrowUpRight aria-hidden="true" />
      </a>
    </Button>
  )
}

export function ArchivePreview({ record, file }: PreviewProps) {
  const html = /\.html$/i.test(file.name)
  if (!html && !canPreviewCsv(file)) return null
  if (html && !record.files.some(canPreviewCsv)) return <ReportLink record={record} file={file} />
  return (
    <Dialog>
      {html && <ReportLink record={record} file={file} />}
      <DialogTrigger asChild>
        <Button
          size="sm"
          variant="ghost"
          aria-label={html ? `View data for ${file.name}` : `Preview ${file.name}`}
        >
          {html ? 'View data' : 'Preview'}
        </Button>
      </DialogTrigger>
      <DialogContent className="flex h-[94dvh] w-[96vw] max-w-[96vw] flex-col gap-3 overflow-hidden p-3 sm:max-w-[96vw] sm:p-5">
        <PreviewBody record={record} file={file} />
      </DialogContent>
    </Dialog>
  )
}
