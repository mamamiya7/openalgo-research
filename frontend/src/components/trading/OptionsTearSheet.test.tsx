import { describe, expect, it, vi } from 'vitest'
import { webClient } from '@/api/client'
import { renderWithQuery } from '@/test/queryRender'
import { screen, within } from '@/test/test-utils'
import { OptionsTearSheet } from './OptionsTearSheet'

vi.mock('@/api/client', () => ({
  webClient: { get: vi.fn(), getUri: ({ url }: { url: string }) => url },
}))

describe('saved options tear sheet', () => {
  it('shows the archived metrics and offers exports without replaying the study', async () => {
    vi.mocked(webClient.get).mockResolvedValueOnce({
      data: {
        quality: { price_basis: 'minute_open_only', gap_count: 1, stale_at_end: false, sessions: 2 },
        account: {
          funding_basis: 'automatic_cover_observed_cash_deficit',
          marked_equity: 1100,
          marked_pnl: 100,
          marked_return_pct: 10,
          max_drawdown_pct: null,
          ending_cash: 1100,
        },
        trade_stats: {
          sample: 2,
          wins: 1,
          losses: 1,
          breakeven: 0,
          win_rate_pct: 50,
          profit_factor: 3,
          average_win: 150,
          average_loss: -50,
          average_trade: 50,
          best_trade: 150,
          worst_trade: -50,
          by_side: [{ label: 'CE', trades: 1, wins: 1, net_pnl: 150 }],
          by_exit: [{ label: 'stop_loss', trades: 1, wins: 0, net_pnl: -50 }],
        },
        costs: {
          charges: 40,
          realized_charges: null,
          open_position_charges: null,
          slippage_cost: null,
          tick_rounding_cost: null,
          total_price_impact: null,
          breakdown: {},
        },
        curve: [],
        weekly: [
          { week_start: '2026-10-12', sessions: 2, trades: 2, realized_pnl: 100, equity_change: 100 },
        ],
      },
    })
    renderWithQuery(<OptionsTearSheet runId="october" />)
    expect(await screen.findByRole('table', { name: 'Weekly results' })).toHaveTextContent('12 Oct')
    expect(screen.getByRole('table', { name: 'Calls and puts' })).toHaveTextContent('CE')
    expect(screen.getByRole('table', { name: 'Exit reasons' })).toHaveTextContent('Stop loss')
    expect(screen.getByText('Estimated from this run’s peak funding need')).toBeInTheDocument()
    const costs = screen.getByRole('region', { name: 'Execution costs' })
    expect(within(costs).getByText('₹40.00')).toBeInTheDocument()
    expect(within(costs).getAllByText('—').length).toBeGreaterThan(0)
    expect(screen.getByRole('link', { name: 'Report HTML' })).toHaveAttribute(
      'href',
      '/options-backtest/runs/october/export/html'
    )
    expect(screen.getByRole('link', { name: 'Trades CSV' })).toHaveAttribute(
      'href',
      '/options-backtest/runs/october/export/csv'
    )
    expect(webClient.get).toHaveBeenCalledWith(
      '/options-backtest/runs/october/tear-sheet',
      expect.objectContaining({ signal: expect.any(AbortSignal) })
    )
  })
})
