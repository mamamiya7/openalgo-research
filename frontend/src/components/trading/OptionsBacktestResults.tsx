import { TradeDecisions } from './TradeDecisions'
import { replayEvidence } from './tradeEvidence'
import { useQuery } from '@tanstack/react-query'
import { CandlestickChart } from 'lucide-react'
import { type MouseEvent, useMemo, useState } from 'react'
import { Link } from 'react-router'
import { agentQueryKeys, getStatus } from '@/api/agent'
import type {
  OptionsFillReceipt,
  OptionsPlan,
  OptionsResult,
  OptionsRun,
  OptionsSummary,
} from '@/api/optionsBacktest'
import { Button } from '@/components/ui/button'
import { keyedRows } from '@/lib/rowKeys'
import { momentText } from '@/lib/trading/backtestFormat'
import { cn } from '@/lib/utils'
import { BacktestChart } from './BacktestChart'
import {
  type ContractChartSelection,
  OptionsContractChartDialog,
} from './OptionsContractChartDialog'
import { OptionsTearSheet } from './OptionsTearSheet'

const currency = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 2,
})

function money(value: number | null | undefined) {
  return typeof value === 'number' && Number.isFinite(value) ? currency.format(value) : '—'
}

function readable(value: string) {
  return value.replaceAll('_', ' ').replaceAll('-', ' ')
}

function netColor(value: number) {
  return value > 0 ? 'text-emerald-700 dark:text-emerald-400' : value < 0 ? 'text-destructive' : ''
}

function dateText(date: string) {
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeZone: 'UTC' }).format(
    new Date(`${date}T00:00:00Z`)
  )
}

const mainMetrics: {
  key: keyof OptionsSummary
  label: string
  format(value: number | null | undefined): string
}[] = [
  { key: 'net_pnl', label: 'Net P&L after costs', format: money },
  { key: 'max_drawdown', label: 'Max drawdown', format: money },
  { key: 'peak_cash_required', label: 'Peak cash required', format: money },
  { key: 'closed_trades', label: 'Closed trades', format: (value) => String(value ?? '—') },
]

