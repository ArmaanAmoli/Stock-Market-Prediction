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

## Complete experiment

Install the separate research dependencies and run from `backend/src/`:

```bash
pip install -r ../requirement-training.txt
python -m ml.training --jobs 4
```

The trainer evaluates six families for every stock. Five `TimeSeriesSplit` folds are confined to the initial 80% development segment; the final 20% remains untouched by tuning and champion selection. Candidate search is capped at 12 configurations per family per stock. Metrics and selected-model test predictions are stored under `reports/metrics/<experiment>/`.

All 90 final fitted pipelines are retained in the local, gitignored `artifacts/training/<experiment>/models/` archive. Only 15 development-selected champions are copied into `backend/models/<experiment>/`, load-tested against the frozen latest feature row, checksummed, and atomically referenced by `backend/models/latest.json`.

To regenerate and execute the research notebook from the latest actual experiment:

```bash
PATH="$PWD/backend/backendvenv/bin:$PATH" \
  backend/backendvenv/bin/python notebooks/build_notebook.py
```

The notebook leaves `RUN_FULL_TRAINING=False` by default so reading its executed outputs does not launch a new experiment or replace the production registry.
