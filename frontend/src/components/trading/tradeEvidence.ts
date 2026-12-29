import type { OptionsResult, OptionsRun } from '@/api/optionsBacktest'

const outcomes = ['BUY', 'PARTIAL', 'EXIT', 'PLAN', 'SKIP', 'WAIT', 'SUBMITTED', 'BLOCKED'] as const
export type Outcome = (typeof outcomes)[number]
export type Evidence = {
  outcome: Outcome
  rule: string
  reason: string
  sizing: string
  when: string
  logged?: string
  checks?: number
  side?: string
  symbol?: string
  lots?: number
  units?: number
  price?: string
  trigger?: string
  reference?: string
}

const positive = (value: unknown) => Number.isSafeInteger(value) && Number(value) > 0
const unavailable = 'Lot calculation unavailable in this log'
const numeric = /^\d+(?:\.\d+)?$/

function decode(text: string, logged: string): Evidence | undefined {
  if (text.length > 8192) return
  try {
    const row = JSON.parse(text)
    if (!row || !outcomes.includes(row.outcome) ||
        ![row.rule, row.reason, row.sizing].every(v => typeof v === 'string' && v.trim()) ||
        ![row.when, row.symbol, row.side].every(v => v === undefined || typeof v === 'string') ||
        !['CE', 'PE', '', undefined].includes(row.side) ||
        (row.side && row.symbol && !row.symbol.endsWith(row.side)) ||
        ![row.price, row.reference, row.trigger].every(v => v === undefined || (typeof v === 'string' && numeric.test(v))) ||
        ![row.units, row.lots].every(v => v === undefined || positive(v))) return
    if (['BUY', 'PARTIAL', 'EXIT'].includes(row.outcome) && (!row.units || !row.symbol || !row.price)) return
    return { ...row, logged, when: row.when || logged }
  } catch {
    return
  }
}

// Older runs often have an explicit result but no record of the sizing calculation.
function historical(message: string, logged: string): Evidence[] {
  const base = { when: logged, logged, rule: 'Archived log', sizing: unavailable, reason: message }
  const hm = /^(\d{4}-\d\d-\d\d \d\d:\d\d) \| (BUY|SKIP|EXIT) \| (.+?) \| (NIFTY\w+(CE|PE)) \| (\d+) lots? \((\d+) units\) (?:unfilled )?at Rs([\d.]+) \| (.+)$/.exec(message)
  if (hm) {
    const [, when, outcome, rule, symbol, side, lots, units, price, reason] = hm
    const recorded = reason.split(' | ').find(part => /^\d+(?:\+\d+)? lots?, /.test(part))
    return [{ ...base, when, outcome: outcome as Outcome, rule, symbol, side, lots: +lots,
      units: +units, price, reason, sizing: recorded ?? (rule.includes('aligned acceleration') ? rule : unavailable) }]
  }
  const paper = /^PAPER (BUY|EXIT): (NIFTY\w+(CE|PE)), (\d+) units at Rs([\d.]+); candle (.+?) IST\./.exec(message)
  if (paper) return [{ ...base, outcome: paper[1] as Outcome, symbol: paper[2], side: paper[3],
    units: +paper[4], price: paper[5], when: paper[6], rule: 'Opening Pop' }]
  const fill = /^FILL CONFIRMED: (BUY|SELL) (NIFTY\w+(CE|PE)) \+\d+ units, total (\d+) at average Rs(\d+\.\d+)\./.exec(message)
  if (fill) return [{ ...base, outcome: fill[1] === 'BUY' ? 'BUY' : 'EXIT', symbol: fill[2],
    side: fill[3], units: +fill[4], price: fill[5], rule: 'Confirmed quantity' }]
  const order = /^OPENALGO ORDER ACCEPTED: BUY (\d+) (NIFTY\w+(CE|PE)),/.exec(message)
  if (order) return [{ ...base, outcome: 'SUBMITTED', units: +order[1], symbol: order[2], side: order[3] }]
  const plan = /^(?:Locked|Restored) entry size \| CE (\d+) lot\(s\) \| PE (\d+) lot\(s\)/.exec(message)
  if (plan) return ['CE', 'PE'].map((side, i) => ({ ...base, outcome: 'PLAN', side,
    lots: +plan[i + 1], rule: 'Opening size', sizing: 'Size recorded. Individual checks unavailable.' }))
  const skip = /^SKIP \d{4}-\d\d-\d\d:(CE|PE): /.exec(message) ?? /^No eligible (CE|PE) with /.exec(message)
  if (skip) return [{ ...base, outcome: 'SKIP', side: skip[1] }]
  if (/^(EXECUTION HALTED:|DATA CHECK FAILED:|Observation paused \||ORDER-CAPABLE CANDIDATE:|STARTUP READ NOT CONFIRMED:|EXECUTION STOPPED on )/.test(message))
    return [{ ...base, outcome: 'BLOCKED', rule: 'Session check' }]
  if (message.startsWith('AFTER-HOURS CHECK COMPLETE:'))
    return [{ ...base, outcome: 'SKIP', rule: 'After-hours check', sizing: 'No entry scheduled for this check' }]
  if (/^\d{4}-\d\d-\d\d 15:15 \| NO BUY \|/.test(message))
    return [{ ...base, outcome: 'SKIP', rule: 'Daily HM' }]
  const waiting = /^(?:WAITING FOR FUNDS|WAIT FOR RESET) \| (NIFTY\w+(CE|PE)) /.exec(message)
  if (waiting) return [{ ...base, outcome: 'WAIT', side: waiting[2], symbol: waiting[1] }]
  return []
}

