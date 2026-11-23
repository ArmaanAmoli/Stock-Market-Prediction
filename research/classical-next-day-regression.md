# Classical next-session price regression experiment

## Reproducibility identifiers

- Snapshot: `20261123T161855497495Z`
- Experiment: `20261123T174735290039Z`
- Observations: 2,472 raw daily rows and 2,272 fully warmed supervised rows per stock
- Evaluation: 90 stock-model combinations selected from 825 tuned candidates
- Registry: `backend/models/20261123T174735290039Z/manifest.json`

## Method

The model learns `log(close[t+1] / close[t])` and converts its output back to an adjusted-close forecast in INR. The initial 80% of warmed observations is the development segment; five chronological `TimeSeriesSplit` folds within that segment select hyperparameters and the best ML family. The final 20% (feature dates 2025-01-20 through 2026-11-20, target through 2026-11-23) is untouched by selection. Production estimators are refitted on all eligible observations only after evaluation.

The six families are ordinary Linear Regression, Ridge, target-scaled RBF SVR, Random Forest, Extra Trees, and Histogram Gradient Boosting. All use the same 38 causal OHLCV/calendar features. No candidate search uses test observations.

## Actual champion results

| Ticker | Selected family | OOF RMSE (INR) | Test RMSE (INR) | Test MAPE | Test direction | 90% interval test coverage | Persistence better in OOF? | Persistence better in test? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| HDFCBANK.NS | Ridge Regression | 10.120 | 10.688 | 0.959% | 47.03% | 93.2% | Yes | Yes |
| ICICIBANK.NS | RBF Support Vector Regression | 11.231 | 16.672 | 0.901% | 45.93% | 96.5% | No | Yes |
| SBIN.NS | Random Forest | 8.613 | 13.360 | 1.000% | 53.41% | 96.7% | No | Yes |
| KOTAKBANK.NS | Ridge Regression | 5.744 | 5.667 | 1.011% | 49.89% | 93.0% | Yes | Yes |
| AXISBANK.NS | RBF Support Vector Regression | 14.633 | 18.521 | 1.068% | 53.19% | 94.5% | Yes | No |
| TCS.NS | RBF Support Vector Regression | 39.527 | 44.100 | 1.172% | 47.03% | 87.7% | Yes | Yes |
| INFY.NS | Extra Trees | 18.869 | 23.650 | 1.332% | 47.69% | 86.2% | Yes | Yes |
| WIPRO.NS | RBF Support Vector Regression | 3.397 | 3.742 | 1.224% | 49.89% | 91.6% | Yes | Yes |
| HCLTECH.NS | RBF Support Vector Regression | 14.877 | 24.187 | 1.254% | 49.01% | 90.1% | Yes | Yes |
| RELIANCE.NS | Extra Trees | 16.600 | 18.655 | 0.994% | 49.89% | 93.6% | Yes | Yes |
| ITC.NS | RBF Support Vector Regression | 3.493 | 4.193 | 0.879% | 47.25% | 93.4% | No | Yes |
| HINDUNILVR.NS | RBF Support Vector Regression | 30.058 | 29.396 | 0.983% | 48.13% | 90.8% | Yes | Yes |
| LT.NS | Extra Trees | 34.566 | 56.880 | 1.068% | 47.03% | 90.5% | Yes | Yes |
| MARUTI.NS | Extra Trees | 134.604 | 199.643 | 1.068% | 46.37% | 94.1% | Yes | Yes |
| SUNPHARMA.NS | Extra Trees | 12.304 | 21.995 | 0.919% | 52.09% | 93.8% | Yes | No |

## Findings

- RBF SVR was selected for seven stocks, Extra Trees for five, Ridge for two, and Random Forest for one. Linear Regression and Histogram Gradient Boosting were evaluated everywhere but did not become a champion.
- Mean champion test MAPE is **1.055%**; mean directional accuracy is **48.92%**.
- Mean empirical interval coverage is **92.38%** against a nominal 90%. This is descriptive, not a guarantee of future coverage.
- Persistence has lower OOF RMSE than the selected ML model for **12 of 15 stocks** and lower untouched-test RMSE for **13 of 15**. Consequently, high price-level R² values must not be interpreted as evidence of a useful trading edge.
- The production registry contains 15 compressed artifacts totaling approximately **3.87 MiB**. All 90 fitted pipelines also exist in the local gitignored training archive.

## Interpretation boundaries

This is a single rolling-window study of currently listed large-cap NSE stocks. It does not include transaction costs, news, fundamentals, market-wide predictors, probability-calibrated trading decisions, or repeated walk-forward retraining. yfinance is unofficial and can revise history. Adjusted-price experiments have survivorship and data-revision limitations. The report and UI retain negative baseline comparisons rather than hiding them.
