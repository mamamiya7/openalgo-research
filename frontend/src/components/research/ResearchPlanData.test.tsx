import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { JourneyPlan } from '@/api/researchJourney'
import { ResearchPlanData } from './ResearchPlanData'

const data: JourneyPlan['data'] = {
  stocks: 4,
  signals: 30,
  from: '2026-01-01',
  to: '2026-03-31',
  excluded: [{ symbol: 'ABC', reason: 'Broker price unavailable' }],
}

describe('ResearchPlanData', () => {
  it('distinguishes usable, pending and excluded signals from the closed-trade bound', () => {
    render(<ResearchPlanData data={{
      ...data,
      readiness: {
        usable_signals: 27,
        pending_signals: 2,
        stocks_with_excluded_signals: 1,
        minimum_sample: { max_closed_trades: 29, required: 30 },
        independent_later_period_unavailable: true,
      },
    }} />)
    expect(screen.getByText('27 of 30')).toBeVisible()
    expect(screen.getByText('signals with usable price history')).toBeVisible()
    expect(screen.getByText(/2 signals have no entry yet/)).toBeVisible()
    expect(screen.getByText(/1 signal exclusion across 1 stock/)).toBeVisible()
    expect(screen.getByText(/at most 29 closed trades. Validation requires at least 30/)).toBeVisible()
    expect(screen.getByText(/too little history for an independent later-period check/)).toBeVisible()
  })

  it('shows supplied totals without claims about older plans', () => {
    render(<ResearchPlanData data={data} />)
    expect(screen.getByText('signals supplied')).toBeVisible()
    expect(screen.queryByText(/closed trades/)).not.toBeInTheDocument()
    expect(screen.queryByText(/independent later-period check/)).not.toBeInTheDocument()
  })
})