function earlyPaper(line: string): Evidence | undefined {
  try {
    const e = JSON.parse(line)
    if (e.execution !== 'paper_replay' || e.mode !== 'read_only') return
    if (e.status === 'feed_unavailable') return { rule: 'Paper feed', outcome: 'BLOCKED',
      when: 'Time unavailable', reason: 'Market data unavailable. See original log.', sizing: unavailable }
    if (!['shadow_entry', 'shadow_exit'].includes(e.action) || !positive(e.quantity) ||
        !Number.isInteger(e.minute) || e.minute < 0 || e.minute >= 600 ||
        typeof e.session !== 'string' || typeof e.symbol !== 'string' || !/(CE|PE)$/.test(e.symbol) ||
        !numeric.test(String(e.price))) return
    const clock = new Date((555 + e.minute) * 60000).toISOString().slice(11,16)
    return { outcome: e.action === 'shadow_entry' ? 'BUY' : 'EXIT', rule: 'Opening Pop',
      symbol: e.symbol, side: e.symbol.slice(-2), when: e.session + ' ' + clock,
      price: String(e.price), units: e.quantity, sizing: unavailable,
      reference: numeric.test(String(e.reference)) ? String(e.reference) : undefined,
      reason: (e.delayed_bar ? 'Delayed paper reconstruction' : 'Paper replay') +
        (typeof e.reason === 'string' ? ' · ' + e.reason.replaceAll('_', ' ') : '') }
  } catch {
    return
  }
}

export function logEvidence(text: string) {
  const rows: Evidence[] = []
  const legacy: Evidence[] = []
  const ordinary: string[] = []
  const plans = new Map<string, Evidence>()
  const waits = new Map<string, Evidence>()
  let levels = ''
  let pending: Evidence | undefined
  for (const line of text.split(/\r?\n/)) {
    if (!rows.length && line.startsWith('{')) {
      const row = earlyPaper(line)
      if (row) legacy.push(row)
    }
    if (line.startsWith('FeedError: ')) legacy.push({ rule: 'Market data', outcome: 'BLOCKED',
      when: 'Time unavailable', reason: line, sizing: unavailable })
    const match = /^\[(\d\d:\d\d:\d\d) IST\] (?:PAPER \| )?(.*)$/.exec(line)
    if (match) {
      const [, time, message] = match
      if (message.startsWith('DECISION v1 ')) {
        const event = decode(message.slice('DECISION v1 '.length), time)
        if (event) {
          rows.push(event)
          continue
        }
      } else if (!rows.length) {
        if (message.startsWith('Selecting NIFTY references:')) pending = {
          when: time, outcome: 'WAIT', rule: 'Selection', reason: message + ' No later decision recorded.',
          sizing: unavailable }
        if (/^NIFTY (10:14 \| Close|[|] Incomplete index data)/.test(message)) levels = message
        for (const row of historical(message, time)) {
          if (row.side) {
            if (row.outcome === 'PLAN') {
              if (levels) row.sizing = (row.lots === 3 ? '1 base + 2 extra. ' : '1 base lot. ') + levels
              plans.set(row.side, row)
            }
            const plan = plans.get(row.side)
            if (plan && (row.outcome === 'WAIT' || row.outcome === 'SKIP')) {
              row.lots = plan.lots
              row.sizing = plan.sizing
            }
            const last = waits.get(row.side)
            if (row.outcome === 'WAIT') {
              row.reason = row.reason.replace(/ Next check around .*?eligible\./, '')
              if (last && (last.reason === row.reason || (last.symbol === row.symbol &&
                last.reason.startsWith('WAITING FOR FUNDS') && row.reason.startsWith('WAITING FOR FUNDS')))) {
                last.reason = row.reason
                last.checks = (last.checks ?? 1) + 1
                last.logged = time
                continue
              }
              waits.set(row.side, row)
            } else {
              if (row.outcome === 'SKIP' && last && message.includes('cutoff reached while waiting'))
                row.reason += ' Last check at ' + last.logged + ' · ' + last.reason
              waits.delete(row.side)
            }
          }
          legacy.push(row)
        }
      }
    }
    ordinary.push(line)
  }
  if (!legacy.length && pending) legacy.push(pending)
  return { rows: (rows.length ? rows : legacy).reverse(), legacy: !rows.length, ordinary: ordinary.join('\n') }
}

