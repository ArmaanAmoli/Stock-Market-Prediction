/**
 * The 15 NSE symbols served by the API. Mirrors `STOCKS` in
 * `backend/src/ml/config.py` and is used to prerender the legacy ticker
 * routes for a static export.
 */
export const TICKERS = [
  "HDFCBANK",
  "ICICIBANK",
  "SBIN",
  "KOTAKBANK",
  "AXISBANK",
  "TCS",
  "INFY",
  "WIPRO",
  "HCLTECH",
  "RELIANCE",
  "ITC",
  "HINDUNILVR",
  "LT",
  "MARUTI",
  "SUNPHARMA",
] as const;
