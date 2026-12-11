import { useQuery } from '@tanstack/react-query'
import type { Bar, SeriesMarker } from 'openalgo-charts'
import { useEffect, useMemo, useRef, useState } from 'react'
import { type OptionsEvent, optionsBacktest } from '@/api/optionsBacktest'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { keyedRows } from '@/lib/rowKeys'
import { momentText } from '@/lib/trading/backtestFormat'
import { buildChartTheme } from '@/lib/trading/chartTheme'
import { useThemeStore } from '@/stores/themeStore'

const EVENT_STYLE: Record<
  string,
  { label: string; color: string; shape: SeriesMarker['shape']; position: SeriesMarker['position'] }
> = {
  selection: { label: 'Selected', color: '#4894e6', shape: 'circle', position: 'aboveBar' },
  trigger: { label: 'Trigger', color: '#b58126', shape: 'diamond', position: 'atPrice' },
  entry: { label: 'Buy', color: '#16875a', shape: 'arrowUp', position: 'belowBar' },
  stop: { label: 'Stop', color: '#bf5633', shape: 'cross', position: 'atPrice' },
  exit: { label: 'Sell', color: '#d84e67', shape: 'arrowDown', position: 'aboveBar' },
}

function optionMarkers(events: OptionsEvent[], candles: Bar[]): SeriesMarker[] {
  const times = new Set(candles.map(({ time }) => time))
  return events.flatMap((event) => {
    const style = EVENT_STYLE[event.kind]
    if (!style || !times.has(event.time)) return []
    const hasPrice = typeof event.price === 'number' && Number.isFinite(event.price)
    return [
      {
        time: event.time,
        text: style.label,
        color: style.color,
        shape: style.shape,
        position: style.position === 'atPrice' && !hasPrice ? 'inBar' : style.position,
        ...(hasPrice ? { price: event.price as number } : {}),
        size: 'small',
      },
    ]
  })
}

interface ChartFocus {
  from: number
  through?: number
}

function HistoricalCandles({
  symbol,
  candles,
  markers,
  focus,
  opensOnly,
}: {
  symbol: string
  candles: Bar[]
  markers: SeriesMarker[]
  focus?: ChartFocus
  opensOnly: boolean
}) {
  const host = useRef<HTMLDivElement>(null)
  const mode = useThemeStore((state) => state.mode)
  const appMode = useThemeStore((state) => state.appMode)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const container = host.current
    if (!container) return
    let disposed = false
    let destroy: (() => void) | undefined
    void import('openalgo-charts')
      .then(({ createChart }) => {
        if (disposed) return
        const chart = createChart(container, {
          theme: buildChartTheme(mode, appMode),
          timezone: 'Asia/Kolkata',
          shortcuts: false,
          branding: false,
          ariaLabel: `${symbol} ${opensOnly ? 'historical option minute opens' : 'historical option candles'}`,
        })
        destroy = () => chart.destroy()
        if (opensOnly) {
          const series = chart.addSeries('line')
          series.setData(candles.map(({ time, open }) => ({ time, value: open })))
          const openings = new Map(candles.map(({ time, open }) => [time, open]))
          series.createMarkers().setMarkers(
            markers.map((marker) => ({
              ...marker,
              position: 'atPrice',
              price: marker.price ?? openings.get(marker.time),
            }))
          )
        } else {
          const series = chart.addSeries('candlestick')
          series.setData(candles)
          series.createMarkers().setMarkers(markers)
        }
        chart.fitContent()
        if (focus) {
          const start = candles.findIndex((candle) => candle.time >= focus.from)
          const end = focus.through === undefined
            ? -1
            : candles.findIndex((candle) => candle.time >= (focus.through ?? focus.from))
          if (start >= 0) {
            chart.setVisibleLogicalRange({ from: start - 20, to: end >= 0 ? end + 20 : start + 40 })
          }
        }
      })
      .catch(() => {
        if (!disposed) setFailed(true)
      })
    return () => {
      disposed = true
      destroy?.()
    }
  }, [appMode, candles, focus, markers, mode, opensOnly, symbol])
  return (
    <>
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          The chart could not draw. Saved events are listed below.
        </p>
      )}
      <div
        ref={host}
        className="h-[min(58dvh,34rem)] w-full min-w-0 rounded border"
        hidden={failed}
      />
    </>
  )
}

