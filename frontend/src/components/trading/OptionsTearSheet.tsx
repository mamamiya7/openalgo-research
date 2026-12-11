import { useQuery } from '@tanstack/react-query'
import { FileDown } from 'lucide-react'
import { type ReactNode, useMemo } from 'react'
import { webClient } from '@/api/client'
import { Button } from '@/components/ui/button'
import { BacktestChart } from './BacktestChart'

type Metric = [label: string, value: ReactNode]

interface TradeGroup {
  label: string
  trades: number
  wins: number
  net_pnl: number
}

interface TearSheet {
  quality: {
    price_basis?: string | null
    execution_basis?: string | null
    gap_count: number
    stale_at_end: boolean
    sessions: number
  }
  account: {
    funding_basis: string | null
    marked_equity: number | null
    marked_pnl: number | null
    marked_return_pct: number | null
    max_drawdown_pct: number | null
    ending_cash: number | null
  }
  trade_stats: {
    sample: number
    wins: number
    losses: number
    breakeven: number
    win_rate_pct: number | null
    profit_factor: number | null
    average_win: number | null
    average_loss: number | null
    average_trade: number | null
    best_trade: number | null
    worst_trade: number | null
    by_side: TradeGroup[]
    by_exit: TradeGroup[]
  }
  costs: {
    charges: number | null
    realized_charges: number | null
    open_position_charges: number | null
    slippage_cost: number | null
    tick_rounding_cost: number | null
    total_price_impact: number | null
    breakdown: Record<string, number | null>
  }
  curve: { time: number; equity: number; drawdown: number }[]
  weekly: {
    week_start: string
    sessions: number
    trades: number
    realized_pnl: number
    equity_change: number | null
  }[]
}

const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const number = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })
const date = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeZone: 'UTC' })

const chargeLabels: Record<string, string> = {
  brokerage: 'Brokerage',
  stt: 'STT',
  exchange_charges: 'Exchange charges',
  sebi_charges: 'SEBI charges',
  stamp_duty: 'Stamp duty',
  gst: 'GST',
}

function money(value: number | null) {
  return value === null ? '—' : currency.format(value)
}

function percent(value: number | null) {
  return value === null ? '—' : `${number.format(value)}%`
}

function label(value: string) {
  if (value === 'next_session_square_off') return 'Scheduled next-session exit'
  if (value === 'stop_loss') return 'Stop loss'
  return value.replaceAll('_', ' ')
}

