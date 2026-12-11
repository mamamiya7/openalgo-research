const recordedNumber = (value: unknown) =>
  typeof value === 'number' && Number.isFinite(value) ? value : null

export function hasHistoricalBacktest(summary?: Record<string, unknown> | null) {
  return recordedNumber(summary?.net_pnl) !== null || recordedNumber(summary?.net_return_pct) !== null
}

export function HistoricalBacktestOutcome({
  label,
  summary,
}: {
  label: string
  summary?: Record<string, unknown> | null
}) {
  const pnl = recordedNumber(summary?.net_pnl)
  const percent = recordedNumber(summary?.net_return_pct)
  const measured = pnl ?? percent
  if (measured === null) return null

  return (
    <div className="space-y-1">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd>
        <p className="font-medium">
          {measured > 0 ? 'Profitable historical backtest' : measured < 0 ? 'Historical backtest loss' : 'Break-even historical backtest'}
        </p>
        <p className="tabular-nums">
          {pnl !== null && <>₹{pnl.toLocaleString('en-IN', { maximumFractionDigits: 2 })}</>}
          {pnl !== null && percent !== null && ' · '}
          {percent !== null && <>{percent.toLocaleString('en-IN', { maximumFractionDigits: 2, signDisplay: 'exceptZero' })}%</>}
        </p>
      </dd>
    </div>
  )
}
