from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Stock:
    slug: str
    ticker: str
    name: str
    sector: str


STOCKS = (
    Stock("hdfcbank", "HDFCBANK.NS", "HDFC Bank", "Banking & Financial Services"),
    Stock("icicibank", "ICICIBANK.NS", "ICICI Bank", "Banking & Financial Services"),
    Stock("sbin", "SBIN.NS", "State Bank of India", "Banking & Financial Services"),
    Stock("kotakbank", "KOTAKBANK.NS", "Kotak Mahindra Bank", "Banking & Financial Services"),
    Stock("axisbank", "AXISBANK.NS", "Axis Bank", "Banking & Financial Services"),
    Stock("tcs", "TCS.NS", "Tata Consultancy Services", "IT & Technology"),
    Stock("infy", "INFY.NS", "Infosys", "IT & Technology"),
    Stock("wipro", "WIPRO.NS", "Wipro", "IT & Technology"),
    Stock("hcltech", "HCLTECH.NS", "HCL Technologies", "IT & Technology"),
    Stock("reliance", "RELIANCE.NS", "Reliance Industries", "Energy & Conglomerate"),
    Stock("itc", "ITC.NS", "ITC", "Consumer Goods"),
    Stock("hindunilvr", "HINDUNILVR.NS", "Hindustan Unilever", "Consumer Goods"),
    Stock("lt", "LT.NS", "Larsen & Toubro", "Infrastructure & Engineering"),
    Stock("maruti", "MARUTI.NS", "Maruti Suzuki India", "Automobiles"),
    Stock("sunpharma", "SUNPHARMA.NS", "Sun Pharmaceutical Industries", "Pharmaceuticals"),
)
STOCK_BY_TICKER = {stock.ticker: stock for stock in STOCKS}
TICKERS = tuple(STOCK_BY_TICKER)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_ROOT = PROJECT_ROOT / "data"
SNAPSHOT_ROOT = DATA_ROOT / "snapshots"
SNAPSHOT_POINTER = DATA_ROOT / "latest_snapshot.json"
EXPERIMENT_ROOT = PROJECT_ROOT / "artifacts" / "experiments"
PRODUCTION_MODEL_ROOT = PROJECT_ROOT / "backend" / "models"
REPORT_METRICS_ROOT = PROJECT_ROOT / "reports" / "metrics"

LOOKBACK_YEARS = 10
RANDOM_STATE = 42
DEVELOPMENT_FRACTION = 0.80
CV_SPLITS = 5
MAX_SEARCH_CANDIDATES = 12
INTERVAL_COVERAGE = 0.90

FEATURE_COLUMNS = (
    "return_1d",
    "return_1d_lag_1",
    "return_1d_lag_2",
    "return_1d_lag_3",
    "return_2d",
    "return_5d",
    "return_10d",
    "return_20d",
    "return_60d",
    "sma_5_gap",
    "sma_10_gap",
    "sma_20_gap",
    "sma_50_gap",
    "sma_200_gap",
    "ema_12_gap",
    "ema_26_gap",
    "ema_50_gap",
    "volatility_5d",
    "volatility_20d",
    "volatility_60d",
    "rsi_14",
    "macd_gap",
    "macd_signal_gap",
    "bollinger_width_20",
    "bollinger_position_20",
    "atr_14_normalized",
    "candle_body",
    "candle_range",
    "upper_wick",
    "lower_wick",
    "volume_log_change_1d",
    "volume_log_change_5d",
    "volume_zscore_20",
    "obv_change_5d_normalized",
    "weekday_sin",
    "weekday_cos",
    "month_sin",
    "month_cos",
)
