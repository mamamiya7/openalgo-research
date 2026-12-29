import type { Chart } from 'openalgo-charts'
import { Route, Routes } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { OptionsPlan, OptionsResult, OptionsRun, OptionsTemplate } from '@/api/optionsBacktest'
import OptionsBacktester from '@/pages/OptionsBacktester'
import Tools from '@/pages/Tools'
import { renderWithQuery } from '@/test/queryRender'
import { screen, userEvent, waitFor } from '@/test/test-utils'
import { OptionsBacktestPanel } from './OptionsBacktestPanel'

const mocks = vi.hoisted(() => ({
  template: vi.fn(),
  plan: vi.fn(),
  planSavedWeeks: vi.fn(),
  getPlan: vi.fn(),
  start: vi.fn(),
  list: vi.fn(),
  run: vi.fn(),
  control: vi.fn(),
  chart: vi.fn(),
  setMarkers: vi.fn(),
  addSeries: vi.fn(),
  getAgentStatus: vi.fn(),
}))

vi.mock('@/api/optionsBacktest', async (original) => ({
  ...(await original<typeof import('@/api/optionsBacktest')>()),
  optionsBacktest: mocks,
}))

vi.mock('@/api/agent', async (original) => ({
  ...(await original<typeof import('@/api/agent')>()),
  getStatus: mocks.getAgentStatus,
}))

vi.mock('openalgo-charts', async (original) => ({
  ...(await original<typeof import('openalgo-charts')>()),
  createChart: () =>
    ({
      addSeries: mocks.addSeries,
      fitContent: vi.fn(),
      destroy: vi.fn(),
      setVisibleLogicalRange: vi.fn(),
    }) as unknown as Chart,
}))

const TEMPLATE: OptionsTemplate = {
  name: 'NIFTY Weekly Premium Breakout',
  script:
    'version 1\nstrategy("FIA")\ntriggerMultiple = input(1.5, "Trigger multiple")\nif close >= open * triggerMultiple\n    buy(tag = "FIA")\n',
  settings: {
    premium_min: 50,
    premium_target: 62,
    premium_max: 75,
    lots: 1,
    capital: null,
    brokerage_flat: 20,
    brokerage_percent: 0,
    slippage_bps: 5,
  },
}

const PLAN: OptionsPlan = {
  id: 'plan-a',
  source: 'fyers',
  coverage_mode: 'complete',
  start_date: '2026-11-23',
  end_date: '2026-11-23',
  status: 'planned',
  coverage: {
    requests_cached: 4,
    requests_pending: 20,
    request_limit: 10,
    sessions: ['2026-11-23', '2026-11-24'],
    exit_only: ['2026-11-24'],
  },
}

const SYMBOL = 'NSE:NIFTY26N2423300CE'
const TIME = 1795406580
const SAVED: OptionsResult = {
  engine: 'openscript',
  assumptions: ['Fills use the next available minute open.'],
  coverage: { mode: 'full' },
  summary: {
    closed_trades: 1,
    open_trades: 0,
    gross_pnl: 200,
    net_pnl: 150,
    charges: 50,
    max_drawdown: 400,
    peak_cash_required: 4600,
    ending_cash: 50150,
    marked_equity: 50150,
  },
  trades: [
    {
      id: '1',
      symbol: SYMBOL,
      side: 'CE',
      expiry: '2026-11-24',
      quantity: 65,
      entry_time: TIME,
      entry_price: 72,
      exit_time: TIME + 60,
      exit_price: 76,
      exit_reason: 'session_square_off',
      gross_pnl: 200,
      net_pnl: 150,
      charges: 50,
    },
  ],
  selections: [
    {
      date: '2026-11-23',
      side: 'CE',
      symbol: SYMBOL,
      expiry: '2026-11-24',
      reference_price: 62,
      selected_at: TIME - 60,
      highest_entry_window_open: 84,
      status: 'entered',
    },
  ],
  events: [
    { time: TIME - 60, symbol: SYMBOL, side: 'CE', kind: 'selection', price: 62 },
    { time: TIME, symbol: SYMBOL, side: 'CE', kind: 'entry', price: 72, trade_id: '1' },
    { time: TIME + 60, symbol: SYMBOL, side: 'CE', kind: 'exit', price: 76, trade_id: '1' },
  ],
  gaps: [],
  open_positions: [],
  equity: [],
}

