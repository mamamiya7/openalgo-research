import { TradeDecisions } from '@/components/trading/TradeDecisions'
import { logEvidence } from '@/components/trading/tradeEvidence'
import { type ReactNode, useEffect, useMemo, useState } from 'react'
import { useMarketData } from '@/hooks/useMarketData'

export function isBtstStrategy(id?: string) {
  return /^(nifty_btst_(1015|1515|cam_plus2|hm_213)|nifty_opening_pop(_live)?)_\d+$/.test(id ?? '')
}

const istDay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' })
const istTime = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', timeStyle: 'medium' })
export function isTodayRun(name: string, now = Date.now()) {
  return /_(\d{8})_\d{6}_IST\.log$/.exec(name)?.[1] === istDay.format(now).replaceAll('-', '')
}
const waiting = 'Selection ready. Waiting for 10:15 IST. Earlier highs do not count. Each side needs a price below its trigger before a fresh breakout.'

type Leg = { symbol: string; candle?: string; open?: number; trigger?: number; needed?: number }
type Check = {
  kind: 'check' | 'selection'
  time: string
  legs: Leg[]
  cash?: number | null
  cutoff?: string
  retry?: string
  broker?: string
  count: number
}
type Event = Check | { kind: 'message'; time: string; text: string; repeats?: number }
const candle =
  /^(CE|PE) (NIFTY\w+\1): latest completed candle (\d\d:\d\d) IST, OPEN Rs([\d.]+)\. Trigger and maximum entry both Rs([\d.]+)\.$/
const funds =
  /^WAITING FOR FUNDS \| (NIFTY\w+(?:CE|PE)) needs Rs([\d,]+\.\d\d) including fees\. Usable cash (?:Rs([\d,]+\.\d\d)|unconfirmed)\. No order sent\. Next check around ([\d:]+) IST if still eligible\. Current cutoff ([\d:]+)\.$/
const selection = /^(CE|PE) (NIFTY\w+\1) Rs([\d.]+) at (09:20), trigger Rs([\d.]+)$/
const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const modeled = new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', minimumFractionDigits: 3, maximumFractionDigits: 3,
})
const amount = (value?: number) => (value === undefined ? '—' : money.format(value))
const numeric = (value: string) => Number(value.replaceAll(',', ''))
const seconds = (time: string) => time.split(':').reduce((sum, part) => sum * 60 + Number(part), 0)

// Paper emits one result per side, then a completion record. Never mix two
// batches or infer a selection from a position, preview or candle update.
const paperPick = /^Selected (CALL|PUT) \((CE|PE)\): (NIFTY\d{2}[A-Z]{3}\d{2}\d{4,6}\2) \| 09:20 premium Rs(\d+\.\d{2}) \| trigger Rs(\d+\.\d{3}) \| maximum modeled fill Rs(\d+\.\d{3}) \| expiry (\d{4}-\d\d-\d\d)\. (Ready before 09:23\.|LATE selection: earlier signals are reconstruction only\.)$/
const paperSkip = /^No eligible (CE|PE) with a positive-volume 09:20 candle in Rs50-Rs75\. That side will not trade\.$/
const paperDone = /^Selection complete: \d+ contracts accounted for; \d+ had no usable history when checked\. /

function paperSelection(entries: Event[]): Check | undefined {
  const index = entries.findIndex(e => e.kind === 'message' &&
    /^(Selected (CALL|PUT)|No eligible (CE|PE)|Selection complete:|=== Strategy Started)/.test(e.text))
  const end = entries[index]
  if (index < 0 || end?.kind !== 'message' || !end.time || !paperDone.test(end.text)) return
  const sides = new Set<string>()
  const legs: Leg[] = []
  for (const item of entries.slice(index + 1, index + 3)) {
    if (item.kind !== 'message' || !item.time) return
    const pick = paperPick.exec(item.text)
    const side = pick?.[2] ?? paperSkip.exec(item.text)?.[1]
    if (!side || sides.has(side)) return
    sides.add(side)
    if (!pick) continue
    if ((side === 'CE') !== (pick[1] === 'CALL')) return
    legs.push({ symbol: pick[3], open: Number(pick[4]), trigger: Number(pick[5]), candle: '09:20' })
  }
  if (sides.size !== 2 || !legs.length) return
  legs.sort((a, b) => a.symbol.slice(-2).localeCompare(b.symbol.slice(-2)))
  return { kind: 'selection', count: 1, legs, time: end.time }
}

