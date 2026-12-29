import { Database } from 'lucide-react'
import type { JourneyPlan } from '@/api/researchJourney'

const number = (value: number) => value.toLocaleString('en-IN')

export function ResearchPlanData({ data }: { data: JourneyPlan['data'] }) {
  const readiness = data.readiness
  const usable = readiness?.usable_signals
  const pending = readiness?.pending_signals ?? 0
  const excluded = data.excluded_count ?? data.excluded.length
  const affected = readiness?.stocks_with_excluded_signals
  const minimum = readiness?.minimum_sample

  return (
    <article className="space-y-3 rounded-lg border p-4">
      <h3 className="flex items-center gap-2 text-sm font-medium">
        <Database className="size-4" /> Available data
      </h3>
      <div className="flex gap-8">
        <div>
          <p className="text-2xl font-semibold tabular-nums">{number(data.stocks)}</p>
          <p className="text-xs text-muted-foreground">stocks supplied</p>
        </div>
        <div>
          <p className="text-2xl font-semibold tabular-nums">
            {usable != null ? `${number(usable)} of ${number(data.signals)}` : number(data.signals)}
          </p>
          <p className="text-xs text-muted-foreground">
            {usable != null ? 'signals with usable price history' : 'signals supplied'}
          </p>
        </div>
      </div>
      <p className="text-sm text-muted-foreground">
        {data.from ?? 'Start date unavailable'} – {data.to ?? 'End date unavailable'}
      </p>
      {pending > 0 && (
        <p className="text-xs text-muted-foreground">
          {number(pending)} {pending === 1 ? 'signal has' : 'signals have'} no entry yet in the available history.
        </p>
      )}
      {data.excluded.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer">
            {number(excluded)} signal {excluded === 1 ? 'exclusion' : 'exclusions'}
            {affected != null && ` across ${number(affected)} ${affected === 1 ? 'stock' : 'stocks'}`} — view reasons
          </summary>
          {excluded > data.excluded.length && (
            <p className="mt-2 text-xs text-muted-foreground">
              First {number(data.excluded.length)} shown. Complete reasons remain in the saved evidence.
            </p>
          )}
          <ul className="mt-2 max-h-44 space-y-2 overflow-auto text-xs text-muted-foreground">
            {data.excluded.map((row, index) => (
              <li key={`${row.symbol}-${index}`}>
                <strong className="text-foreground">{row.symbol}</strong> · {row.reason}
              </li>
            ))}
          </ul>
        </details>
      )}
      {minimum && (
        <p className="rounded-md border border-amber-500/40 bg-amber-500/10 p-2 text-xs">
          This data can support at most {number(minimum.max_closed_trades)} closed trades. Validation
          requires at least {number(minimum.required)}. Add more signal history to meet that minimum.
        </p>
      )}
      {readiness?.independent_later_period_unavailable && (
        <p className="text-xs text-muted-foreground">
          There is too little history for an independent later-period check. Any finding is limited
          to the available historical evidence.
        </p>
      )}
    </article>
  )
}
