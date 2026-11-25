import pandas as pd
import pytest

from ml.config import STOCKS
from ml.data import load_snapshot, validate_daily_history, write_snapshot


def test_snapshot_round_trip_and_checksum(synthetic_history_factory, tmp_path):
    histories = {
        stock.ticker: synthetic_history_factory(520, seed=index)
        for index, stock in enumerate(STOCKS)
    }
    pointer = tmp_path / "latest.json"
    manifest_path = write_snapshot(
        histories, output_root=tmp_path / "snapshots", pointer_path=pointer
    )
    loaded, manifest = load_snapshot(pointer)

    assert len(loaded) == len(STOCKS)
    assert manifest["auto_adjust"] is True
    assert manifest["lookback_years"] == 10
    pd.testing.assert_frame_equal(
        loaded[STOCKS[0].ticker], histories[STOCKS[0].ticker], check_exact=False, atol=1e-9
    )

    first_csv = manifest_path.parent / manifest["stocks"][0]["file"]
    with first_csv.open("a", encoding="utf-8") as handle:
        handle.write("\n")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        load_snapshot(pointer)


def test_snapshot_requires_complete_watchlist(synthetic_history_factory, tmp_path):
    with pytest.raises(ValueError, match="ticker mismatch"):
        write_snapshot(
            {STOCKS[0].ticker: synthetic_history_factory(520)},
            output_root=tmp_path / "snapshots",
            pointer_path=tmp_path / "latest.json",
        )


def test_validation_rejects_missing_prices(synthetic_history_factory):
    raw = synthetic_history_factory(520)
    raw.iloc[5, raw.columns.get_loc("Close")] = float("nan")
    with pytest.raises(ValueError, match="missing/non-numeric"):
        validate_daily_history(raw, "TEST.NS")


def test_validation_sorts_and_deduplicates(synthetic_history_factory):
    raw = synthetic_history_factory(520)
    duplicated = pd.concat([raw.iloc[::-1], raw.iloc[[-1]]])
    validated = validate_daily_history(duplicated)
    assert validated.index.is_monotonic_increasing
    assert validated.index.is_unique
    assert len(validated) == len(raw)
