# Known limitations and operational risks

This file describes current limitations. Earlier issues involving tracked secrets, TA-Lib, hardcoded frontend URLs, handler leaks, empty Docker configuration, and HTTP 200/null failures were resolved in the stacked project-completion PRs.

## Statistical evidence

- Persistence has lower development OOF RMSE for 12 of 15 stocks and lower untouched-test RMSE for 13 of 15. No champion beats persistence in both comparisons. Do not describe the current models as having a demonstrated trading edge.
- The registry always deploys an ML family rather than allowing persistence itself to be champion. A baseline-first registry is future work.
- The experiment uses one frozen rolling window and one final test block, not repeated walk-forward evaluation. Repeated tuning against that test block would invalidate it.
- Empirical residual intervals are not conformal or guaranteed intervals. Mean coverage hides stock/regime differences and interval width.
- Adjusted close is not an executable order price. Transaction costs, slippage, liquidity, portfolio risk, and strategy profitability are not evaluated.

## Provider and calendar

- yfinance is unofficial and can fail, throttle, return incomplete fields, or revise adjusted history. Preserve stale/error states rather than silently filling values.
- The current bar is admitted only after NSE close plus a 30-minute grace period. Static calendars can miss exceptional closures/sessions.
- Live quotes are delayed best-effort values, not exchange-guaranteed real-time data.
- Frozen snapshots make an experiment reproducible but do not prove source-data correctness.

## Runtime and deployment

- Prediction caches and quote tasks are in-memory and local to one worker. Restarts clear them; multiple workers would require a different state design.
- Joblib artifacts must be trusted. SHA-256 verifies integrity against the manifest but does not sanitize an untrusted pickle.
- The API has no authentication, rate limiting, persistent drift monitoring, or production incident system. Add them if the deployment context requires them.
- Render and GitHub Pages instructions and local production checks exist, but no actual hosted public deployment has been performed or claimed.

## Frontend quality

- Browser tests cover the specified desktop/mobile viewport and main flows, not every browser/device or a complete WCAG audit.
- Historical adjusted bars and live quotes have different semantics. Do not merge a live quote into a completed daily model-training bar.
- The frontend intentionally displays unfavorable baseline warnings; do not remove them for visual simplicity.

## Report and reproducibility

- Rebuilding the report must not retrain a model or fetch a new snapshot. Use `reports/build_report.py` against the committed artifacts.
- A new training run is a new experiment, not a way to overwrite previous evidence. Any model decision informed by the old test block requires a new forward holdout.
