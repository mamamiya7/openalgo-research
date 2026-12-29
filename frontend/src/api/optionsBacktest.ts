import type { Bar } from 'openalgo-charts'
import type { InputValue } from '@/lib/trading/backtestInputs'
import { webClient } from './client'

const BASE = '/options-backtest'

export type OptionsSource = 'fyers' | 'import' | 'saved'
export type OptionsFillModel = 'minute_open' | 'ohlc_protective_stop'
export type OptionsCoverageMode = 'complete' | 'sample'
export type OptionsRunStatus =
  | 'queued'
  | 'running'
  | 'paused'
  | 'cancelling'
  | 'cancelled'
  | 'completed'
  | 'failed'

export interface OptionsSettings {
  premium_min: number
  premium_target: number
  premium_max: number
  lots: number
  capital: number | null
  brokerage_flat: number
  brokerage_percent: number
  slippage_bps: number
  selection_time?: string
  entry_start?: string
  entry_cutoff?: string
  carry_exit_time?: string
  fill_model?: OptionsFillModel
  inputs?: Record<string, InputValue>
}

export interface OptionsTemplate {
  name: string
  script: string
  settings: OptionsSettings
}

export interface OptionsCoverage {
  mode?: string
  source?: string
  price_basis?: string
  sessions?: string[]
  exit_only?: string[]
  requests_cached?: number | null
  requests_downloaded?: number | null
  requests_pending?: number | null
  request_limit?: number | null
  request_count_known?: boolean
  message?: string
  notes?: string[]
  pending_expiries?: string[]
  contracts?: number
  candles?: number
  selection_time?: string
  source_runs?: { id: string; data_digest: string }[]
}

export interface OptionsPlanRequest {
  source: Exclude<OptionsSource, 'saved'>
  start_date: string
  end_date: string
  coverage_mode: OptionsCoverageMode
  dataset?: unknown
  selection_time?: string
}

export interface OptionsPlan extends Omit<OptionsPlanRequest, 'dataset' | 'source'> {
  id: string
  source: OptionsSource
  status: string
  message?: string
  coverage: OptionsCoverage
}

export interface OptionsRunRequest {
  plan_id: string
  name: string
  script: string
  program: string
  settings: OptionsSettings
}

export interface OptionsSummary {
  closed_trades: number
  open_trades: number
  gross_pnl: number
  net_pnl: number
  charges: number
  max_drawdown: number | null
  peak_cash_required: number | null
  ending_cash: number | null
  marked_equity: number | null
  starting_cash?: number
  marked_pnl?: number
}

type ContractSide = 'CE' | 'PE'

export interface OptionsFillReceipt {
  reference_price: number
  slipped_price: number
  price: number
  slippage_cost: number
  tick_rounding_cost: number
  total_price_impact: number
  basis: string
  bar_time: number
  charges: Record<string, number>
}

export interface OptionsPosition {
  id: string
  symbol: string
  side: ContractSide
  expiry: string
  quantity: number
  entry_time: number
  entry_price: number
  entry_fill?: OptionsFillReceipt
}

export interface OptionsTrade extends OptionsPosition {
  exit_time: number
  exit_price: number
  exit_fill?: OptionsFillReceipt
  exit_reason: string
  gross_pnl: number
  net_pnl: number
  charges: number
}

export interface OptionsSelection {
  date: string
  side: ContractSide
  symbol: string | null
  expiry: string | null
  reference_price: number | null
  selected_at?: number | null
  trigger_price?: number | null
  highest_entry_window_open?: number | null
  status: string
}

export interface OptionsEvent {
  time: number
  symbol: string
  side: ContractSide
  kind: string
  price: number | null
  reason?: string | null
  trade_id?: string | null
}

export interface OptionsResult {
  engine: string | { name: string; version: string; simulation_version: number }
  assumptions: string[] | Record<string, unknown>
  coverage: OptionsCoverage
  summary: OptionsSummary
  selections: OptionsSelection[]
  trades: OptionsTrade[]
  open_positions: OptionsPosition[]
  events: OptionsEvent[]
  equity: { time: number; equity: number | null; cash: number }[]
  gaps: unknown[]
}

export interface OptionsRun {
  id: string
  name: string
  status: OptionsRunStatus
  stage?: string
  message?: string
  progress?: { percent?: number; coverage?: OptionsCoverage } & Partial<OptionsCoverage>
  created_at?: string
  start_date?: string
  end_date?: string
  coverage_mode?: OptionsCoverageMode
  summary?: OptionsSummary | null
  result?: OptionsResult | null
  settings?: OptionsSettings
  script?: string
  data_digest?: string | null
  plan_id: string
}

export interface OptionsContractChart {
  symbol: string
  candles: Bar[]
  price_basis?: 'minute_open_only' | 'one_minute_ohlcv'
}

export function isActiveOptionsRun(status: string) {
  return status === 'queued' || status === 'running' || status === 'cancelling'
}

export const optionsBacktest = {
  async template(signal?: AbortSignal) {
    const { data } = await webClient.get<OptionsTemplate>(`${BASE}/template`, { signal })
    return data
  },

  async plan(request: OptionsPlanRequest) {
    const { data } = await webClient.post<OptionsPlan>(`${BASE}/plan`, request)
    return data
  },

  async planSavedWeeks(runIds: string[]) {
    const { data } = await webClient.post<OptionsPlan>(`${BASE}/plan/saved-weeks`, { run_ids: runIds })
    return data
  },

  async getPlan(id: string, signal?: AbortSignal) {
    const { data } = await webClient.get<OptionsPlan>(`${BASE}/plan/${encodeURIComponent(id)}`, {
      signal,
    })
    return data
  },

  async start(request: OptionsRunRequest) {
    const { data } = await webClient.post<OptionsRun>(`${BASE}/runs`, request)
    return data
  },

  async compare(id: string, name: string, changes: Partial<OptionsSettings>) {
    const { data } = await webClient.post<OptionsRun>(`${BASE}/runs/${encodeURIComponent(id)}/compare`, {
      name,
      changes,
    })
    return data
  },

  async list(signal?: AbortSignal) {
    const { data } = await webClient.get<{ runs: OptionsRun[] }>(`${BASE}/runs`, { signal })
    return data.runs
  },

  async run(id: string, signal?: AbortSignal) {
    const { data } = await webClient.get<OptionsRun>(`${BASE}/runs/${encodeURIComponent(id)}`, {
      signal,
    })
    return data
  },

  async control(id: string, action: 'cancel' | 'resume') {
    const { data } = await webClient.post<OptionsRun>(
      `${BASE}/runs/${encodeURIComponent(id)}/${action}`
    )
    return data
  },

  async chart(id: string, symbol: string, signal?: AbortSignal) {
    const { data } = await webClient.get<OptionsContractChart>(
      `${BASE}/runs/${encodeURIComponent(id)}/contracts`,
      { params: { symbol }, signal }
    )
    return data
  },
}
