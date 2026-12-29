import type { JourneyCheckObservation, JourneyDecision, JourneyTradeResampling } from '@/api/researchJourney'

const checkNames: Record<string, string> = {
  feasibility: 'Funding and sizing',
  operating_capacity: 'Funding and sizing',
  higher_costs: 'Performance at higher costs',
  neighboring_settings: 'Performance of nearby settings',
  sample_and_distribution: 'Trade sample and spread',
  prefix_0: 'First historical period',
  prefix_1: 'Second historical period',
  prefix_2: 'Third historical period',
}

function checkName(key: string) {
  return checkNames[key] ?? 'Recorded validation check'
}

const format = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })

function showObservation(check: string, observation: JourneyCheckObservation) {
  const facts = observation.facts
  if (check === 'neighboring_settings' && typeof facts.passing === 'number' && typeof facts.tested === 'number') {
    return `${format.format(facts.passing)} of ${format.format(facts.tested)} nearby settings passed`
  }
  const metrics: Array<[string, string, string?]> =
    check === 'higher_costs'
      ? [['net_return_pct', 'Net return', '%'], ['max_drawdown_pct', 'Drawdown', '%']]
      : check === 'sample_and_distribution'
        ? [['closed_trades', 'Closed trades'], ['entry_dates', 'Entry dates']]
        : [['admitted_requests', 'Admitted entries'], ['cash_shortfall', 'Cash shortfalls'], ['percentage_policy', 'Sizing breaches']]
  return metrics.flatMap(([key, label, suffix = '']) => {
    const value = facts[key]
    return typeof value === 'number' && Number.isFinite(value)
      ? [`${label}: ${format.format(value)}${suffix}`]
      : []
  }).join(' · ') || (observation.passed ? 'Passed' : 'Failed')
}

function Measurement({ measurement }: { measurement: NonNullable<JourneyDecision['measurement']> }) {
  const funding = ['feasibility', 'operating_capacity'].includes(measurement.target_check)
  let verdict: string
  if (measurement.assessment === 'repeated_failure') {
    verdict = 'This check repeated a verified failure.'
  } else if (measurement.assessment === 'target_unmeasured') {
    verdict = measurement.outcome === 'blocked'
      ? 'Funding or sizing blocked this test before the check could be measured.'
      : 'The saved result has no measurement for this check.'
  } else if (measurement.assessment === 'target_failed') {
    verdict = funding ? 'The funding and sizing check still failed.' : 'This performance check still failed.'
  } else if (funding && measurement.outcome !== 'validated') {
    verdict = 'Funding and sizing passed. The setup still failed overall validation.'
  } else {
    verdict = 'This check passed.'
  }
  return (
    <div className="space-y-1">
      <p><strong>Measured result:</strong> {verdict}</p>
      {measurement.before && <p>Before: {showObservation(measurement.target_check, measurement.before)}</p>}
      {measurement.after && <p>After: {showObservation(measurement.target_check, measurement.after)}</p>}
      {measurement.follow_up_check && (
        <p><strong>Follow-up:</strong> A later test used this result to check {checkName(measurement.follow_up_check).toLowerCase()}.</p>
      )}
    </div>
  )
}

export function TradeResampling({ evidence, initialSearch }: { evidence: JourneyTradeResampling; initialSearch?: boolean }) {
  const { status, closed_trades, minimum_trades, profitable_paths_pct, return_p05_pct, simulations } = evidence
  return (
    <section aria-label="Trade resampling" className="mt-2 space-y-1 text-xs">
      <p className="font-medium">Trade resampling</p>
      {status === 'insufficient_trades' ? (
        <p>{format.format(closed_trades)} closed trades. At least {format.format(minimum_trades)} are needed to judge.</p>
      ) : status === 'measured' && typeof profitable_paths_pct === 'number' && typeof return_p05_pct === 'number' && typeof simulations === 'number' ? (
        <p>
          {format.format(profitable_paths_pct)}% of {format.format(simulations)} simulated sequences were profitable.
          {' '}The 5th percentile return was {format.format(return_p05_pct)}%.
        </p>
      ) : <p>Resampling evidence is unavailable for this result.</p>}
      {initialSearch && <p>From the initial research result.</p>}
      <p className="text-muted-foreground">Supplemental check using recorded historical trade profits and losses in rupees.</p>
    </section>
  )
}

export function ResearchDecisionFeedback({ decision }: { decision: JourneyDecision }) {
  const { diagnosis, measurement, trade_resampling } = decision
  const failedCheck = measurement?.target_check ?? diagnosis?.target_ref?.split('/')[1]
  return (
    <>
      {diagnosis && (
        <section aria-label="Testable hypothesis" className="mt-2 space-y-1 text-xs">
          <p className="font-medium">Testable hypothesis</p>
          {failedCheck && <p>Failed check: {checkName(failedCheck)}</p>}
          <p>Expected change: {diagnosis.prediction}</p>
          <p>Would disconfirm: {diagnosis.falsifier}</p>
          {measurement && <Measurement measurement={measurement} />}
        </section>
      )}
      {trade_resampling && <TradeResampling evidence={trade_resampling} />}
    </>
  )
}
