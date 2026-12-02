# MA Pullback Open

MA Pullback Open detects long pullback candidates on closed candles. Use the
TradingView indicator to inspect candidates on a chart and the Python CLI to
apply the same rules to historical bars and export each decision for research.

This is the Lite edition. A much more advanced version of the indicator is
currently in development.

A candidate starts with a previous close above its moving average. The next
bar must reach the reference MA and close back above it. You can compare SMA
and EMA settings and optionally require a close above a separate trend SMA, a
rising reference MA, a bullish candle, or a maximum close distance in ATRs.

## TradingView

1. Open a standard candlestick chart and open Pine Editor.
2. Paste [the Pine v6 script](pine/ma_pullback_open.pine) and select **Add to chart**.
3. Set the reference MA and any optional filters. Use the Data Window to inspect
   the signal and its decision code. Select the **Confirmed long pullback**
   condition when creating an alert and use **Once Per Bar Close**.

## Research CLI

From the repository root with Python 3.10 or later, run:

```sh
python -m ma_pullback examples/synthetic_ohlcv.csv --length 3
python -m unittest discover -s tests -v
```

The example has a signal on `2025-01-04T00:00:00+00:00`. The short MA is for the
synthetic demonstration. With no flags the CLI uses an SMA of length 30, as
does the indicator. All optional filters start disabled. Run
`python -m ma_pullback --help` for filter settings.

The CLI requires `timestamp,open,high,low,close` and accepts extra columns such
as volume. Supply one symbol and timeframe per file, with finalized bars in
strict chronological order and timezone-aware ISO 8601 timestamps. Output is
CSV on standard output, including signals and rejection codes. See the
[research guide](docs/RESEARCH.md) for a reproducible workflow and limitations.

The detector identifies events for study. Entries, exits, costs, and portfolio
performance are outside its scope. The defaults are illustrative and carry no
performance claim.

## Contributing and license

See the [contribution guide](CONTRIBUTING.md) and [MIT license](LICENSE).