function Metrics({ metrics }: { metrics: Metric[] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-5 gap-y-3 sm:grid-cols-3 xl:grid-cols-4">
      {metrics.map(([name, value]) => (
        <div key={name} className="min-w-0">
          <dt className="text-xs text-muted-foreground">{name}</dt>
          <dd className="break-words text-sm font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function ReportTable({
  title,
  columns,
  rows,
}: {
  title: string
  columns: string[]
  rows: { key: string; values: ReactNode[] }[]
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs tabular-nums">
        <caption className="pb-1 text-left text-sm font-semibold">{title}</caption>
        <thead>
          <tr className="text-muted-foreground">
            {columns.map((column) => (
              <th key={column} scope="col" className="p-1.5 font-medium">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ key, values }) => (
            <tr className="border-t" key={key}>
              <th scope="row" className="p-1.5 font-medium">
                {values[0]}
              </th>
              {columns.slice(1).map((column, index) => (
                <td key={column} className="whitespace-nowrap p-1.5">
                  {values[index + 1]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function GroupReport({ title, groups }: { title: string; groups: TradeGroup[] }) {
  if (!groups.length) return null
  return (
    <ReportTable
      title={title}
      columns={['Group', 'Closed trades', 'Wins', 'Net P&L']}
      rows={groups.map((row) => ({
        key: row.label,
        values: [label(row.label), row.trades, row.wins, money(row.net_pnl)],
      }))}
    />
  )
}

function ReportDetails({ report }: { report: TearSheet }) {
  const { trade_stats: trades, account, costs, quality, weekly, curve } = report
  const drawdown = useMemo(
    () => curve.map((point) => ({ ...point, time: point.time * 1000 })),
    [curve]
  )
  const estimatedFunding = account.funding_basis === 'automatic_cover_observed_cash_deficit'
  const fundingLabel = estimatedFunding
    ? 'Estimated from this run’s peak funding need'
    : account.funding_basis === 'fixed_starting_cash'
      ? 'Fixed starting cash'
      : 'Funding basis unavailable'
  return (
    <>
      <p className="text-xs text-muted-foreground">
        {quality.sessions} marked sessions · {quality.gap_count} recorded data gaps
        {quality.price_basis && ` · Data: ${label(quality.price_basis)}`}
        {quality.stale_at_end && ' · Ending equity includes a stale price'}
      </p>
      {quality.execution_basis && (
        <p className="text-xs text-muted-foreground">Fill basis · {label(quality.execution_basis)}</p>
      )}
      <Metrics
        metrics={[
          ['Funding basis', fundingLabel],
          ['Ending cash', money(account.ending_cash)],
          ['Marked equity', money(account.marked_equity)],
          ['Marked P&L', money(account.marked_pnl)],
          [
            estimatedFunding ? 'Return over estimated funding' : 'Return over starting cash',
            percent(account.marked_return_pct),
          ],
          ['Worst peak-to-trough decline', percent(account.max_drawdown_pct)],
        ]}
      />
      {curve.length >= 2 && account.max_drawdown_pct !== null && (
        <section className="space-y-2" aria-label="Drawdown from equity peak">
          <h4 className="text-sm font-semibold">Drawdown from equity peak</h4>
          <BacktestChart points={drawdown} show="drawdown" className="h-44" />
        </section>
      )}
      <section className="space-y-2" aria-label="Closed trade statistics">
        <h4 className="text-sm font-semibold">Closed trade statistics</h4>
        <Metrics
          metrics={[
            ['Win rate', percent(trades.win_rate_pct)],
            ['Wins / losses / break-even', `${trades.wins} / ${trades.losses} / ${trades.breakeven}`],
            ['Profit factor', trades.profit_factor === null ? '—' : number.format(trades.profit_factor)],
            ['Average trade', money(trades.average_trade)],
            ['Average win', money(trades.average_win)],
            ['Average loss', money(trades.average_loss)],
            ['Best trade', money(trades.best_trade)],
            ['Worst trade', money(trades.worst_trade)],
          ]}
        />
        <p className="text-xs text-muted-foreground">
          Based on {trades.sample} closed trades with recorded net P&L. Profit factor requires a
          losing trade. This report uses observed results without annualizing them.
        </p>
      </section>
      {weekly.length > 0 && (
        <>
          <ReportTable
            title="Weekly results"
            columns={['Week starting', 'Marked sessions', 'Closed trades', 'Realized P&L', 'Equity change']}
            rows={weekly.map((row) => ({
              key: row.week_start,
              values: [
                date.format(new Date(`${row.week_start}T00:00:00Z`)),
                row.sessions,
                row.trades,
                money(row.realized_pnl),
                money(row.equity_change),
              ],
            }))}
          />
          <p className="text-xs text-muted-foreground">
            Trades are counted by exit date. Equity change includes open positions when their last
            mark is current.
          </p>
        </>
      )}
      <div className="grid gap-3 lg:grid-cols-2">
        <GroupReport title="Calls and puts" groups={trades.by_side} />
        <GroupReport title="Exit reasons" groups={trades.by_exit} />
      </div>
      <section className="space-y-2" aria-label="Execution costs">
        <h4 className="text-sm font-semibold">Execution costs</h4>
        <Metrics
          metrics={[
            ['Charges on all fills', money(costs.charges)],
            ['Charges on closed trades', money(costs.realized_charges)],
            ['Charges paid on open positions', money(costs.open_position_charges)],
            ['Slippage', money(costs.slippage_cost)],
            ['Tick rounding', money(costs.tick_rounding_cost)],
            ['Total price impact', money(costs.total_price_impact)],
            ...Object.entries(chargeLabels).map(
              ([key, name]): Metric => [name, money(costs.breakdown[key] ?? null)]
            ),
          ]}
        />
        <p className="text-xs text-muted-foreground">
          Price impact is included in fill prices. Charges are deducted separately. Blank values are
          unavailable in this run.
        </p>
      </section>
    </>
  )
}

export function OptionsTearSheet({ runId }: { runId: string }) {
  const path = `/options-backtest/runs/${encodeURIComponent(runId)}`
  const report = useQuery({
    queryKey: ['options-backtest', 'tear-sheet', runId],
    queryFn: async ({ signal }) =>
      (await webClient.get<TearSheet>(`${path}/tear-sheet`, { signal })).data,
    staleTime: Number.POSITIVE_INFINITY,
    retry: false,
  })
  return (
    <section className="space-y-4 rounded-lg border p-3 sm:p-4" aria-label="Options tear sheet">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">Options tear sheet</h3>
        {report.data && (
          <div className="flex flex-wrap gap-2">
            <Button asChild size="sm" variant="outline">
              <a href={webClient.getUri({ url: `${path}/export/html` })} download>
                <FileDown className="size-3.5" /> Report HTML
              </a>
            </Button>
            <Button asChild size="sm" variant="outline">
              <a href={webClient.getUri({ url: `${path}/export/csv` })} download>
                <FileDown className="size-3.5" /> Trades CSV
              </a>
            </Button>
          </div>
        )}
      </div>
      {report.data && <ReportDetails report={report.data} />}
      {report.isPending && <p className="text-xs text-muted-foreground">Loading saved analysis…</p>}
      {report.isError && (
        <p className="text-xs text-destructive" role="alert">The tear sheet could not be loaded.</p>
      )}
    </section>
  )
}
