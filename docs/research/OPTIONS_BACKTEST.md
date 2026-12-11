# Historical OpenScript options backtests

In OpenAlgo, open **Trading → Scripts → Backtest → Options backtest**. Start with
the **NIFTY Weekly Premium Breakout** template or open an OpenScript strategy.
When the live chart is unconfigured, Trading opens directly to **New backtest**
and **View saved runs**. Saved runs and imported files work without a chart API
key. Fresh downloads use the connected FYERS account.

1. Choose an entry window of up to seven calendar days and review the data plan.
   The plan includes the next trading session for positions carried overnight.
2. Choose FYERS expired options or import a saved options dataset. Complete FYERS
   coverage requires the selection observation for every eligible listed contract.
   The separately labelled sample offers a smaller initial study. The downloader
   counts the required windows after catalogue discovery and resumes previously
   cached windows if it reaches the Standard limit of ten intraday requests per day.
3. Edit the strategy inputs, number of lots, funding, fees or slippage. Leave
   starting capital blank to estimate the observed funding requirement. Start the
   replay. Go to **Runs** to check progress, cancel, or resume a paused run.
4. Open a trade to view the actual option contract and its markers. **Runs** lets
   you reopen a result, compare saved runs or reuse the exact data and settings.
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
side can enter that same minute if it is eligible and has enough cash after the
exit. Stop decisions use observable minute opens. The report identifies missing
quotes and late exits.
Execution uses historical lot and tick metadata plus the versioned current options
charge schedule and the configured slippage assumption. A positive net result on
this data is in-sample evidence. Validation on a separate period is a separate run.

## Saved dataset JSON

Use `sessions` and `weekly_expiries` arrays of ISO dates. Include an `exit_only`
array for the trailing session and a `session_hours` object keyed by date with
`open` and `close` in IST. Each `contracts` entry needs `symbol`, `expiry`, `side`,
`strike`, `lot_size` and `tick_size`. `candles` maps each contract symbol to arrays
of `[UTC epoch seconds, open, high, low, close, volume]` or matching objects with a
`timestamp` key. Mark `coverage.price_basis` as `minute_open_only` when the source
held only minute opens. The contract viewer displays that basis as a price line.
Imports are always labelled as samples.
