# Classical ML data and feature pipeline

The shared implementation lives in `backend/src/ml/` and is used by research, training, and production inference.

## Immutable data snapshots

From `backend/src/`, create a rolling ten-year daily snapshot:

```bash
python -m ml.data
```

All 15 watchlist stocks must download and validate successfully before a new snapshot is published. CSV files and `manifest.json` are written to `data/snapshots/<UTC timestamp>/`; `data/latest_snapshot.json` points to the active manifest. SHA-256 checksums detect accidental changes. Prices are yfinance auto-adjusted OHLC values in INR and volumes are unadjusted share counts.

Snapshots are immutable. A retraining run creates a new directory rather than overwriting an earlier experiment.

## Causal features

`ml.features.make_feature_frame` computes lagged returns, moving-average gaps, volatility, RSI, MACD, Bollinger bands, ATR, candle geometry, volume/OBV features, and calendar terms. Every value at session `t` uses information no later than `t`.

`make_training_dataset` adds:

- `base_close`: adjusted close at `t`
- `target_close`: adjusted close at the next observed session
- `target_log_return`: `log(target_close / base_close)`
- `target_date`: next observed session

Rows without a complete 200-session warm-up or a known next-session target are removed. No random shuffling or future-based imputation is used. Production inference uses the same feature function and the latest complete feature row.
