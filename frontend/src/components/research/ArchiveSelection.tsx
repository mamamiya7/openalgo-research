import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Download } from 'lucide-react'
import { Link } from 'react-router'
import { type ArchiveRecord, researchArchive, validArchiveId } from '@/api/researchArchive'
import { cohortRows, loadGroups, loadLeaderboard } from '@/api/strategyLeaderboard'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { readWorkspace } from '@/lib/researchWorkspaces'
import { useAuthStore } from '@/stores/authStore'
import { readArchiveCsv } from './archiveCsv'

export const selectionParams = ['variant', 'line', 'file', 'group', 'back']

function returnUrl(params: URLSearchParams) {
  const path = '/scanner-research?'
  const workspace = readWorkspace(params)
  const back = params.get('back')
  if (back?.startsWith(path)) {
    const query = new URLSearchParams(back.slice(path.length))
    if (query.get('view') === 'leaderboard' && readWorkspace(query) === workspace)
      return path + query.toString()
  }
  const fallback = new URLSearchParams({ view: 'leaderboard' })
  if (workspace) fallback.set('workspace', workspace)
  const group = params.get('group')
  if (group) fallback.set('cohort', group)
  return path + fallback.toString()
}

export function ReturnToLeaderboard({ params }: { params: URLSearchParams }) {
  return (
    <Button variant="outline" size="sm" asChild>
      <Link to={returnUrl(params)}>
        <ArrowLeft aria-hidden="true" />
        Back to leaderboard
      </Link>
    </Button>
  )
}

const mismatch = 'This row no longer matches the selected result.'

// Non-grid IDs can be assigned during import, or several results can be derived
// from a single record. Validate the full selection against the current index.
async function indexedResult(record: ArchiveRecord, params: URLSearchParams, signal: AbortSignal) {
  const board = await loadLeaderboard(signal, readWorkspace(params))
  const group = board.cohorts.find((g) => g.id === params.get('group'))
  if (!group || !group.sources.includes(record.id)) throw new Error(mismatch)
  const groups = await loadGroups(group.file, group.generated ?? board.generated, signal)
  const result = cohortRows(groups, group).find(
    (row) =>
      row.source === record.id &&
      row.id === params.get('variant') &&
      row.file === params.get('file') &&
      row.line === Number(params.get('line'))
  )
  if (!result) throw new Error(mismatch)
  return result
}

