"""Yahoo Finance downloads and immutable, checksummed training snapshots."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd
import yfinance as yf

from .config import (
    LOOKBACK_YEARS,
    PROJECT_ROOT,
    SNAPSHOT_POINTER,
    SNAPSHOT_ROOT,
    STOCKS,
)

REQUIRED_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_daily_history(frame: pd.DataFrame, ticker: str = "stock") -> pd.DataFrame:
    """Return a sorted OHLCV frame or raise for unsafe/incomplete source data."""
    if frame is None or frame.empty:
        raise ValueError(f"No daily history returned for {ticker}")

    data = frame.copy()
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"{ticker} is missing required columns: {missing}")

    data = data.loc[:, list(REQUIRED_COLUMNS)]
    data.index = pd.to_datetime(data.index)
    if data.index.tz is not None:
        data.index = data.index.tz_convert("Asia/Kolkata").tz_localize(None)
    data.index = data.index.normalize()
    data.index.name = "Date"
    data = data[~data.index.duplicated(keep="last")].sort_index()

    for column in REQUIRED_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if data[list(REQUIRED_COLUMNS)].isna().any().any():
        counts = data[list(REQUIRED_COLUMNS)].isna().sum()
        details = {key: int(value) for key, value in counts.items() if value}
        raise ValueError(f"{ticker} contains missing/non-numeric OHLCV values: {details}")
    if not np.isfinite(data.to_numpy(dtype=np.float64)).all():
        raise ValueError(f"{ticker} contains infinite OHLCV values")
    if (data[["Open", "High", "Low", "Close"]] <= 0).any().any():
        raise ValueError(f"{ticker} contains non-positive adjusted prices")
    if (data["Volume"] < 0).any():
        raise ValueError(f"{ticker} contains negative volume")

    tolerance = 1e-8
    if (data["High"] + tolerance < data[["Open", "Close", "Low"]].max(axis=1)).any():
        raise ValueError(f"{ticker} has a high below its open/close/low")
    if (data["Low"] - tolerance > data[["Open", "Close", "High"]].min(axis=1)).any():
        raise ValueError(f"{ticker} has a low above its open/close/high")
    if len(data) < 500:
        raise ValueError(f"{ticker} has only {len(data)} usable rows; at least 500 are required")
    return data


def download_daily_history(
    ticker: str,
    *,
    years: int = LOOKBACK_YEARS,
    end: pd.Timestamp | None = None,
) -> pd.DataFrame:
    end_date = (pd.Timestamp.now() if end is None else pd.Timestamp(end)).normalize()
    start_date = end_date - pd.DateOffset(years=years)
    raw = yf.download(
        ticker,
        start=start_date.date().isoformat(),
        end=(end_date + timedelta(days=1)).date().isoformat(),
        interval="1d",
        auto_adjust=True,
        actions=False,
        progress=False,
        threads=False,
        timeout=30,
    )
    return validate_daily_history(raw, ticker)


def write_snapshot(
    histories: Mapping[str, pd.DataFrame],
    *,
    output_root: Path = SNAPSHOT_ROOT,
    pointer_path: Path = SNAPSHOT_POINTER,
) -> Path:
    """Atomically publish a new snapshot directory and update its pointer."""
    expected = {stock.ticker for stock in STOCKS}
    if set(histories) != expected:
        missing = sorted(expected - set(histories))
        extra = sorted(set(histories) - expected)
        raise ValueError(f"Snapshot ticker mismatch; missing={missing}, extra={extra}")

    created = _utc_now()
    snapshot_id = created.strftime("%Y%m%dT%H%M%S%fZ")
    output_root.mkdir(parents=True, exist_ok=True)
    final_dir = output_root / snapshot_id
    temp_dir = output_root / f".{snapshot_id}.tmp"
    temp_dir.mkdir()

    try:
        records = []
        for stock in STOCKS:
            data = validate_daily_history(histories[stock.ticker], stock.ticker)
            filename = f"{stock.slug}.csv"
            destination = temp_dir / filename
            data.to_csv(destination, index_label="Date", float_format="%.10f")
            records.append(
                {
                    "ticker": stock.ticker,
                    "slug": stock.slug,
                    "company": stock.name,
                    "file": filename,
                    "rows": int(len(data)),
                    "first_session": data.index.min().date().isoformat(),
                    "last_session": data.index.max().date().isoformat(),
                    "sha256": _sha256(destination),
                }
            )

        manifest = {
            "schema_version": 1,
            "snapshot_id": snapshot_id,
            "created_at": created.isoformat(),
            "source": "yfinance",
            "source_version": getattr(yf, "__version__", "unknown"),
            "pandas_version": pd.__version__,
            "lookback_years": LOOKBACK_YEARS,
            "interval": "1d",
            "auto_adjust": True,
            "actions": False,
            "stocks": records,
        }
        (temp_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        os.replace(temp_dir, final_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise

    manifest_path = final_dir / "manifest.json"
    try:
        published_manifest = str(manifest_path.relative_to(PROJECT_ROOT))
    except ValueError:
        published_manifest = str(manifest_path.resolve())
    pointer = {
        "snapshot_id": snapshot_id,
        "manifest": published_manifest,
    }
    pointer_path.parent.mkdir(parents=True, exist_ok=True)
    temp_pointer = pointer_path.with_suffix(".tmp")
    temp_pointer.write_text(json.dumps(pointer, indent=2), encoding="utf-8")
    os.replace(temp_pointer, pointer_path)
    return final_dir / "manifest.json"


def create_snapshot(years: int = LOOKBACK_YEARS) -> Path:
    histories = {stock.ticker: download_daily_history(stock.ticker, years=years) for stock in STOCKS}
    return write_snapshot(histories)


def resolve_manifest(pointer_path: Path = SNAPSHOT_POINTER) -> Path:
    pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
    path = Path(pointer["manifest"])
    return path if path.is_absolute() else PROJECT_ROOT / path


def load_snapshot(
    pointer_path: Path = SNAPSHOT_POINTER, *, verify_checksums: bool = True
) -> tuple[dict[str, pd.DataFrame], dict]:
    manifest_path = resolve_manifest(pointer_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    histories: dict[str, pd.DataFrame] = {}
    for record in manifest["stocks"]:
        csv_path = manifest_path.parent / record["file"]
        if verify_checksums and _sha256(csv_path) != record["sha256"]:
            raise ValueError(f"Checksum mismatch for {csv_path}")
        frame = pd.read_csv(csv_path, index_col="Date", parse_dates=["Date"])
        histories[record["ticker"]] = validate_daily_history(frame, record["ticker"])
    return histories, manifest


if __name__ == "__main__":
    path = create_snapshot()
    print(f"Published immutable training snapshot: {path}")
