# Research guide

## Signal definition

At bar t, compute the reference SMA or EMA using closes through that bar.
Check these conditions in order. The first failed check becomes the decision
code. The TradingView signal, decision code, and alert use confirmed bars.

| Code | Decision | Check |
| --- | --- | --- |
| 1 | WARMUP | Current and previous reference MA and enabled filter values are available |
| 2 | NOT_FROM_ABOVE | Previous close is strictly above the previous reference MA |
| 3 | NO_TOUCH | Current low is at or below the current reference MA |
| 4 | NO_RECLAIM | Current close is strictly above the current reference MA |
| 5 | TREND | Close is above the trend SMA if enabled |
| 6 | SLOPE | Reference MA is strictly higher than one bar ago if enabled |
| 7 | CANDLE | Close is strictly above open if enabled |
| 8 | DISTANCE | Close minus reference MA is at most the configured ATR multiple if enabled |
| 0 | SIGNAL | All applicable checks passed |

SMA uses a full window. EMA starts from the first close. ATR starts with the
mean of the first full true-range window, then uses Wilder smoothing. The
first true range is high minus low. Later true ranges also account for the
previous close. Python emits ATR values even when the ATR filter is disabled.

## Run a comparison

1. Prepare finalized OHLCV bars for one instrument and timeframe. Keep private
   inputs in `data/` and outputs in `results/`. Keep headers and timestamps
   consistent. Omit a live trailing bar.
2. Run the default signal and one variant over the same file. For example,
   compare `--length 30` with `--length 30 --rising`. Redirect stdout to
   separate CSV files if desired. Check the process exit status before using
   a CSV because an invalid source row can leave partial output.
3. Join the results by timestamp and compare signal counts and reasons. Keep a
   chronological holdout if tuning rules and record the bar source, session,
   adjustment settings, date range, and CLI flags in your own analysis.
4. For a forward-return study, define the horizon in advance and calculate
   outcomes separately from detection. A signal is available at the close.
   Model execution timing, costs, and liquidity explicitly in any simulation.

Bars missing from the source are not reconstructed. Data feeds, sessions,
adjustments, history before the first CSV row, and floating-point rounding near
a threshold can cause discrepancies. EMA and ATR depend on the input starting
point. For a Pine/Python comparison use matching OHLC and settings, supply
warmup history, and compare several passes and failures in the Data Window.
Use a standard candlestick chart.

## Verify the TradingView build

Paste the exact release script into Pine Editor and confirm it compiles. On a
standard chart, compare SMA and EMA modes, check a qualifying touch and reclaim
and a near miss, then enable each filter individually. During an active bar,
verify that the decision code is blank and the marker and alert wait for the
close. Use the same input bars and settings when comparing outcomes in Python.
Local automated tests exercise Python and check the Pine source contract.