export function OptionsRunComparison({
  current,
  previous,
}: {
  current: OptionsRun
  previous: OptionsRun
}) {
  const first = current.result?.summary ?? current.summary
  const second = previous.result?.summary ?? previous.summary
  if (!first || !second) return null
  return (
    <section className="space-y-3 rounded-xl border bg-card p-4" aria-label="Saved run comparison">
      <h3 className="text-sm font-semibold">Saved run comparison</h3>
      <table className="w-full table-fixed text-sm">
        <thead>
          <tr className="text-left align-top">
            <th scope="col" className="p-1 font-medium text-muted-foreground">
              Metric
            </th>
            <th scope="col" className="break-words p-1 font-medium">
              {current.name}
            </th>
            <th scope="col" className="break-words p-1 font-medium">
              {previous.name}
            </th>
          </tr>
        </thead>
        <tbody>
          {mainMetrics.map(({ key, label, format }) => (
            <tr key={key} className="border-t align-top">
              <th scope="row" className="p-1 text-left font-normal text-muted-foreground">
                {label}
              </th>
              <td className="break-words p-1 tabular-nums">{format(first[key])}</td>
              <td className="break-words p-1 tabular-nums">{format(second[key])}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-[11px] text-muted-foreground">
        {current.data_digest && current.data_digest === previous.data_digest
          ? 'Both runs used the same saved market data.'
          : 'The runs may cover different dates or contracts. Check their data coverage before comparing P&L.'}
      </p>
    </section>
  )
}

function describe(value: unknown): string {
  if (typeof value === 'string') return readable(value)
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return value.map(describe).join(', ')
  if (value && typeof value === 'object') {
    return Object.entries(value)
      .map(([key, item]) => `${readable(key)} ${describe(item)}`)
      .join(' · ')
  }
  return '—'
}

function AgentHandoff({ runId }: { runId: string }) {
  const { data: status } = useQuery({
    queryKey: agentQueryKeys.status(),
    queryFn: getStatus,
    staleTime: 30_000,
    retry: false,
  })
  if (!status?.agent_available || !status.configured || !status.has_openalgo_api_key) return null

  const prompt = `Review my saved NIFTY options backtest ${runId} using read_options_backtest. Explain the contract selections, fills, costs, and data limits. Suggest one useful settings comparison on the same saved data and explain why. Ask before starting the comparison.`
  return (
    <Button size="sm" variant="outline" asChild>
      <Link to="/agent" state={{ optionsBacktestDraft: prompt }}>
        Ask Agent about this run
      </Link>
    </Button>
  )
}

function FillReceipt({ label, fill }: { label: string; fill: OptionsFillReceipt }) {
  return (
    <div className="space-y-1 rounded border p-2">
      <p className="font-medium">{label} · {readable(fill.basis)}</p>
      <p>
        Reference {money(fill.reference_price)} → With slippage {money(fill.slipped_price)} → Fill{' '}
        {money(fill.price)}
      </p>
      <p>
        Slippage {money(fill.slippage_cost)} · Tick rounding {money(fill.tick_rounding_cost)} · Charges{' '}
        {money(fill.charges.total)}
      </p>
    </div>
  )
}

export function OptionsBacktestResults({
  run,
  result,
  plan,
}: {
  run: OptionsRun
  result: OptionsResult
  plan?: OptionsPlan
}) {
  const [chart, setChart] = useState<ContractChartSelection | null>(null)
  const history = useMemo(
    () =>
      result.equity
        .filter((point) => point.equity !== null)
        .map(({ time, equity }) => ({ time: time * 1000, equity })),
    [result.equity]
  )
  const decisions = useMemo(() => replayEvidence(run, result), [run, result])
  const { summary, coverage } = result
  const sampled = coverage.mode === 'sample' || run.coverage_mode === 'sample'
  const assumptions = Array.isArray(result.assumptions)
    ? result.assumptions
    : Object.entries(result.assumptions).map(
        ([key, value]) => `${readable(key)} · ${describe(value)}`
      )
  function openChart(
    event: MouseEvent<HTMLButtonElement>,
    symbol: string,
    time?: number | null,
    through?: number
  ) {
    setChart({ symbol, time: time ?? undefined, through, opener: event.currentTarget })
  }
  return (
    <section
      className="space-y-4 rounded-xl border bg-card p-4 sm:p-5"
      aria-label="Saved options result"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h2 className="break-words text-xl font-semibold tracking-tight">{run.name}</h2>
          {plan?.start_date && plan.end_date && (
            <p className="mt-1 text-sm text-muted-foreground">
              {dateText(plan.start_date)} – {dateText(plan.end_date)} · Entry period
            </p>
          )}
        </div>
        <span className="rounded bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
          Saved result
        </span>
      </div>
      {sampled && (
        <p className="rounded border border-amber-500/40 bg-amber-500/10 p-2 text-xs">
          Sampled strikes. A contract outside the supplied data may have qualified instead.
        </p>
      )}
      <dl className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        {mainMetrics.map(({ key, label, format }) => (
          <div key={key} className="min-w-0 rounded-lg border bg-muted/25 px-3 py-2.5">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd
              className={cn(
                'mt-0.5 break-words text-lg font-semibold tabular-nums',
                key === 'net_pnl' && netColor(summary.net_pnl)
              )}
            >
              {format(summary[key])}
            </dd>
          </div>
        ))}
      </dl>
      <p className="text-xs tabular-nums text-muted-foreground">
        Gross P&L {money(summary.gross_pnl)} · Charges {money(summary.charges)} · Open positions{' '}
        {summary.open_trades}
      </p>
      {summary.starting_cash !== undefined && (
        <p className="text-xs tabular-nums text-muted-foreground">
          Starting cash {money(summary.starting_cash)}
          {summary.open_trades > 0 &&
            ` · P&L including open positions ${money(summary.marked_pnl)}`}
        </p>
      )}
      {history.length >= 2 && (
        <section className="min-w-0 space-y-2" aria-labelledby="option-equity-title">
          <h3 id="option-equity-title" className="text-sm font-semibold">
            Equity curve
          </h3>
          <BacktestChart points={history} className="h-56" />
        </section>
      )}
      <OptionsTearSheet runId={run.id} />
      {decisions.length > 0 && <TradeDecisions key={run.id} rows={decisions} mode="Backtest" />}
      <div className="border-t pt-4">
        <section className="min-w-0 space-y-2" aria-label="Options trades">
          <h3 className="text-sm font-semibold">Trades</h3>
          {!result.trades.length && (
            <p className="text-xs text-muted-foreground">
              No trades closed. Review the contract selections and recorded gaps below.
            </p>
          )}
          <ul className="space-y-1.5">
            {result.trades.map((trade) => (
              <li key={trade.id} className="space-y-1 rounded border p-2">
                <div className="flex flex-wrap justify-between gap-2 text-xs font-medium">
                  <span className="break-all">{trade.symbol}</span>
                  <span className={cn('tabular-nums', netColor(trade.net_pnl))}>
                    {money(trade.net_pnl)} net
                  </span>
                </div>
                <p className="text-xs text-muted-foreground tabular-nums">
                  {trade.quantity} units · Buy {money(trade.entry_price)}{' '}
                  {momentText(trade.entry_time, 'Asia/Kolkata')} · Sell {money(trade.exit_price)}{' '}
                  {momentText(trade.exit_time, 'Asia/Kolkata')}
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs text-muted-foreground">
                    {trade.exit_reason === 'next_session_square_off'
                      ? 'Scheduled next-session exit'
                      : readable(trade.exit_reason)}
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={(event) =>
                      openChart(event, trade.symbol, trade.entry_time, trade.exit_time)
                    }
                  >
                    <CandlestickChart className="size-3.5" /> View trade chart
                  </Button>
                </div>
                {(trade.entry_fill || trade.exit_fill) && (
                  <details className="text-xs text-muted-foreground">
                    <summary className="cursor-pointer font-medium">Fill details</summary>
                    <div className="mt-1 grid gap-2 sm:grid-cols-2">
                      {trade.entry_fill && <FillReceipt label="Buy" fill={trade.entry_fill} />}
                      {trade.exit_fill && <FillReceipt label="Sell" fill={trade.exit_fill} />}
                    </div>
                  </details>
                )}
              </li>
            ))}
            {result.open_positions.map((position) => (
              <li
                key={position.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded border p-2 text-xs"
              >
                <span className="break-all">
                  {position.symbol} · Open at end · {money(position.entry_price)} entry
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={(event) => openChart(event, position.symbol, position.entry_time)}
                >
                  View position chart
                </Button>
              </li>
            ))}
          </ul>
        </section>
      </div>
      <details className="rounded border p-2" open={result.trades.length === 0}>
        <summary className="cursor-pointer text-xs font-medium">
          Contract selections ({result.selections.length})
        </summary>
        <ul className="mt-2 divide-y">
          {keyedRows(
            result.selections,
            (item) => `${item.date}:${item.side}:${item.symbol ?? ''}`
          ).map(({ key, row: item }) => (
            <li className="py-2 text-xs" key={key}>
              <div className="flex flex-wrap justify-between gap-2">
                <strong>
                  {item.date} · {item.side}
                </strong>
                <span className="text-muted-foreground">{readable(item.status)}</span>
              </div>
              {item.symbol && (
                <button
                  type="button"
                  className="break-all text-left font-medium text-primary underline underline-offset-2"
                  onClick={(event) => openChart(event, item.symbol ?? '', item.selected_at)}
                >
                  {item.symbol}
                </button>
              )}
              <p className="text-muted-foreground">
                Reference {money(item.reference_price)} · Highest entry-window open{' '}
                {money(item.highest_entry_window_open)}
              </p>
            </li>
          ))}
        </ul>
      </details>
      {!!result.gaps.length && (
        <details className="rounded border border-amber-500/40 p-2">
          <summary className="cursor-pointer text-xs font-medium">
            Data gaps and exclusions ({result.gaps.length})
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
            {keyedRows(result.gaps, describe).map(({ key, row }) => (
              <li key={key}>{describe(row)}</li>
            ))}
          </ul>
        </details>
      )}
      <details className="rounded border p-2">
        <summary className="cursor-pointer text-xs font-medium">Fill and cost assumptions</summary>
        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
          {assumptions.map((assumption) => (
            <li key={assumption}>{assumption}</li>
          ))}
        </ul>
      </details>
      {run.script && (
        <details className="rounded border p-2">
          <summary className="cursor-pointer text-xs font-medium">Saved OpenScript</summary>
          <pre className="mt-2 overflow-auto whitespace-pre-wrap break-words text-[11px]">
            {run.script}
          </pre>
        </details>
      )}
      <AgentHandoff runId={run.id} />
      {chart && (
        <OptionsContractChartDialog
          runId={run.id}
          selection={chart}
          events={result.events}
          onClose={() => setChart(null)}
        />
      )}
    </section>
  )
}
