# Visual patterns

Open Research library → Visual patterns at `/scanner-research?view=patterns`. This study uses only saved one-minute Historify data for NSE, BSE, NSE_INDEX and BSE_INDEX instruments. It never requests market data or sends orders.

## Try a search

1. Select **Describe** and enter “inverted head and shoulders”, “double bottom” or “sharp drop, bounce, smaller dip, strong rise”. Alternatively, enter 5 to 64 price levels. Named patterns take priority over movement words. Unsupported conditions such as volume, indicators and execution rules do not become filters.
2. Select **Screenshot** and press **Ctrl+V** to paste a copied chart, or choose a PNG, JPEG or WebP up to 8 MB. Crop tightly around the price candles, ending before the outcome. Exclude indicators, labels and drawing tools. Select the colour filter and check the highlighted trace. Set the approximate number of bars in the crop. The pixels stay in the browser. Saved studies contain the derived shape.
3. Open **Backtest settings** to change recognition mode, instrument, dates, candle count, interval or follow-through. Select **Run backtest**. Choose a method in the results table to replay its examples. The latest 50 saved studies are available in the selector.
4. Compare the percentage finishing higher and average return with the same times on all eligible sessions. The results measure prices, before trading costs. Similarity measures shape agreement. It is not a probability of profit.

## Automatic screenshot recognition

Pasting, uploading, cropping or changing colours refreshes a preview before any history search. The browser sends only the normalised price trace to the signed-in recognition endpoint. This step reads no market data and saves nothing. Numbered markers identify the turns in the trace. The detector uses fixed rules for six patterns. If exactly one matches, Auto selects it. If none or several match, Auto uses overall shape only and shows the uncertainty. Use **Pattern to backtest** to change the rule. A new crop resets the choice to Auto.

For named screenshot searches, each historical window must pass both the trace similarity cutoff and the selected structure check. M mirrors W. The two shoulder patterns check five alternating turns, symmetry, a deeper middle swing and a neckline break. Cup and handle checks a broad base, recovery, shallow handle and breakout. Breakout and retest checks a rise through a prior high, a return to that level and renewed strength. These last four use closing swings with reversals of at least 12% of the range. Candlestick mode also checks the OHLC envelope. The named inverse head and shoulders **Describe** strategy retains its separate adaptive window.

## Checking a W

Choose **Double bottom** in Describe or check the detection after pasting a screenshot. Select a saved screenshot to load its shape and settings into the same editor. To convert an older overall-shape search to a W, use **Choose pattern**. Results stay marked as previous until the current shape and settings match them or you run the backtest again.

The window needs at least five candles. The lowest points in the first and last halves must be interior and at least two bars and a quarter-window apart (rounded down). The highest point strictly between them defines the bounce. Its height above the deeper low must reach 12% of the full range. The lows can differ by at most half that height. A reversal of more than half that height in closing prices within any leg disqualifies the shape. The first close must be at or above the bounce and the last close strictly above it. This checks the end of the selected window, which can be later than the first breakout. Line and hybrid use closing pivots. Candlestick uses wick pivots. Hybrid also requires upward candle confirmation. The original similarity cutoff still applies.

### W depth and angles

For a recognised W or the double bottom template, **Deeper W** adds a minimum depth of 25% on each side and a 25° tolerance for each of the four legs. **Closer angles** allows a 15° difference with no extra depth floor. **Original** keeps the structural and similarity checks alone. Adjust either slider independently. A minimum above either depth in the extracted trace excludes even an identical copy. A manually selected W without a recognised reference uses the original checks.

For both reference and historical window, time runs from 0 to 1 and the full price range runs from 0 to 1. The five points are the first close, first low, middle bounce, second low and last close. Depth is the vertical distance from the bounce to each low as a percentage of the full range. Each signed angle is the arctangent of the change in scaled price divided by the change in scaled time. Angles are independent of display zoom. The screenshot uses the original extracted points. Candlestick uses wick extremes and the full high-to-low range. Line and hybrid use closes. These extra checks apply before accepting a signal and skipping overlapping windows. The similarity score keeps its original meaning.

The W editor is always visible for a recognised W. Open **Advanced matching** to adjust depth and angles. Expand **Compare shapes and angles** in a replay for the reference and historical W on the same square scale.

### Correct a screenshot before searching

For a new screenshot the editor overlays the cropped image. Narrow blue lines use up to one sample per column, capped at 128. For saved searches only the sampled trace is available. If Auto misses a W, select **W · Double bottom** to place the points manually.

Drag **1** and **3** onto the lows and **2** onto the rebound. Move **S** and **E** to change the start and end. Arrow keys make small adjustments and Shift increases the step. Keep the last point above the rebound. After a move the solid line joins the five points. The dashed trace keeps the original shape visible. The app samples these straight legs at 129 evenly spaced positions and checks the edited W before enabling a search. Depth, angles and similarity then use the edited shape. The candle count is independent of the pixel width, so check it after moving the endpoints. Changing crops or pattern families clears edits. **Undo** reverses the last adjustment and **Reset points** restores the original trace. **Run backtest** stores the corrected shape separately.

## Recognition modes

- **Closing-price line** uses only completed closes to detect the shape. Inverse head and shoulders uses closing troughs and peaks for the neckline.
- **Candlestick** keeps the original inverse head and shoulders rules using wick lows, wick highs and a closing breakout. For other patterns, each adjacent pair of template points defines the expected open and close and their extremes. The first bar starts at its first point. The score compares all four actual OHLC values with this rescaled envelope. Screenshot pixels only supply a trace, so original wick and body values are unknown.
- **Hybrid** finds the closing-price pattern first. An upward ending requires a green final bar closing above the preceding high in the upper half of its own range. A downward ending uses a red bar below the prior low in the lower half. For a flat ending, the most recent non-flat leg sets the direction. Inverse head and shoulders always tests for an upward breakout.

**Compare all three** uses one frozen set of bars and the same settings. Each mode independently chooses its signals, so the dates, match counts and same-clock baseline can differ. The graph shows the mean price change at each subsequent close, with a shared scale. Compare the number of examples as well as the mean and median. A similarity cutoff is a shape tolerance, not a common statistical confidence level. Earlier studies keep their original results and recognition method.

## Recognition and evidence

The inverse head-and-shoulders template uses rules for three successive swing lows, shoulders, neckline and confirmation. Two later bars must confirm the right low. The first qualifying breakout per session wins. Similarity measures symmetry. Other templates, custom paths and screenshot traces compare rescaled sequences by root mean square distance. The first passing window is accepted, then the search skips its outcome window. Screenshots cannot recover exact prices, timestamps or candle boundaries.

Only regular sessions with complete, valid one-minute bars from 09:15 IST through the last full bar before or at 15:30 are eligible. Outcomes run from the next open through the selected final close. Late matches without a full horizon are counted separately. Summary statistics use every eligible match. Replay stores the closest 100, with newer examples preferred on equal scores. A high threshold may give very few examples. Any pattern chosen after seeing its results needs fresh validation.

Each account has separate saved results, settings and an input hash. Reopening uses the saved results without re-reading current market data. The bounded worker processes one search per web process at a time, up to one million source minutes and 45 seconds of calculation. No ML training or model inference is required. A future Kronos comparison would need to freeze a forecast at each match before revealing actual later candles.