// Parse only complete, known messages. An intervening order, error or unknown line
// closes the current check so a previous cash balance can never cross that event.
export function parseBtstLog(value: string) {
  const events: Event[] = []
  let check: Check | undefined
  function flush() {
    if (!check) return
    check.legs.sort((a, b) => a.symbol.slice(-2).localeCompare(b.symbol.slice(-2)))
    const prev = events.at(-1)
    if (
      prev?.kind === 'check' &&
      prev.cash === check.cash &&
      prev.cutoff === check.cutoff &&
      JSON.stringify(prev.legs) === JSON.stringify(check.legs)
    ) {
      check.count += prev.count
      check.broker ??= prev.broker
      events.pop()
    }
    events.push(check)
    check = undefined
  }
  for (const line of value.split(/\r?\n/)) {
    if (!line.trim()) continue
    const match = /^\[(\d\d:\d\d:\d\d) IST\] (.*)$/.exec(line)
    const time = match?.[1] ?? ''
    const text = match?.[2] ?? line
    const quote = candle.exec(text)
    const wait = funds.exec(text)
    const symbol = quote?.[2] ?? wait?.[1]
    if (time && symbol) {
      const cash = wait ? (wait[3] ? numeric(wait[3]) : null) : undefined
      const existing = check?.legs.find((leg) => leg.symbol === symbol)
      if (
        check &&
        (Math.abs(seconds(time) - seconds(check.time)) > 3 ||
          (quote && (existing || check.cash !== undefined)) ||
          (wait &&
            (existing?.needed !== undefined ||
              (check.cash !== undefined &&
                (check.cash !== cash || check.cutoff !== wait[5] || check.retry !== wait[4])))))
      )
        flush()
      check ??= { kind: 'check', time, legs: [], count: 1 }
      check.time = time
      let leg = check.legs.find((row) => row.symbol === symbol)
      if (!leg) {
        leg = { symbol }
        check.legs.push(leg)
      }
      if (quote) {
        leg.candle = quote[3]
        leg.open = Number(quote[4])
        leg.trigger = Number(quote[5])
      }
      if (wait) {
        leg.needed = numeric(wait[2])
        check.cash = cash
        check.retry = wait[4]
        check.cutoff = wait[5]
      }
      continue
    }
    flush()
    const last = events.at(-1)
    if (time && text === waiting && last?.kind === 'message' && last.text === waiting) {
      last.time = time
      last.repeats = (last.repeats ?? 1) + 1
      continue
    }
    if (
      time &&
      last?.kind === 'check' &&
      text === 'Broker check complete. No active strategy orders or holdings.'
    ) {
      last.broker = time
      continue
    }
    const prefix = 'Verified live reference selection: '
    if (time && text.startsWith(prefix)) {
      const legs = text
        .slice(prefix.length)
        .split(' | ')
        .map((part) => selection.exec(part))
      if (legs.every((row) => row !== null)) {
        events.push({
          kind: 'selection',
          time,
          count: 1,
          legs: legs
            .map((row) => ({
              symbol: row[2],
              open: Number(row[3]),
              candle: row[4],
              trigger: Number(row[5]),
            }))
            .sort((a, b) => a.symbol.slice(-2).localeCompare(b.symbol.slice(-2))),
        })
        continue
      }
    }
    events.push({ kind: 'message', time, text })
  }
  flush()
  return events.reverse()
}

