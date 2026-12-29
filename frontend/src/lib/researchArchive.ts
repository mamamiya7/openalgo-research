export const archiveKinds = {
  finding: 'Finding',
  backtest: 'Backtest',
  what_if: 'What-if',
  monte_carlo: 'Monte Carlo',
  optimization: 'Optimisation',
  validation: 'Validation',
  comparison: 'Comparison',
  study: 'Study',
}
export const archiveSources = {
  local: 'Local studies',
  research: 'Backtest & Optimize',
  options: 'Options Backtester',
  portfolio: 'Portfolio Backtester',
}

export function labelFor(labels: Record<string, string>, value: string) {
  return Object.hasOwn(labels, value) ? labels[value] : value
}

const updated = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

export function archiveDate(seconds: number) {
  return seconds ? updated.format(seconds * 1000) : ''
}
