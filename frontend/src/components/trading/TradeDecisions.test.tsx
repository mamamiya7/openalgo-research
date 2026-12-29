import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import type { OptionsResult, OptionsRun } from '@/api/optionsBacktest'
import { logEvidence, replayEvidence } from './tradeEvidence'
import { TradeDecisions } from './TradeDecisions'

const event = (outcome: string, side = 'CE') => '[11:01:58 IST] PAPER | DECISION v1 ' +
  JSON.stringify({ outcome, side, symbol: 'NIFTY22DEC2625850' + side, rule: 'CORE STAGED +2',
    reason: 'Fresh breakout and revisit', sizing: '1 base plus 2', units: 195, lots: 3, price: '85.30', when: '10:49' })

describe('Trade intelligence', () => {
  it('ties archived sizing and the final funding check to the same side without assigning a fill', () => {
    const data = logEvidence([
      '[10:15:00 IST] NIFTY 10:14 | Close 25511.75 | H4 25800.570 | L4 25532.830 | Range 210.8 vs 7-day average 178.47.',
      '[10:15:00 IST] Locked entry size | CE 1 lot(s) | PE 3 lot(s).',
      '[10:15:10 IST] WAITING FOR FUNDS | NIFTY22DEC2625250PE needs Rs17,230.83 including fees. Usable cash Rs5,582.44. No order sent. Next check around 10:15:25 IST if still eligible.',
      '[10:15:25 IST] WAITING FOR FUNDS | NIFTY22DEC2625250PE needs Rs17,230.83 including fees. Usable cash Rs5,582.44. No order sent. Next check around 10:15:40 IST if still eligible.',
      '[15:00:04 IST] SKIP 2026-12-17:PE: 15:00 cutoff reached while waiting.',
    ].join('\n'))
    expect(data.rows).toHaveLength(4)
    expect(data.rows[0]).toMatchObject({ side: 'PE', lots: 3, outcome: 'SKIP' })
    expect(data.rows[0].reason).toContain('Rs17,230.83')
    expect(data.rows[0].sizing).toContain('L4 25532.830')
    expect(data.rows[1].logged).toBe('10:15:25')
  })
  it('keeps unsupported records visible, removes only validated rows, and separates confirmation stages', () => {
    const bad = '[10:00:00 IST] DECISION v1 {"outcome":"BUY","sizing":{}}'
    const invalid = event('BUY').replace('"units":195', '"units":-4')
    const source = [bad, invalid, event('SUBMITTED'), event('PARTIAL'), event('BUY'), event('SKIP','PE')].join('\r\n')
    const data = logEvidence(source)
    expect(data.ordinary).toBe(bad + '\n' + invalid)
    expect(data.rows.map(r => r.outcome)).toEqual(['SKIP','BUY','PARTIAL','SUBMITTED'])
    render(<TradeDecisions rows={data.rows} mode="Paper" />)
    expect(screen.getByText('Paper · simulated')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Decision outcome'), { target: { value: 'Entries' } })
    expect(screen.queryByText('Submitted')).toBeNull()
    expect(screen.getAllByText('Filled 3 lots · 195 units')).toHaveLength(2)
    expect(screen.getAllByText('10:49 · logged 11:01:58')).toHaveLength(2)
    fireEvent.change(screen.getByLabelText('Option side'), { target: { value: 'PE' } })
    expect(screen.getByText('No matching decisions.')).toBeInTheDocument()
  })
  it('reads the full Daily HM rule including vertical bars, without double counting', () => {
    const old = '[11:01:58 IST] PAPER | 2026-12-18 10:49 | BUY | DAILY HM | BOTH aligned accelerations (RSI-EMA + EMA-WMA) | NIFTY22DEC2625850CE | 3 lots (195 units) at Rs85.30 | test | delayed reconstruction'
    expect(logEvidence(old).rows[0]).toMatchObject({ outcome: 'BUY', lots: 3, side: 'CE', when: '2026-12-18 10:49' })
    expect(logEvidence(old + '\n' + event('BUY')).rows).toHaveLength(1)
    expect(logEvidence('[09:45:31 IST] PAPER | Observation paused | History unavailable').rows[0].outcome).toBe('BLOCKED')
    expect(logEvidence('[10:00:00 IST] EXECUTION HALTED: Unresolved lock').rows[0].lots).toBeUndefined()
  })
  it('matches the correct day and contract, uses the saved size and retains skips and exits', () => {
    const result = { assumptions: { settings: { lots: 2 } }, open_positions: [], selections: [
      { date: '2026-12-17', side: 'CE', status: 'entered', symbol: 'ACE', trigger_price: 75 },
      { date: '2026-12-18', side: 'CE', status: 'insufficient_cash', symbol: 'ACE' },
      { date: '2026-12-18', side: 'PE', status: 'no_signal', symbol: 'BPE' },
    ], trades: [{ id: '2026-12-17-CE', side: 'CE', symbol: 'ACE', entry_time: Date.parse('2026-12-17T05:19Z') / 1000,
      entry_price: 75, quantity: 130, exit_time: Date.parse('2026-12-18T03:48Z') / 1000, exit_price: 78, exit_reason: 'next_session' }] } as unknown as OptionsResult
    const rows = replayEvidence({} as OptionsRun, result)
    expect(rows.find(r => r.outcome === 'BUY')).toMatchObject({ lots: 2, units: 130, trigger: '75', when: '2026-12-17 10:49' })
    expect(rows.find(r => r.outcome === 'EXIT')?.reason).toBe('next session')
    expect(rows.find(r => r.outcome === 'BLOCKED')?.reason).toContain('cash')
    expect(rows.find(r => r.outcome === 'SKIP')?.side).toBe('PE')
  })
})