// Read only the selected pair. OpenAlgo owns reconnects and subscriptions.
function PriceBoard({ legs, paused, paper }: { legs: Leg[]; paused: boolean; paper: boolean }) {
  const [now, setNow] = useState(Date.now)
  const [visible, setVisible] = useState(() => !document.hidden)
  useEffect(() => {
    const update = () => setVisible(!document.hidden)
    document.addEventListener('visibilitychange', update)
    return () => document.removeEventListener('visibilitychange', update)
  }, [])
  const enabled = !paused && visible
  useEffect(() => {
    if (!enabled) return
    const clock = setInterval(() => setNow(Date.now()), 2000)
    return () => clearInterval(clock)
  }, [enabled])
  const feed = useMarketData({
    symbols: legs.map(({ symbol }) => ({ symbol, exchange: 'NFO' })),
    mode: 'LTP',
    enabled,
  })
  const stopped = !enabled || feed.isPaused
  const stamp = Math.max(now, Date.now())
  return (
    <section aria-label="NIFTY option prices" className="rounded-lg border" style={{ marginBottom: 14, overflow: 'hidden', fontVariantNumeric: 'tabular-nums' }}>
      <div className="flex flex-wrap items-center justify-between gap-2" style={{ padding: '10px 14px', background: 'var(--muted)' }}>
        <strong className="text-sm">{paper ? 'Paper · Selected options' : 'Selected options'}</strong>
        <span className="text-xs text-muted-foreground">
          {stopped ? 'Quotes paused' : feed.isFallbackMode ? 'Quote snapshots' : feed.isAuthenticated ? 'OpenAlgo quotes' : 'Connecting to quotes'} · IST
        </span>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table className="text-sm" style={{ width: '100%', textAlign: 'right', whiteSpace: 'nowrap', borderCollapse: 'separate', borderSpacing: '14px 9px' }}>
          <thead className="text-xs text-muted-foreground">
            <tr>
              <th style={{ textAlign: 'left' }}>Contract</th>
              <th>09:20 reference</th>
              <th>{paper ? 'Paper trigger' : 'Trigger'}</th>
              <th>Last price</th>
              <th>Vs trigger</th>
              <th>Received</th>
            </tr>
          </thead>
          <tbody>
            {legs.map(leg => {
              const ce = leg.symbol.endsWith('CE')
              const quote = feed.data.get('NFO:' + leg.symbol)
              const received = quote?.lastUpdate
              const value = quote?.data.ltp
              const valid = typeof value === 'number' && Number.isFinite(value) && value > 0
              const current = feed.isFallbackMode ? quote?.updateSource === 'rest' :
                feed.isConnected && feed.isAuthenticated && quote?.updateSource === 'websocket' &&
                quote.connectionEpoch === feed.connectionEpoch
              const fresh = !stopped && current && received && received <= stamp &&
                stamp - received <= (feed.isFallbackMode ? 45000 : 15000)
              const price = fresh && valid ? value : undefined
              const scale = paper ? 1000 : 100
              const delta = price !== undefined && leg.trigger !== undefined
                ? Math.round(price * scale) - Math.round(leg.trigger * scale) : undefined
              const formatter = paper ? modeled : money
              return (
                <tr key={leg.symbol}>
                  <th scope="row" style={{ textAlign: 'left' }} title={leg.symbol}>
                    <span className="rounded text-xs" style={{ display: 'inline-block', minWidth: 52, textAlign: 'center', padding: '3px 6px', background: ce ? 'rgba(56,189,248,0.2)' : 'rgba(168,85,247,0.2)' }}>
                      {ce ? 'Call CE' : 'Put PE'}
                    </span>{' '}
                    {leg.symbol.slice(12, -2)}
                    <span className="text-xs text-muted-foreground"> · {leg.symbol.slice(5, 7)} {leg.symbol.slice(7, 10)} {leg.symbol.slice(10, 12)}</span>
                  </th>
                  <td>{amount(leg.open)}</td>
                  <td>{leg.trigger === undefined ? '—' : formatter.format(leg.trigger)}</td>
                  <td style={{ fontWeight: 700, fontSize: 16 }}>{amount(price)}</td>
                  <td className={delta && delta > 0 ? 'font-semibold' : 'text-muted-foreground'}>
                    {delta === undefined ? '—' : delta === 0 ? 'At trigger' :
                      formatter.format(Math.abs(delta) / scale) + (delta > 0 ? ' above' : ' below')}
                  </td>
                  <td className="text-xs text-muted-foreground">
                    {stopped ? 'Paused' : !received || !valid ? 'Waiting' :
                      (fresh ? '' : 'Stale · ') + istTime.format(received)}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <div className="text-xs text-muted-foreground" style={{ padding: '0 14px 10px' }}>
        {paper
          ? 'Market prices are for comparison. Paper trades use completed candles. No orders are sent.'
          : 'Last traded prices are for comparison. Check the log below for order and fill confirmations.'}
      </div>
    </section>
  )
}

function CheckDetails({ entry, latest, paper = false }: { entry: Check; latest: boolean; paper?: boolean }) {
  const waiting = entry.cash !== undefined
  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <strong>
          {entry.kind === 'selection'
            ? paper ? 'Paper selection' : 'Contracts selected'
            : waiting
              ? 'Waiting for funds'
              : 'Candle update'}
        </strong>
        {waiting && (
          <span>
            {entry.cash === null ? 'Cash unconfirmed' : 'Available ' + amount(entry.cash)} · No
            order sent for{' '}
            {entry.legs
              .filter((leg) => leg.needed !== undefined)
              .map((leg) => leg.symbol.slice(-2))
              .join(' or ')}
          </span>
        )}
        {entry.count > 1 && (
          <span className="text-xs text-muted-foreground">· {entry.count} checks</span>
        )}
      </div>
      <div style={{ overflowX: 'auto', margin: '6px 0' }}>
        <table
          className="text-sm"
          style={{
            width: '100%',
            whiteSpace: 'nowrap',
            textAlign: 'right',
            borderSpacing: '10px 3px',
            borderCollapse: 'separate',
          }}
        >
          <thead className="text-muted-foreground text-xs">
            <tr>
              <th style={{ textAlign: 'left' }}>Contract</th>
              <th>{entry.kind === 'selection' ? 'Reference' : 'Candle open'}</th>
              <th>Trigger</th>
              {waiting && (
                <>
                  <th>Needed incl. fees</th>
                  <th>Short by</th>
                </>
              )}
            </tr>
          </thead>
          <tbody>
            {entry.legs.map((leg) => (
              <tr key={leg.symbol}>
                <th scope="row" style={{ textAlign: 'left' }} title={leg.symbol}>
                  <span
                    className="rounded text-xs"
                    style={{
                      padding: '2px 5px',
                      background: leg.symbol.endsWith('CE')
                        ? 'rgba(56,189,248,0.2)'
                        : 'rgba(168,85,247,0.2)',
                    }}
                  >
                    {leg.symbol.slice(-2)}
                  </span>{' '}
                  {leg.symbol
                    .slice(0, -2)
                    .replace(/^NIFTY(\d\d)([A-Z]{3})(\d\d)(\d+)$/, 'NIFTY $4 · $1 $2 $3')}
                </th>
                <td>
                  <span className="text-muted-foreground text-xs">{leg.candle}</span>{' '}
                  {amount(leg.open)}
                </td>
                <td>{paper && leg.trigger !== undefined ? modeled.format(leg.trigger) : amount(leg.trigger)}</td>
                {waiting && (
                  <>
                    <td>{amount(leg.needed)}</td>
                    <td className="font-semibold">
                      {entry.cash != null && leg.needed !== undefined
                        ? amount(Math.max(0, leg.needed - entry.cash))
                        : '—'}
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {waiting && (
        <div className="text-xs text-muted-foreground">
          {latest && <>Retry planned around {entry.retry} if eligible · </>}Cutoff {entry.cutoff}
        </div>
      )}
      {entry.broker && (
        <div className="text-xs text-muted-foreground">
          {entry.broker} · Broker reported no active strategy orders or holdings.
        </div>
      )}
    </>
  )
}

function Message({ text, repeats }: { text: string; repeats?: number }) {
  const pick = paperPick.exec(text)
  if (pick) return (
    <>
      <strong>Paper {pick[1].toLowerCase()} · {pick[3]}</strong>
      <div>09:20 reference ₹{pick[4]} · Trigger ₹{pick[5]} · Maximum modeled fill ₹{pick[6]}</div>
      <span className="text-xs text-muted-foreground">Expiry {pick[7]} · {pick[8]}</span>
    </>
  )
  const paperBar = /^(CALL|PUT) \((CE|PE)\) (NIFTY\w+\2): latest completed candle (.+?) IST, OPEN premium Rs([\d.]+); trigger Rs([\d.]+) \(Rs([\d.]+) (above|below) trigger\)\. (.+) Paper only; this is a candle price, not live LTP\.$/.exec(text)
  if (paperBar) return (
    <>
      <strong>{paperBar[2]} · {paperBar[3]} · Candle open ₹{paperBar[5]}</strong>
      <div>{paperBar[4]} IST · {Number(paperBar[7]) === 0 ? 'At trigger' : '₹' + paperBar[7] + ' ' + paperBar[8]} · Trigger ₹{paperBar[6]}</div>
      <div className={paperBar[9].startsWith('STALE') ? 'text-destructive' : 'text-muted-foreground'}>{paperBar[9]}</div>
    </>
  )
  if (text === 'Paper observer is running: watching completed candles for the agreed trigger and stop rules. No broker orders.')
    return <strong>Paper only · Watching completed candles for entries and stops</strong>
  if (text === waiting)
    return (
      <>
        <strong>Waiting for 10:15</strong>
        {repeats && <span className="text-muted-foreground"> · {repeats} checks</span>}
        <div>From 10:15, each option must trade below its trigger and then break above it. Earlier highs are ignored.</div>
      </>
    )
  const range = /^NIFTY \| Seven previous first hours checked\. Average range ([\d.]+) points\. Waiting for the completed 10:14 candle\.$/.exec(text)
  if (range) return <><strong>NIFTY sizing check</strong> · The last seven opening hours averaged {range[1]} points. Waiting for the 10:14 candle to close.</>
  const lots = /^(.+) entry size \| CE ([13]) lot\(s\) \| PE ([13]) lot\(s\)\. Only a fresh option breakout can fill\. 15:15 can add one lot to a fully protected position\.$/.exec(text)
  if (lots) return <><strong>{lots[1]} entry size</strong> · Call {lots[2]} {lots[2] === '1' ? 'lot' : 'lots'} · Put {lots[3]} {lots[3] === '1' ? 'lot' : 'lots'}
    <div>Requires a fresh breakout. At 15:15 one more lot is possible if fully protected.</div></>
  const progress =
    /^09:20 candles verified (\d+\/\d+)\. (\d+) qualify at Rs50-75\. No fresh entry before ([\d:]+) IST\.$/.exec(
      text,
    )
  if (progress)
    return (
      <>
        Checked {progress[1]} candles at 09:20 · {progress[2]} in ₹50–₹75 · Entry from {progress[3]}
      </>
    )
  const attention = /\b(error|halted|rejected|failed|blocked|warning|traceback|skip)\b/i.test(text)
  const order =
    /^(PAPER BUY|PAPER EXIT|MANUAL REVIEW ONLY|OPENALGO ORDER ACCEPTED|FYERS order book|STOP ACTIVE|FILL CONFIRMED|BROKER PROTECTION)(?:[:| ]+)(.*)$/.exec(
      text,
    )
  if (order)
    return (
      <span className={attention ? 'text-destructive' : undefined}>
        <strong>{order[1]}</strong> · {order[2]}
      </span>
    )
  return <span className={attention ? 'text-destructive font-medium' : undefined}>{text}</span>
}

export function BtstLogView({
  value,
  children,
  saved = false,
  paper = false,
  paused = false,
  failed = false,
}: {
  value: string
  children: ReactNode
  saved?: boolean
  paper?: boolean
  paused?: boolean
  failed?: boolean
}) {
  const [raw, setRaw] = useState(false)
  const [limit, setLimit] = useState(50)
  const evidence = useMemo(() => logEvidence(value), [value])
  const entries = useMemo(() => parseBtstLog(evidence.ordinary), [evidence.ordinary])
  const latest = paper ? paperSelection(entries) : entries.find(entry => entry.kind === 'selection' ||
    (entry.kind === 'message' && entry.text.startsWith('Verified live reference selection:')))
  const selected = latest?.kind === 'selection' ? latest.legs : []
  const showBoard = !saved && selected.length > 0 && selected.length <= 2 &&
    new Set(selected.map(leg => leg.symbol.slice(-2))).size === selected.length &&
    selected.every(leg => /^NIFTY\d{2}[A-Z]{3}\d{2}\d{4,6}(CE|PE)$/.test(leg.symbol) &&
      Number.isFinite(leg.open) && Number.isFinite(leg.trigger) && (leg.trigger ?? 0) > 0)
  return (
    <>
      <div className="flex items-center justify-between gap-2 text-xs" style={{ marginBottom: 8 }}>
        <span className="text-muted-foreground">
          {saved && <strong>Saved run · </strong>}
          {raw ? 'Original log' : 'Latest first · IST'} · Copy and download use the original log
        </span>
        <button
          type="button"
          className="border rounded-md px-3 py-1 font-medium hover:bg-muted"
          onClick={() => setRaw(!raw)}
        >
          {raw ? 'Readable view' : 'Original log'}
        </button>
      </div>
      {failed && <p className="text-destructive text-sm">Could not refresh the log. Showing the last successful read.</p>}
      {!raw && <TradeDecisions rows={evidence.rows} legacy={evidence.legacy} mode={paper ? 'Paper' : 'Live'} />}
      {!raw && showBoard && (
        <PriceBoard key={selected.map(leg => leg.symbol).join(',')} legs={selected} paused={paused} paper={paper} />
      )}
      {!raw && saved && paper && latest?.kind === 'selection' && (
        <div className="rounded-lg border p-3" style={{ marginBottom: 14 }}>
          <CheckDetails entry={latest} latest={false} paper />
        </div>
      )}
      {raw ? (
        children
      ) : (
        <div
          className="border rounded-lg text-sm"
          style={{
            maxHeight: 500,
            overflow: 'auto',
            fontVariantNumeric: 'tabular-nums',
            overflowWrap: 'anywhere',
          }}
        >
          {entries.slice(0, limit).map((entry, index) => (
            <div
              key={entries.length - index}
              className="border-b"
              style={{ padding: '12px 14px', background: index === 0 ? 'var(--muted)' : undefined }}
            >
              <div
                className="text-xs text-muted-foreground"
                style={{ marginBottom: 4, fontWeight: 600 }}
              >
                {entry.time}
              </div>
              {entry.kind === 'message' ? (
                <Message text={entry.text} repeats={entry.repeats} />
              ) : showBoard && entry === latest ? (
                <strong>09:20 reference prices and triggers verified</strong>
              ) : (
                <CheckDetails entry={entry} latest={!saved && index === 0} />
              )}
            </div>
          ))}
          {entries.length > limit && (
            <button
              type="button"
              className="w-full p-3 hover:bg-muted"
              onClick={() => setLimit((current) => current + 50)}
            >
              Show older updates ({entries.length - limit} remaining)
            </button>
          )}
        </div>
      )}
    </>
  )
}
