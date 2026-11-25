import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture
def synthetic_history_factory():
    def make(rows: int = 700, seed: int = 42) -> pd.DataFrame:
        rng = np.random.default_rng(seed)
        index = pd.bdate_range("2020-01-01", periods=rows)
        steps = np.arange(rows, dtype=float)
        close = 100 * np.exp(0.0002 * steps + 0.025 * np.sin(steps / 17))
        close *= np.exp(rng.normal(0, 0.001, rows))
        open_ = close * (1 + rng.normal(0, 0.002, rows))
        high = np.maximum(open_, close) * 1.01
        low = np.minimum(open_, close) * 0.99
        volume = (1_000_000 + rng.integers(0, 500_000, rows)).astype(float)
        return pd.DataFrame(
            {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
            index=pd.DatetimeIndex(index, name="Date"),
        )

    return make
