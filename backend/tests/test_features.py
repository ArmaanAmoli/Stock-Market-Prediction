import numpy as np
import pandas as pd
import pandas.testing as pdt

from ml.config import FEATURE_COLUMNS
from ml.features import latest_completed_features, make_feature_frame, make_training_dataset


def test_training_target_is_next_observed_session(synthetic_history_factory):
    raw = synthetic_history_factory()
    dataset = make_training_dataset(raw)
    row = dataset.iloc[100]
    session = dataset.index[100]
    position = raw.index.get_loc(session)

    assert row["target_date"] == raw.index[position + 1]
    assert row["base_close"] == raw.iloc[position]["Close"]
    assert row["target_close"] == raw.iloc[position + 1]["Close"]
    assert np.isclose(
        row["target_log_return"],
        np.log(raw.iloc[position + 1]["Close"] / raw.iloc[position]["Close"]),
    )
    assert dataset["target_date"].iloc[-1] == raw.index[-1]


def test_features_do_not_change_when_only_future_is_modified(synthetic_history_factory):
    raw = synthetic_history_factory()
    cutoff = raw.index[500]
    changed = raw.copy()
    future = changed.index > cutoff
    changed.loc[future, "Close"] *= 1.8
    changed.loc[future, "Open"] *= 1.8
    changed.loc[future, "High"] *= 1.8
    changed.loc[future, "Low"] *= 1.8

    pdt.assert_frame_equal(
        make_feature_frame(raw).loc[:cutoff],
        make_feature_frame(changed).loc[:cutoff],
        check_exact=False,
        rtol=1e-12,
        atol=1e-12,
    )


def test_training_dataset_has_complete_ordered_finite_features(synthetic_history_factory):
    dataset = make_training_dataset(synthetic_history_factory())
    assert list(dataset.columns[: len(FEATURE_COLUMNS)]) == list(FEATURE_COLUMNS)
    assert not dataset[list(FEATURE_COLUMNS)].isna().any().any()
    assert np.isfinite(dataset[list(FEATURE_COLUMNS)].to_numpy()).all()
    assert dataset.index.is_monotonic_increasing
    assert dataset.index.is_unique


def test_latest_features_use_last_complete_row(synthetic_history_factory):
    raw = synthetic_history_factory()
    session, row, close = latest_completed_features(raw)
    assert session == raw.index[-1]
    assert close == raw["Close"].iloc[-1]
    assert list(row.columns) == list(FEATURE_COLUMNS)
    assert row.index[0] == session