const ist = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit' })
const time = (stamp: number) => new Date((stamp + 19800) * 1000).toISOString().slice(0, 10) + ' ' + ist.format(stamp * 1000)
const value = (n?: number | null) => n == null ? undefined : String(n)
const noTrade = new Map<string, string>([
  ['insufficient_cash', 'Available cash did not cover the simulated entry and charges.'],
  ['no_signal', 'No eligible buy recorded during the monitored entry window.'],
  ['blocked_by_carried_position', 'An overnight position blocked the buy signal.'],
  ['selection_prices_missing', 'No usable selection prices recorded.'],
  ['weekly_expiry_missing', 'Weekly expiry unavailable.'],
  ['no_eligible_premium', 'No observed premium qualified for the configured band.'],
])

export function replayEvidence(run: OptionsRun, result: OptionsResult): Evidence[] {
  const rows: Evidence[] = []
  const assumptions = Array.isArray(result.assumptions) ? undefined : result.assumptions?.settings
  const lots = (assumptions as { lots?: number } | undefined)?.lots ?? run.settings?.lots
  const sizing = positive(lots) ? 'Fixed by the saved backtest settings' : 'Lot setting unavailable'
  const positions = new Map([...result.trades, ...result.open_positions].map(p => [p.id, p]))
  for (const s of result.selections) {
    const p = positions.get(s.date + '-' + s.side)
    const base = { rule: 'Options backtest', side: s.side, symbol: s.symbol ?? undefined,
      reference: value(s.reference_price), trigger: value(s.trigger_price), sizing,
      lots: positive(lots) ? lots : undefined }
    if (s.status === 'entered' && p && p.symbol === s.symbol && p.side === s.side) {
      rows.push({ ...base, outcome: 'BUY', when: time(p.entry_time), price: String(p.entry_price),
        units: p.quantity, reason: 'The script issued an eligible buy.' +
          (p.entry_fill ? ' Pre-slippage price ₹' + p.entry_fill.reference_price + ' · ' +
            p.entry_fill.basis.replaceAll('_', ' ') + '.' : '') +
          (s.trigger_price == null ? '' : ' First recorded trigger ₹' + s.trigger_price + '.'),
        sizing: sizing + (lots && Number.isInteger(p.quantity / lots) ? ' · ' + (p.quantity / lots) + ' units per lot' : '') })
    } else {
      const high = s.highest_entry_window_open
      rows.push({ ...base, when: s.date, outcome: ['no_signal', 'no_eligible_premium'].includes(s.status) ? 'SKIP' : 'BLOCKED',
        reason: (noTrade.get(s.status) ?? (s.status === 'entered' ? 'Entry recorded, matching fill details unavailable.' : s.status.replaceAll('_', ' '))) +
          (high == null ? '' : ' Highest observed entry-window open ₹' + high + '.') })
    }
  }
  for (const t of result.trades) {
    rows.push({ outcome: 'EXIT', when: time(t.exit_time), rule: 'Options backtest',
      reason: t.exit_reason.replaceAll('_', ' '), sizing: 'Closed the simulated position', units: t.quantity,
      symbol: t.symbol, side: t.side, lots: positive(lots) ? lots : undefined, price: String(t.exit_price) })
  }
  return rows.reverse().sort((a, b) => b.when.localeCompare(a.when))
}