async function loadSelection(record: ArchiveRecord, params: URLSearchParams, signal: AbortSignal) {
  const variant = params.get('variant')
  const file = params.get('file')
  const group = params.get('group')
  const line = Number(params.get('line'))
  if (
    !variant ||
    !file ||
    !group ||
    record.id !== params.get('id') ||
    !validArchiveId(record.id) ||
    !/^\d+$/.test(params.get('line') ?? '') ||
    !Number.isSafeInteger(line)
  )
    throw new Error(mismatch)

  const csv = record.source === 'local' && /\.csv(?:\.gz)?$/i.test(file)
  const name = file.split('/').at(-1)
  const matches = record.files.filter((f) => f.name === name)
  const source = matches[0]
  if (record.source === 'local' && (matches.length !== 1 || source.state !== 'available'))
    throw new Error(mismatch)

  const grid = group.startsWith('n1018-')
  if (grid && !csv) throw new Error(mismatch)
  if (!grid) {
    const result = await indexedResult(record, params, signal)
    if (!csv) {
      const fields = Object.entries(result)
        .filter(([name, value]) => name !== 'line' && typeof value === 'number')
        .map(([name, value]) => [name, String(value)] as const)
      return {
        fields,
        file: null,
        variant: /^[a-f0-9]{32,}$/i.test(variant) ? result.name : variant,
        line,
        label: file,
        period: '',
      }
    }
  }

  const { headers, data } = await readArchiveCsv(record.id, source, signal, line)
  if (new Set(headers).size !== headers.length) throw new Error(mismatch)
  const fields = headers.map((name, i) => [name, data[0][i]] as const)
  const row = Object.fromEntries(fields)
  if (grid) {
    // The same configuration occurs in five periods in the follow-up file.
    if (row.key !== variant || !row.period || group !== `n1018-${row.period}`)
      throw new Error(mismatch)
  } else {
    const key = row.variant_id || row.key
    if (key && key.trim().slice(0, 120) !== variant.replace(/ · #\d+$/, ''))
      throw new Error(mismatch)
  }
  return { fields, file: source, variant, line, label: source.name, period: row.period }
}

const featured = new Map([
  ['trades', 'Trades'],
  ['closed_trades', 'Trades'],
  ['win_pct', 'Win %'],
  ['win_rate_pct', 'Win %'],
  ['win', 'Win %'],
  ['net', 'Net ₹'],
  ['net_inr', 'Net ₹'],
  ['net_pnl', 'Net ₹'],
  ['dd_pct', 'Max DD %'],
  ['dd', 'Max DD %'],
  ['max_drawdown_pct', 'Max DD %'],
  ['sharpe', 'Sharpe'],
  ['score', 'MC score'],
  ['mc_score', 'MC score'],
  ['mc', 'MC score'],
])

export function ArchiveSelection({
  record,
  params,
}: {
  record: ArchiveRecord
  params: URLSearchParams
}) {
  const owner = useAuthStore((state) => state.user?.username ?? 'account')
  const query = useQuery({
    queryKey: [
      'research-archive',
      owner,
      'selected-row',
      record.id,
      record.updated_at,
      params.toString(),
    ],
    queryFn: ({ signal }) => loadSelection(record, params, signal),
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: false,
  })
  if (query.isPending) return <output className="text-sm">Checking the selected result…</output>
  if (query.isError)
    return (
      <Alert variant="warning">
        <AlertDescription>
          Could not verify the selected row. Return to the leaderboard to refresh the selection. The
          study below shows its original preview.
        </AlertDescription>
      </Alert>
    )
  const { file, fields, variant, line, label, period } = query.data
  const grid = params.get('group')?.startsWith('n1018-')
  const metrics = fields.filter(
    ([name]) =>
      featured.has(name) && (!file || grid || !['score', 'win', 'mc', 'dd'].includes(name))
  )
  return (
    <section
      aria-label="Selected evidence"
      className="min-w-0 space-y-3 rounded-lg border border-teal-600/40 bg-teal-500/5 p-4 text-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0 [overflow-wrap:anywhere]">
          <p className="text-xs font-medium text-teal-800 dark:text-teal-300">
            {file ? 'Selected source row' : 'Selected leaderboard result'}
          </p>
          <h2 className="text-lg font-semibold">{variant}</h2>
          <p className="text-xs text-muted-foreground">
            {label}
            {line > 0 && ` · Line ${line.toLocaleString('en-IN')}`}
            {period && ` · ${period}`}
          </p>
        </div>
        {file && (
          <Button variant="outline" size="sm" asChild>
            <a href={researchArchive.file(record.id, file.id)} download={file.name}>
              <Download aria-hidden="true" /> Original CSV
            </a>
          </Button>
        )}
      </div>
      {!file && (
        <p className="text-xs text-muted-foreground">
          These are the indexed values. Open the saved study below to review the original evidence.
        </p>
      )}
      {metrics.length > 0 && (
        <dl className="grid grid-cols-2 gap-3 tabular-nums sm:grid-cols-3">
          {metrics.map(([name, value]) => (
            <div key={name} className="min-w-0">
              <dt className="text-xs text-muted-foreground">{featured.get(name)}</dt>
              <dd className="overflow-auto font-medium whitespace-nowrap">
                {value && /^-?\d+(\.\d+)?$/.test(value)
                  ? Number(value).toLocaleString('en-IN', { maximumFractionDigits: 4 })
                  : value || '—'}
              </dd>
            </div>
          ))}
        </dl>
      )}
      <details key={params.toString()} open={!metrics.length}>
        <summary className="cursor-pointer text-xs font-medium">
          All {fields.length} {file ? 'source fields' : 'indexed metrics'} at saved precision
        </summary>
        <dl className="mt-2 max-h-80 divide-y overflow-auto rounded-md border bg-card text-xs tabular-nums">
          {fields.map(([name, value]) => (
            <div key={name} className="flex flex-wrap justify-between gap-x-3 gap-y-1 px-3 py-2">
              <dt className="text-muted-foreground [overflow-wrap:anywhere]">{name}</dt>
              <dd className="max-w-full overflow-auto whitespace-pre">{value}</dd>
            </div>
          ))}
        </dl>
      </details>
    </section>
  )
}
