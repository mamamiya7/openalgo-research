# Historical OpenScript options backtests

In OpenAlgo, open **Tools → Options Backtester**. You can also open it from
**Trading → Scripts → Backtest** to use the OpenScript strategy you are editing.
Start with the **NIFTY Weekly Premium Breakout** template or open an OpenScript strategy.
When the live chart is unconfigured, Trading opens directly to **New backtest**
and **View saved runs**. Saved runs and imported files work without a chart API
key. Fresh downloads use the connected FYERS account.

1. Review the historical data plan before starting. A fresh FYERS download covers
   up to seven calendar days and includes the next trading session for carried positions.
2. Choose FYERS expired options or import a saved options dataset. Complete FYERS
   coverage requires the selection observation for every eligible listed contract.
   The separately labelled sample offers a smaller initial study. The downloader
   counts the required windows after catalogue discovery and resumes previously
   cached windows if it reaches the app's ten intraday requests per day limit for
   FYERS Standard. **Combine saved weeks** reuses two to six adjacent completed runs,
   preserving the source runs, their frozen data, and the final exit-only session.
   A single cash account carries across the combined replay. The resulting coverage
   is labelled sampled strikes.
3. Edit strategy inputs, lots, funding, session times, brokerage and per-fill
   slippage under **Execution, contract selection and costs**. Leave starting cash
   blank to estimate the observed funding requirement. Start the replay. Go to
   **Saved runs** to check progress, cancel, or resume a paused run.
4. Open a trade to view the option contract and its markers. The **Tear sheet**
   covers performance, drawdown, costs, weekly results, CE and PE, and exit reasons.
   Download HTML or a trade CSV from the saved result. Reopen a result, compare
   it with another or retest with higher slippage on the identical frozen data.
   Use **Ask Agent** to discuss results and request an approved settings replay.

## Execution model

The first release covers long NIFTY weekly CE and PE contracts. One OpenScript
instance drives each selected contract. The historical host controls the shared
cash, position ownership, expiry selection, allowed entry window and next-session
square-off. Scripts can use long market `buy()` and full-position `close()`.
The native OpenScript compiler validates the code, and the Python OpenScript VM
receives the simulated position and fill prices. The replay has no order-routing
connection to a broker or to OpenAlgo's live or analyzer order books.

The FIA template uses the observed 09:20 minute open, the nearest premium to ₹62
within ₹50–₹75, a 1.5× entry trigger and a stop at half the simulated filled price.
On expiry day it selects the next weekly. It applies the 09:23–15:00 entry window
with one entry per side per session. The template has no profit target. An open
position stays on its original contract and exits at 09:23 IST on the next trading
session if the stop has yet to trigger. When a call or put stops out, the other
side can enter that same minute after an exit at the open if it is eligible and
has enough cash. The default uses observed minute opens. The FIA template also
supports an optional intrabar protective stop on genuine OHLC candles. A gap
through the stop uses the observed open. An intrabar stop uses the stop level as
its reference price when the candle low reaches it. Cash from that exit is
available for entries starting the next minute. The report identifies missing quotes
and any delay to the next observed exit price.
Execution uses historical lot and tick metadata, the current OpenAlgo options
charge schedule, and the configured slippage. Fills record reference price,
slippage, tick rounding, and itemized charges. Gross P&L uses the simulated fills,
and net P&L subtracts the realized charges. The tear sheet keeps any open-position
fees and marked value visible separately. Older saved runs retain their original
fills and show detail only where it was recorded. A positive result from this
sample still needs a separate out-of-sample run.

## Saved dataset JSON

Use `sessions` and `weekly_expiries` arrays of ISO dates. Include an `exit_only`
array for the trailing session and a `session_hours` object keyed by date with
`open` and `close` in IST. Each `contracts` entry needs `symbol`, `expiry`, `side`,
`strike`, `lot_size` and `tick_size`. `candles` maps each contract symbol to arrays
of `[UTC epoch seconds, open, high, low, close, volume]` or matching objects with a
`timestamp` key. Mark `coverage.price_basis` as `minute_open_only` when the source
held only minute opens. The contract viewer displays that basis as a price line.
Imports are always labelled as samples.