const RUN: OptionsRun = { id: 'run-a', name: TEMPLATE.name, status: 'queued', plan_id: PLAN.id }

describe('NIFTY options backtest', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    window.history.replaceState(null, '', '/trading')
    mocks.template.mockResolvedValue(TEMPLATE)
    mocks.plan.mockResolvedValue(PLAN)
    mocks.getPlan.mockResolvedValue(PLAN)
    mocks.start.mockResolvedValue(RUN)
    mocks.list.mockResolvedValue([RUN])
    mocks.getAgentStatus.mockResolvedValue({
      agent_available: true,
      configured: true,
      has_openalgo_api_key: true,
    })
    mocks.addSeries.mockReturnValue({
      setData: vi.fn(),
      createMarkers: () => ({ setMarkers: mocks.setMarkers }),
    })
  })

  it('runs the compiled settings, resumes, and reopens saved candles for the actual trade', async () => {
    const user = userEvent.setup()
    const completed = {
      ...RUN,
      status: 'completed',
      result: SAVED,
      settings: TEMPLATE.settings,
      script: TEMPLATE.script,
    } as const
    mocks.run.mockResolvedValue({ ...RUN, status: 'paused', message: 'FYERS quota exhausted.' })
    mocks.control.mockImplementation(async () => {
      mocks.run.mockResolvedValue(completed)
      mocks.list.mockResolvedValue([completed])
      return completed
    })
    mocks.chart.mockResolvedValue({
      symbol: SYMBOL,
      price_basis: 'one_minute_ohlcv',
      candles: [
        { time: TIME - 60, open: 62, high: 65, low: 60, close: 64 },
        { time: TIME, open: 72, high: 75, low: 70, close: 74 },
        { time: TIME + 60, open: 76, high: 78, low: 75, close: 77 },
      ],
    })
    const first = renderWithQuery(<OptionsBacktestPanel onOpenChart={vi.fn()} />)
    const trigger = await screen.findByRole(
      'spinbutton',
      { name: 'Trigger multiple' },
      { timeout: 6_000 }
    )
    expect(trigger).toHaveValue(1.5)
    await user.clear(trigger)
    await user.type(trigger, '1.3')
    await user.click(screen.getByRole('button', { name: 'Review data plan' }))
    expect(await screen.findByRole('region', { name: 'Data plan' })).toHaveTextContent(
      'Overnight exit session'
    )
    expect(mocks.start).not.toHaveBeenCalled()
    await user.click(screen.getByRole('button', { name: 'Run options backtest' }))
    expect(mocks.start).toHaveBeenCalledWith(
      expect.objectContaining({
        plan_id: PLAN.id,
        script: TEMPLATE.script,
        program: expect.any(String),
        settings: expect.objectContaining({ capital: null, inputs: { triggerMultiple: 1.3 } }),
      })
    )
    expect(await screen.findByText('FYERS quota exhausted.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Resume backtest' }))
    expect(mocks.control).toHaveBeenCalledWith(RUN.id, 'resume')
    expect(await screen.findByRole('region', { name: 'Saved options result' })).toHaveTextContent(
      '₹150.00'
    )
    expect(await screen.findByRole('link', { name: 'Ask Agent about this run' })).toHaveAttribute(
      'href',
      '/agent'
    )
    first.unmount()

    expect(new URLSearchParams(window.location.search).get('optionRun')).toBe(RUN.id)
    renderWithQuery(<OptionsBacktestPanel onOpenChart={vi.fn()} />)
    await user.click(await screen.findByRole('button', { name: 'View trade chart' }))
    expect(
      await screen.findByRole('dialog', { name: `${SYMBOL} · Option chart` })
    ).toBeInTheDocument()
    await waitFor(() => expect(mocks.addSeries).toHaveBeenCalledWith('candlestick'))
    expect(mocks.chart).toHaveBeenCalledWith(RUN.id, SYMBOL, expect.any(AbortSignal))
    expect(mocks.setMarkers).toHaveBeenCalledWith([
      expect.objectContaining({ time: TIME - 60, text: 'Selected' }),
      expect.objectContaining({ time: TIME, text: 'Buy' }),
      expect.objectContaining({ time: TIME + 60, text: 'Sell' }),
    ])
    expect(mocks.start).toHaveBeenCalledTimes(1)
  })

  it('uses a frozen plan when starting a comparison from a saved run', async () => {
    const user = userEvent.setup()
    const imported = { ...PLAN, source: 'import', coverage_mode: 'sample' } as const
    const completed = {
      ...RUN,
      status: 'completed',
      result: SAVED,
      settings: TEMPLATE.settings,
      script: TEMPLATE.script,
    } as const
    mocks.list.mockResolvedValue([completed])
    mocks.run.mockResolvedValue(completed)
    mocks.getPlan.mockResolvedValue(imported)
    renderWithQuery(<OptionsBacktestPanel onOpenChart={vi.fn()} />)
    await user.click(screen.getByRole('button', { name: 'Saved runs' }))
    await user.click(await screen.findByRole('button', { name: 'Use these settings in a new run' }))
    expect(await screen.findByText('Using the reviewed saved dataset.')).toBeVisible()
    expect(await screen.findByRole('region', { name: 'Data plan' })).toHaveTextContent(
      'Sampled strikes'
    )
    await user.click(await screen.findByRole('button', { name: 'Run options backtest' }))
    await waitFor(() =>
      expect(mocks.start).toHaveBeenCalledWith(expect.objectContaining({ plan_id: PLAN.id }))
    )
    expect(mocks.plan).not.toHaveBeenCalled()
  })

  it('opens from Tools and starts a multiweek replay from saved data', async () => {
    const user = userEvent.setup()
    window.history.replaceState(null, '', '/tools')
    mocks.list.mockResolvedValue([
      { ...RUN, id: 'oct-first', name: 'October 12–16', status: 'completed' },
      { ...RUN, id: 'oct-next', name: 'October 19–23', status: 'completed' },
    ])
    mocks.planSavedWeeks.mockResolvedValue({ ...PLAN, source: 'saved', status: 'ready' })
    mocks.run.mockResolvedValue(RUN)
    renderWithQuery(
      <Routes>
        <Route path="/tools" element={<Tools />} />
        <Route path="/tools/options-backtester" element={<OptionsBacktester />} />
      </Routes>
    )
    await user.click(screen.getByRole('link', { name: /Options Backtester/ }))
    expect(await screen.findByRole('button', { name: 'Back to Tools' })).toBeVisible()
    await user.selectOptions(await screen.findByLabelText('Data source'), 'saved')
    await user.click(await screen.findByRole('checkbox', { name: 'October 12–16' }))
    expect(screen.getByRole('button', { name: 'Review data plan' })).toBeDisabled()
    await user.click(screen.getByRole('checkbox', { name: 'October 19–23' }))
    await user.click(screen.getByText('Execution, contract selection and costs'))
    await user.selectOptions(screen.getByLabelText('Fill model'), 'ohlc_protective_stop')
    await user.click(screen.getByRole('button', { name: 'Review data plan' }))
    expect(mocks.planSavedWeeks).toHaveBeenCalledWith(['oct-first', 'oct-next'])
    await user.click(await screen.findByRole('button', { name: 'Run options backtest' }))
    expect(mocks.start).toHaveBeenCalledWith(
      expect.objectContaining({
        plan_id: PLAN.id,
        settings: expect.objectContaining({ fill_model: 'ohlc_protective_stop' }),
      })
    )
  })
})
