import { ChartNoAxesCombined, LoaderCircle, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import {
  modeNames,
  type Overview,
  type SearchMode,
  type VisualRun,
  visualResearch,
} from '@/api/visualResearch'
import { PatternInput, type PatternQuery } from '@/components/research/visual/PatternInput'
import { PatternReport, Trace } from '@/components/research/visual/PatternReport'
import { screenshotRules } from '@/components/research/visual/shape'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useRememberPattern } from '@/hooks/useResearchRecents'

const control = 'w-full rounded-md border h-9 px-2 bg-background text-sm font-normal'
const field = 'min-w-0 space-y-1 text-sm font-medium'
const errorMessage = (e: unknown) =>
  e instanceof Error ? e.message : 'Could not finish the search.'

const savedMode = (run: VisualRun) =>
  run.query.mode ??
  run.results.mode ??
  (run.query.pattern === 'inverse-head-shoulders' ? 'candle' : 'line')

function rememberStudy(id: string) {
  const url = new URL(window.location.href)
  if (!url.searchParams.has('editW')) return
  url.searchParams.set('editW', id)
  window.history.replaceState(window.history.state, '', url)
}

export default function VisualPatterns() {
  const [data, setData] = useState<Overview | null>(null)
  const [error, setError] = useState('')
  const [pattern, change] = useState<PatternQuery | null>(null)
  const [mode, setMode] = useState<SearchMode>('compare')
  const [symbol, choose] = useState(0)
  const [first, from] = useState('')
  const [last, to] = useState('')
  const [interval, bar] = useState(9)
  const [horizon, follow] = useState(6)
  const [width, resize] = useState(16)
  const [cut, score] = useState(80)
  const [structCut, quality] = useState(0)
  const [run, display] = useState<VisualRun | null>(null)
  useRememberPattern(run)
  // Only opening a saved search replaces the editor. Running a search retains
  // the original browser-local image, corrected points and undo history.
  const [source, setSource] = useState<{ revision: number; query: VisualRun['query'] } | null>(null)
  const [busy, wait] = useState(false)
  const [editId] = useState(() => new URLSearchParams(window.location.search).get('editW'))
  const structural = pattern?.pattern === 'inverse-head-shoulders'
  const minimum =
    pattern?.pattern === 'double-bottom'
      ? 5
      : (screenshotRules[pattern?.pattern ?? '']?.minimum ?? 4)
  const threshold = structural ? structCut : cut
  const instrument = data?.series[symbol]
  function restore(saved: VisualRun, overview: Overview) {
    const q = saved.query
    change(null)
    setSource((prior) => ({ revision: (prior?.revision ?? 0) + 1, query: q }))
    choose(overview.series.findIndex((s) => s.exchange === q.exchange && s.symbol === q.symbol))
    from(q.first)
    to(q.last)
    bar(q.interval)
    follow(q.horizon)
    resize(q.window)
    setMode(savedMode(saved))
    if (q.pattern === 'inverse-head-shoulders') quality(q.threshold)
    else score(q.threshold)
    display(saved)
  }
  const changed =
    run &&
    (!pattern ||
      instrument?.symbol !== run.query.symbol ||
      instrument?.exchange !== run.query.exchange ||
      first !== run.query.first ||
      last !== run.query.last ||
      interval !== run.query.interval ||
      horizon !== run.query.horizon ||
      (!structural && width !== run.query.window) ||
      threshold !== run.query.threshold ||
      mode !== savedMode(run) ||
      pattern.pattern !== run.query.pattern ||
      pattern.w_filter?.angle_tolerance !== run.query.w_filter?.angle_tolerance ||
      pattern.w_filter?.min_depth !== run.query.w_filter?.min_depth ||
      JSON.stringify(pattern.shape) !== JSON.stringify(run.query.shape))
  // react-doctor-disable-next-line react-doctor/no-set-state-after-await-in-effect -- cleanup aborts c, and restore, wait and setError all check c.signal.aborted after the request.
  useEffect(() => {
    const c = new AbortController()
    visualResearch
      .overview(c.signal)
      .then(async (d) => {
        if (c.signal.aborted) return
        setData(d)
        const i = Math.max(
          0,
          d.series.findIndex(
            (z) => z.exchange === 'NSE_INDEX' && ['NIFTY', 'NIFTY50'].includes(z.symbol)
          )
        )
        choose(i)
        from(d.series[i]?.first || '')
        to(d.series[i]?.last || '')
        if (editId && /^[a-f0-9]{32}$/.test(editId)) {
          wait(true)
          try {
            const saved = await visualResearch.reopen(editId)
            if (!c.signal.aborted) restore(saved, d)
          } finally {
            if (!c.signal.aborted) wait(false)
          }
        }
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(errorMessage(e))
      })
    return () => c.abort()
  }, [editId])
  async function open(id?: string) {
    if (!data || busy) return
    wait(true)
    setError('')
    try {
      if (id) {
        restore(await visualResearch.reopen(id), data)
        rememberStudy(id)
        return
      }
      if (!pattern || !instrument) return
      const query = {
        ...instrument,
        ...pattern,
        first,
        last,
        window: width,
        mode,
        threshold,
        interval,
        horizon,
      }
      const found = await visualResearch.search(query)
      setData({
        ...data,
        recent: [
          { id: found.id, label: found.label, created_at: found.created_at },
          ...data.recent,
        ].slice(0, 50),
      })
      display(found)
      rememberStudy(found.id)
      if (window.matchMedia?.('(max-width: 1023px)').matches)
        document.getElementById('pattern-results')?.scrollIntoView()
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      wait(false)
    }
  }
  const invalid = (structural ? 13 : width) + horizon > Math.floor(375 / interval)
  return (
    <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Visual patterns</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Find a chart shape in saved candles and replay what happened next.
          </p>
        </div>
        {data && data.recent.length > 0 && (
          <select
            className={control + ' max-w-xs'}
            aria-label="Saved searches"
            value={run?.id ?? ''}
            disabled={busy}
            onChange={(e) => void open(e.target.value)}
          >
            <option value="" disabled>
              Saved searches
            </option>
            {data.recent.map((x) => (
              <option key={x.id} value={x.id} title={x.label}>
                {new Date(x.created_at * 1000).toLocaleString('en-IN', {
                  day: 'numeric',
                  month: 'short',
                  hour: '2-digit',
                  minute: '2-digit',
                  second: '2-digit',
                  hour12: false,
                })}{' '}
                · {x.label.replace('W · Double bottom · Chart screenshot', 'W')}
              </option>
            ))}
          </select>
        )}
      </header>
      {error && (
        <p
          role="alert"
          className="rounded-lg border border-destructive/50 p-3 text-sm text-destructive"
        >
          {error}
        </p>
      )}
      <div className="grid gap-5 items-start lg:grid-cols-[385px_minmax(0,1fr)]">
        <form
          className="min-w-0 rounded-xl border bg-card p-4"
          onSubmit={(e) => {
            e.preventDefault()
            void open()
          }}
        >
          <fieldset disabled={busy} className="space-y-3 min-w-0">
            <PatternInput
              key={source?.revision ?? 'new'}
              initial={source?.query}
              onChange={change}
            />
            <details
              className="space-y-3 rounded-lg border p-3 text-sm"
              open={invalid || !instrument}
            >
              <summary className="cursor-pointer text-sm font-medium">
                Backtest settings
                <span className="block text-xs text-muted-foreground font-normal mt-1">
                  {instrument?.symbol} · {interval} min · {modeNames[mode]}
                  {!structural && ' · ' + width + ' candles'}
                </span>
              </summary>
              <div className="space-y-2 border-t pt-3">
                <label className="block text-sm font-medium" htmlFor="recognition">
                  Recognition mode
                </label>
                <select
                  id="recognition"
                  className={control}
                  value={mode}
                  onChange={(e) => setMode(e.target.value as SearchMode)}
                >
                  {(['compare', 'line', 'candle', 'hybrid'] as const).map((key) => (
                    <option key={key} value={key}>
                      {modeNames[key]}
                    </option>
                  ))}
                </select>
                <details className="text-xs text-muted-foreground space-y-1">
                  <summary className="cursor-pointer">How the methods differ</summary>
                  {(mode === 'compare' || mode === 'line') && (
                    <p>
                      <b>Line</b> follows closing prices only.
                    </p>
                  )}
                  {(mode === 'compare' || mode === 'candle') && (
                    <p>
                      <b>Candlestick</b>{' '}
                      {structural
                        ? 'uses wick highs and lows for the shoulders and neckline, then checks the closing breakout.'
                        : 'compares historical opens, highs, lows and closes with the envelope implied by your trace.'}
                    </p>
                  )}
                  {(mode === 'compare' || mode === 'hybrid') && (
                    <p>
                      <b>Hybrid</b> requires a line match and a final candle closing beyond the
                      previous high or low in the direction of the last move, with a matching body
                      and a close in that half of its range.
                    </p>
                  )}
                </details>
              </div>
              <div className="border-t pt-3 space-y-3">
                {!data && !error && <p>Checking coverage…</p>}
                {data && !instrument && !data.series.length && (
                  <output className="block text-sm">
                    No local minute data yet. Import an NSE or BSE index or stock in Historify, then
                    reload this page.
                  </output>
                )}
                {!!data?.series.length && (
                  <>
                    <label className="block text-sm">
                      Instrument
                      <select
                        className={control}
                        value={symbol}
                        onChange={(e) => {
                          const i = Number(e.target.value)
                          choose(i)
                          from(data.series[i].first)
                          to(data.series[i].last)
                        }}
                      >
                        {!instrument && (
                          <option disabled value={-1}>
                            Choose an available instrument
                          </option>
                        )}
                        {data.series.map((s, i) => (
                          <option key={s.exchange + ':' + s.symbol} value={i}>
                            {s.symbol} · {s.exchange}
                          </option>
                        ))}
                      </select>
                    </label>
                    <div className="grid grid-cols-2 gap-2">
                      <label className={field}>
                        From
                        <Input
                          required
                          className="min-w-0 text-xs"
                          type="date"
                          value={first}
                          onChange={(e) => from(e.target.value)}
                          min={instrument?.first}
                          max={last}
                        />
                      </label>
                      <label className={field}>
                        Through
                        <Input
                          required
                          className="min-w-0 text-xs"
                          type="date"
                          value={last}
                          onChange={(e) => to(e.target.value)}
                          min={first}
                          max={instrument?.last}
                        />
                      </label>
                    </div>
                  </>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <label className={field}>
                    Candle interval
                    <select
                      className={control}
                      value={interval}
                      onChange={(e) => bar(Number(e.target.value))}
                    >
                      {[1, 2, 3, 5, 9, 10, 12, 15, 30, 60].map((n) => (
                        <option key={n} value={n}>
                          {n} min
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className={field}>
                    Follow for (bars)
                    <Input
                      type="number"
                      required
                      min={1}
                      max={120}
                      value={horizon || ''}
                      onChange={(e) => follow(Number(e.target.value))}
                    />
                  </label>
                </div>
                {!structural && (
                  <label className="block text-sm font-medium">
                    Candles in the shape
                    <Input
                      required
                      type="number"
                      min={minimum}
                      max={180}
                      value={width || ''}
                      onChange={(e) => resize(Number(e.target.value))}
                    />
                  </label>
                )}
                <label className="block text-sm font-medium mt-2">
                  Minimum similarity · {threshold}/100
                  <input
                    className="block w-full mt-2 accent-teal-600"
                    type="range"
                    min={structural ? 0 : 50}
                    max="100"
                    value={threshold}
                    onChange={(e) => (structural ? quality : score)(Number(e.target.value))}
                  />
                </label>
                <p className="text-xs text-muted-foreground">
                  {structural
                    ? 'Three troughs and a close above the neckline are required. Raise the score to favour symmetry.'
                    : 'The score measures how closely the rescaled window fits your shape. Lower it for more matches.'}{' '}
                  Similarity is not a win probability.
                </p>
                {invalid && (
                  <p role="alert" className="text-sm text-destructive">
                    Use a shorter interval or fewer candles. Both windows must fit one session.
                  </p>
                )}
              </div>
            </details>
            <Button
              type="submit"
              className="w-full"
              disabled={!instrument || !pattern || busy || invalid}
            >
              {busy ? (
                <>
                  <LoaderCircle className="animate-spin" />
                  Working…
                </>
              ) : (
                <>
                  <Search />
                  Run backtest · {interval * horizon} min ahead
                </>
              )}
            </Button>
            <p className="text-xs text-muted-foreground">Each run saves a separate result.</p>
          </fieldset>
        </form>
        <div id="pattern-results" className="min-w-0 space-y-4">
          {changed && (
            <output className="block rounded-lg border p-3 text-sm bg-muted">
              These are the previous results. Run the backtest to include your changes.
            </output>
          )}
          {run ? (
            <PatternReport key={run.id} run={run} />
          ) : pattern?.pattern.startsWith('screenshot') ? (
            <section className="rounded-xl border bg-card p-6 space-y-3">
              <h2 className="font-semibold">Historical matches</h2>
              <p className="text-sm text-muted-foreground">
                Run the backtest to see matching charts and what happened over the next{' '}
                {horizon * interval} minutes.
              </p>
            </section>
          ) : (
            <section className="rounded-xl border bg-card p-6 space-y-5">
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <ChartNoAxesCombined size={18} />
                Search preview
              </div>
              <h2 className="text-xl font-semibold">{pattern?.label ?? 'Choose a chart shape'}</h2>
              {pattern && (
                <div className="bg-muted/40 rounded-lg p-5">
                  <Trace prices={pattern.shape} />
                </div>
              )}
              <p className="text-sm">
                {structural
                  ? 'The middle dip must be deeper than both shoulders. After two candles confirm the right low, look for a close above the line connecting the rebounds. The curve is illustrative.'
                  : 'The search compares the trace with ' +
                    width +
                    '-candle windows. Crop out labels, indicators and any candles after the point you want to recognise.'}
              </p>
              <div className="grid gap-4 border-t pt-5 sm:grid-cols-2 text-sm">
                <div>
                  <h3 className="font-semibold">Find the setup</h3>
                  <p className="mt-1 text-muted-foreground">
                    Only completed candles count. Each match must fit within a regular session
                    starting at 09:15 IST.
                  </p>
                </div>
                <div>
                  <h3 className="font-semibold">Reveal the next move</h3>
                  <p className="mt-1 text-muted-foreground">
                    Measure from the next open through {horizon} closes. Compare with the usual move
                    at those times.
                  </p>
                </div>
              </div>
            </section>
          )}
          <details className="rounded-xl border p-4 text-sm text-muted-foreground">
            <summary className="cursor-pointer font-medium text-foreground">
              How does this relate to Kronos?
            </summary>
            <p className="mt-2">
              This search checks what really followed similar shapes. It uses rules and price
              comparisons, with no training. Kronos is a separate model that can imagine possible
              next candles. No forecasts are used here.
            </p>
            <p className="mt-2">
              Only sessions with every required minute are included. Partial final candles are
              dropped. The inverse pattern takes the first qualifying breakout per day. Other
              searches skip overlapping patterns and outcomes.
            </p>
          </details>
        </div>
      </div>
    </main>
  )
}
