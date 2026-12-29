import { ArrowRight, ArrowUpRight, Download, FileText } from 'lucide-react'
import {
  type ArchiveFile,
  type ArchiveRecord,
  researchArchive,
  validArchiveId,
} from '@/api/researchArchive'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { formatBytes } from '@/lib/agent/attachments'
import { archiveDate, archiveKinds, archiveSources, labelFor } from '@/lib/researchArchive'
import { archiveStage } from '@/lib/researchReview'
import { keyedRows } from '@/lib/rowKeys'
import { ArchivePreview } from './ArchivePreview'

const tone: Record<string, string> = {
  monte_carlo: 'bg-violet-100 text-violet-900 dark:bg-violet-950 dark:text-violet-200',
  what_if: 'bg-sky-100 text-sky-900 dark:bg-sky-950 dark:text-sky-200',
  finding: 'bg-teal-100 text-teal-900 dark:bg-teal-950 dark:text-teal-200',
}
export function RecordType({ kind }: { kind: string }) {
  return (
    <Badge variant="secondary" className={Object.hasOwn(tone, kind) ? tone[kind] : undefined}>
      {labelFor(archiveKinds, kind)}
    </Badge>
  )
}
function ResultsTable({ table }: { table: string[][] }) {
  const [titles, ...data] = table
  if (!titles?.length) return null
  const columns = keyedRows(titles, (title) => title)
  return (
    <div className="max-h-96 overflow-auto rounded-lg border">
      <Table aria-label="Saved results" className="tabular-nums">
        <TableHeader className="bg-muted/60">
          <TableRow>
            {columns.map(({ key, row }) => (
              <TableHead key={key} scope="col" className="px-3 text-right text-xs first:text-left">
                {row}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {keyedRows(data, (row) => JSON.stringify(row)).map(({ key, row }) => (
            <TableRow key={key}>
              {columns.map(({ key: column }, index) => (
                <TableCell
                  key={column}
                  className="min-w-20 max-w-xs overflow-auto px-3 py-2.5 text-right whitespace-pre first:text-left first:font-medium"
                >
                  {row[index] ?? '—'}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

function Evidence({ record, file }: { record: ArchiveRecord; file: ArchiveFile }) {
  const recordId = record.id
  const available =
    file.state === 'available' && validArchiveId(recordId) && validArchiveId(file.id)
  const src = researchArchive.file(recordId, file.id)
  const status =
    file.state === 'changed'
      ? 'Changed since indexing'
      : file.state === 'missing'
        ? 'File missing'
        : 'Unavailable'
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2">
      <div className="flex min-w-0 flex-1 items-center gap-2 text-sm">
        <FileText aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
        <div className="min-w-0 [overflow-wrap:anywhere]">
          <p className="font-medium">{file.label || file.name}</p>
          <p className="text-xs text-muted-foreground">
            {file.label && file.label !== file.name && file.name}
            {available && <span className="ml-1 tabular-nums">{formatBytes(file.size)}</span>}
          </p>
        </div>
      </div>
      {available ? (
        <div className="flex items-center">
          <ArchivePreview record={record} file={file} />
          <Button variant="outline" size="icon-sm" asChild>
            <a
              href={src}
              download={file.name}
              aria-label={`Download ${file.name}`}
              title="Download"
            >
              <Download aria-hidden="true" />
            </a>
          </Button>
        </div>
      ) : (
        <span className="text-xs text-amber-700 dark:text-amber-400">{status}</span>
      )}
    </li>
  )
}

export function ArchiveRecordDetail({
  record,
  open,
  focused = false,
}: {
  record: ArchiveRecord
  open: (id: string) => void
  focused?: boolean
}) {
  const href = record.open_url
  return (
    <article className="space-y-5 text-sm [overflow-wrap:anywhere]">
      <header className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <RecordType kind={record.kind} />
          <Badge variant="outline">{archiveStage(record.status)}</Badge>
          {record.status && (
            <span className="font-medium text-muted-foreground">{record.status}</span>
          )}
        </div>
        <div>
          {record.family && (
            <p className="mb-1 text-xs font-medium text-muted-foreground">{record.family}</p>
          )}
          <h2 className="text-xl font-semibold leading-snug tracking-tight sm:text-2xl">
            {record.title}
          </h2>
        </div>
        {record.summary && (
          <p className="whitespace-pre-line text-base leading-relaxed">{record.summary}</p>
        )}
        {record.scope && <p className="text-muted-foreground">{record.scope}</p>}
        {href && /^\/[a-zA-Z0-9_-]/.test(href) && (
          <Button size="sm" asChild>
            <a href={href} target="_blank" rel="noopener noreferrer">
              Open saved run <ArrowUpRight aria-hidden="true" />
            </a>
          </Button>
        )}
      </header>
      {focused && record.table.length > 0 ? (
        <details>
          <summary className="cursor-pointer font-medium">Study preview in original order</summary>
          <ResultsTable table={record.table} />
        </details>
      ) : (
        <ResultsTable table={record.table} />
      )}
      {record.basis && (
        <div>
          <h3 className="mb-1 font-semibold">Evidence and assumptions</h3>
          <p className="whitespace-pre-line leading-relaxed">{record.basis}</p>
        </div>
      )}
      {record.revisit && (
        <div className="rounded-lg bg-muted/60 p-4">
          <h3 className="mb-1 font-semibold">When to revisit</h3>
          <p className="whitespace-pre-line leading-relaxed">{record.revisit}</p>
        </div>
      )}
      {record.files.length > 0 && (
        <div>
          <h3 className="mb-1 font-semibold">Saved files</h3>
          {record.files.some((file) => /\.html$/i.test(file.name)) && (
            <p className="mb-2 text-xs text-muted-foreground">
              Reports open in a new tab with scripts disabled. If a chart or table is blank, use the
              saved data files below.
            </p>
          )}
          <ul className="divide-y">
            {record.files.map((file) => (
              <Evidence key={`${record.id}:${file.id}`} record={record} file={file} />
            ))}
          </ul>
        </div>
      )}
      {record.related.length > 0 && (
        <div className="space-y-1">
          <h3 className="font-semibold">Related research</h3>
          {record.related.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => open(item.id)}
              className="flex w-full items-center justify-between gap-2 rounded-md py-1.5 text-left text-primary hover:underline focus-visible:outline-2 focus-visible:outline-ring"
            >
              <span>
                {item.title}{' '}
                <span className="block text-xs text-muted-foreground">
                  {[item.status, archiveDate(item.updated_at)].filter(Boolean).join(' · ')}
                </span>
              </span>
              <ArrowRight className="size-4 shrink-0" aria-hidden="true" />
            </button>
          ))}
        </div>
      )}
      <footer className="flex flex-wrap justify-between gap-2 border-t pt-3 text-xs text-muted-foreground">
        <span>{labelFor(archiveSources, record.source)}</span>
        {record.updated_at > 0 && <span>Updated {archiveDate(record.updated_at)}</span>}
      </footer>
    </article>
  )
}
