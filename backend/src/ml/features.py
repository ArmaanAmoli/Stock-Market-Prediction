"""Causal OHLCV features and one-session-ahead log-return targets."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import FEATURE_COLUMNS
from .data import validate_daily_history


def make_feature_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Build features at session t using data no later than session t."""
    data = validate_daily_history(raw)
    open_ = data["Open"].astype(float)
    high = data["High"].astype(float)
    low = data["Low"].astype(float)
    close = data["Close"].astype(float)
    volume = data["Volume"].astype(float)
    log_close = np.log(close)
    daily_return = log_close.diff()
    features = pd.DataFrame(index=data.index)

    features["return_1d"] = close.pct_change()
    for lag in (1, 2, 3):
        features[f"return_1d_lag_{lag}"] = features["return_1d"].shift(lag)
    for window in (2, 5, 10, 20, 60):
        features[f"return_{window}d"] = close.pct_change(window)

    for window in (5, 10, 20, 50, 200):
        average = close.rolling(window, min_periods=window).mean()
        features[f"sma_{window}_gap"] = close / average - 1.0
    for span in (12, 26, 50):
        average = close.ewm(span=span, adjust=False, min_periods=span).mean()
        features[f"ema_{span}_gap"] = close / average - 1.0

    for window in (5, 20, 60):
        features[f"volatility_{window}d"] = (
            daily_return.rolling(window, min_periods=window).std() * np.sqrt(252)
        )

    delta = close.diff()
    average_gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    average_loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    relative_strength = average_gain / average_loss.replace(0, np.nan)
    rsi = 100 - 100 / (1 + relative_strength)
    rsi = rsi.mask((average_loss == 0) & (average_gain > 0), 100.0)
    rsi = rsi.mask((average_loss == 0) & (average_gain == 0), 50.0)
    features["rsi_14"] = rsi / 100.0

    ema_12 = close.ewm(span=12, adjust=False, min_periods=12).mean()
    ema_26 = close.ewm(span=26, adjust=False, min_periods=26).mean()
    macd = ema_12 - ema_26
    macd_signal = macd.ewm(span=9, adjust=False, min_periods=9).mean()
    features["macd_gap"] = macd / close
    features["macd_signal_gap"] = (macd - macd_signal) / close

    middle = close.rolling(20, min_periods=20).mean()
    standard_deviation = close.rolling(20, min_periods=20).std()
    upper = middle + 2 * standard_deviation
    lower = middle - 2 * standard_deviation
    features["bollinger_width_20"] = (upper - lower) / middle
    features["bollinger_position_20"] = (close - lower) / (upper - lower).replace(0, np.nan)

    previous_close = close.shift(1)
    true_range = pd.concat(
        [high - low, (high - previous_close).abs(), (low - previous_close).abs()], axis=1
    ).max(axis=1)
    features["atr_14_normalized"] = (
        true_range.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean() / close
    )
    features["candle_body"] = (close - open_) / open_
    features["candle_range"] = (high - low) / close
    features["upper_wick"] = (high - pd.concat([open_, close], axis=1).max(axis=1)) / close
    features["lower_wick"] = (pd.concat([open_, close], axis=1).min(axis=1) - low) / close

    log_volume = np.log1p(volume)
    features["volume_log_change_1d"] = log_volume.diff()
    features["volume_log_change_5d"] = log_volume.diff(5)
    volume_mean = log_volume.rolling(20, min_periods=20).mean()
    volume_std = log_volume.rolling(20, min_periods=20).std()
    features["volume_zscore_20"] = (log_volume - volume_mean) / volume_std.replace(0, np.nan)
    signed_volume = np.sign(close.diff()).fillna(0) * volume
    on_balance_volume = signed_volume.cumsum()
    features["obv_change_5d_normalized"] = on_balance_volume.diff(5) / volume.rolling(
        20, min_periods=20
    ).sum().replace(0, np.nan)

    weekday = features.index.dayofweek.to_numpy()
    month = features.index.month.to_numpy()
    features["weekday_sin"] = np.sin(2 * np.pi * weekday / 5)
    features["weekday_cos"] = np.cos(2 * np.pi * weekday / 5)
    features["month_sin"] = np.sin(2 * np.pi * (month - 1) / 12)
    features["month_cos"] = np.cos(2 * np.pi * (month - 1) / 12)
    return features.loc[:, list(FEATURE_COLUMNS)].replace([np.inf, -np.inf], np.nan)


def make_training_dataset(raw: pd.DataFrame) -> pd.DataFrame:
    features = make_feature_frame(raw)
    close = raw["Close"].astype(float)
    dataset = features.copy()
    dataset["base_close"] = close
    dataset["target_close"] = close.shift(-1)
    dataset["target_log_return"] = np.log(close.shift(-1) / close)
    dataset["target_date"] = pd.Series(raw.index, index=raw.index).shift(-1)
    required = list(FEATURE_COLUMNS) + ["base_close", "target_close", "target_log_return", "target_date"]
    dataset = dataset.dropna(subset=required)
    values = dataset[list(FEATURE_COLUMNS)].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Non-finite feature values survived training-row filtering")
    return dataset


def latest_completed_features(raw: pd.DataFrame) -> tuple[pd.Timestamp, pd.DataFrame, float]:
    validated = validate_daily_history(raw)
    features = make_feature_frame(validated).dropna()
    if features.empty:
        raise ValueError("Insufficient completed history to calculate all model features")
    session = features.index[-1]
    row = features.iloc[[-1]]
    close = float(validated.loc[session, "Close"])
    return session, row, close