export interface ContractChartSelection {
  symbol: string
  time?: number
  through?: number
  opener: HTMLElement
}

export function OptionsContractChartDialog({
  runId,
  selection,
  events,
  onClose,
}: {
  runId: string
  selection: ContractChartSelection
  events: OptionsEvent[]
  onClose(): void
}) {
  const { symbol, time, through, opener } = selection
  const [focus, setFocus] = useState<ChartFocus | undefined>(() =>
    time === undefined ? undefined : { from: time, through }
  )
  const contract = useQuery({
    queryKey: ['options-backtest', 'contract', runId, symbol],
    queryFn: async ({ signal }) => {
      const page = await optionsBacktest.chart(runId, symbol, signal)
      if (page.symbol !== symbol) throw new Error('The saved chart returned a different contract.')
      return page
    },
    staleTime: Infinity,
  })
  const relevant = useMemo(
    () => events.filter((event) => event.symbol === symbol),
    [events, symbol]
  )
  const markers = useMemo(
    () => (contract.data ? optionMarkers(relevant, contract.data.candles) : []),
    [contract.data, relevant]
  )
  const opensOnly = contract.data?.price_basis === 'minute_open_only'
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent
        className="max-h-[95dvh] overflow-y-auto p-4 sm:max-w-[min(76rem,94vw)]"
        onCloseAutoFocus={(event) => {
          if (!opener.isConnected) return
          event.preventDefault()
          opener.focus()
        }}
      >
        <DialogHeader className="pr-6 text-left">
          <DialogTitle className="break-all">{symbol} · Option chart</DialogTitle>
          <DialogDescription>
            {opensOnly
              ? 'Saved minute opens and recorded decisions. This dataset contains opening prices only.'
              : 'Saved one-minute candles and the recorded decisions for this contract.'}{' '}
            Times in IST.
          </DialogDescription>
        </DialogHeader>
        {contract.isPending && (
          <output className="text-sm text-muted-foreground">Opening saved candles…</output>
        )}
        {contract.error && (
          <div className="space-y-2">
            <p role="alert" className="text-sm text-destructive">
              {contract.error.message}
            </p>
            <Button variant="outline" size="sm" onClick={() => void contract.refetch()}>
              Retry chart
            </Button>
          </div>
        )}
        {contract.data && (
          <>
            {contract.data.candles.length ? (
              <HistoricalCandles
                symbol={symbol}
                candles={contract.data.candles}
                markers={markers}
                focus={focus}
                opensOnly={opensOnly}
              />
            ) : (
              <p className="text-sm text-muted-foreground">
                There are no saved prices for this contract.
              </p>
            )}
            {!!relevant.length && (
              <div className="max-h-[17vh] overflow-y-auto rounded border">
                <ul className="divide-y">
                  {keyedRows(
                    relevant,
                    (event) =>
                      `${event.time}:${event.kind}:${event.trade_id ?? ''}:${event.reason ?? ''}`
                  ).map(({ row: event, key }) => (
                    <li
                      key={key}
                      className="flex flex-wrap items-center gap-x-2 gap-y-1 px-2 py-1 text-xs"
                    >
                      <button
                        type="button"
                        onClick={() => setFocus({ from: event.time })}
                        className="font-medium underline decoration-dotted underline-offset-2"
                      >
                        {momentText(event.time, 'Asia/Kolkata')} ·{' '}
                        {EVENT_STYLE[event.kind]?.label ?? event.kind}
                      </button>
                      {event.price != null && (
                        <span className="tabular-nums">₹{event.price.toFixed(2)}</span>
                      )}
                      {event.reason && (
                        <span className="text-muted-foreground">
                          {event.reason.replaceAll('_', ' ')}
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
