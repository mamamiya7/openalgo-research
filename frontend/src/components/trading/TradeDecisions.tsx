import { useMemo, useState } from 'react'
import type { Evidence, Outcome } from './tradeEvidence'

const groups: Record<string, Outcome[]> = {
  All: [],
  Entries: ['BUY', 'PARTIAL'],
  'Skipped / blocked': ['SKIP', 'BLOCKED'],
  'Plans / waiting': ['PLAN', 'WAIT', 'SUBMITTED'],
  Exits: ['EXIT'],
}
const labels: Record<Outcome, string> = {
  BUY: 'Bought', PARTIAL: 'Partial buy', EXIT: 'Sold', PLAN: 'Plan',
  SKIP: 'Skipped', WAIT: 'Waiting', SUBMITTED: 'Submitted', BLOCKED: 'Blocked',
}
const money = (s: string) => '₹' + Number(s).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 5 })

function Decision({ row }: { row: Evidence }) {
  const { outcome, lots, units } = row
  const filled = outcome === 'BUY' || outcome === 'PARTIAL' || outcome === 'EXIT'
  const color = filled ? 'text-emerald-700 dark:text-emerald-400 bg-emerald-500/10'
    : outcome === 'BLOCKED' || outcome === 'SKIP' ? 'text-amber-800 dark:text-amber-300 bg-amber-500/10'
    : 'text-blue-700 dark:text-blue-300 bg-blue-500/10'
  const count = [lots && (lots + (lots === 1 ? ' lot' : ' lots')), units && units + ' units'].filter(Boolean).join(' · ')
  return (
    <article className="space-y-1.5 px-4 py-3 text-sm [overflow-wrap:anywhere]">
      <div className="flex flex-wrap items-center gap-2">
        <span className={'rounded px-2 py-0.5 text-xs font-semibold ' + color}>{labels[outcome]}</span>
        <strong className="font-semibold">{row.rule}</strong>
        {row.symbol || row.side ? <span className="font-mono text-xs">{row.symbol || row.side}</span> : null}
        <span className="ml-auto text-xs tabular-nums text-muted-foreground">
          {row.when}
          {row.checks ? ' – ' + row.logged + ' · ' + row.checks + ' checks, latest shown' :
            row.logged && !row.when.endsWith(row.logged.slice(0, 5)) && row.logged !== row.when && ' · logged ' + row.logged}
        </span>
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs font-medium tabular-nums">
        {count && <span>{filled ? 'Filled ' : 'Planned '}{count}</span>}
        {row.price && <span>{filled ? 'Fill ' : 'Order / model '}{money(row.price)}</span>}
        {row.reference && <span>Reference {money(row.reference)}</span>}
        {row.trigger && <span>Trigger {money(row.trigger)}</span>}
      </div>
      <p><span className="mr-2 font-medium text-muted-foreground">Why</span>{row.reason}</p>
      <p><span className="mr-2 font-medium text-muted-foreground">Size</span>{row.sizing}</p>
    </article>
  )
}

export function TradeDecisions({ rows, mode, legacy }: {
  rows: Evidence[]
  mode: 'Live' | 'Paper' | 'Backtest'
  legacy?: boolean
}) {
  const [filter, setFilter] = useState('All')
  const [side, setSide] = useState('')
  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(20)
  const selected = useMemo(() => {
    const search = query.trim().toLowerCase()
    return rows.filter(r => (!side || r.side === side) &&
      (filter === 'All' || groups[filter].includes(r.outcome)) &&
      (!search || [r.symbol, r.rule, r.reason, r.sizing, r.when].join(' ').toLowerCase().includes(search)))
  }, [rows, filter, side, query])
  const control = 'h-8 rounded-md border bg-background px-2 text-xs text-foreground'
  return (
    <section aria-label="Trade intelligence" className="mb-3 min-w-0 rounded-lg border bg-card text-card-foreground">
      <div className="space-y-2 border-b p-3">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-sm font-semibold">Trade intelligence</h3>
          <span className="rounded bg-muted px-2 py-0.5 text-xs font-medium">{mode === 'Live' ? 'Live' : mode + ' · simulated'}</span>
          <span className="ml-auto text-xs text-muted-foreground">{selected.length} of {rows.length} events · IST</span>
        </div>
        {legacy && rows.length > 0 && <p className="text-xs text-muted-foreground">Earlier log · Only recorded details are available.</p>}
        {rows.length > 0 && <div className="flex flex-wrap gap-2">
          <select aria-label="Decision outcome" className={control} value={filter} onChange={e => { setFilter(e.target.value); setLimit(20) }}>
            {Object.keys(groups).map(key => <option key={key}>{key}</option>)}
          </select>
          <select aria-label="Option side" className={control} value={side} onChange={e => { setSide(e.target.value); setLimit(20) }}>
            <option value="">Both sides</option><option>CE</option><option>PE</option>
          </select>
          <input type="search" aria-label="Find decisions" placeholder="Search rule, symbol, reason or time" value={query}
            className={control + ' min-w-0 flex-1 basis-48'} onChange={e => { setQuery(e.target.value); setLimit(20) }} />
        </div>}
      </div>
      <div className="max-h-96 divide-y overflow-y-auto">
        {!selected.length && <p className="p-4 text-sm text-muted-foreground">{rows.length ? 'No matching decisions.' : 'No decision recorded in this log yet. Check the activity below for startup progress.'}</p>}
        {selected.slice(0, limit).map((r, i) => <Decision key={rows.length - i} row={r} />)}
        {selected.length > limit && <button type="button" className="w-full p-2 text-sm hover:bg-muted"
          onClick={() => setLimit(n => n + 20)}>Show more decisions ({selected.length - limit} remaining)</button>}
      </div>
    </section>
  )
}
