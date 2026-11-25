from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from api.calendar import (
    completed_daily_bars,
    expected_next_session,
    latest_expected_completed_session,
)

IST = ZoneInfo("Asia/Kolkata")


def test_today_bar_is_excluded_until_close_and_grace():
    index = pd.to_datetime(["2026-11-20", "2026-11-23"])
    frame = pd.DataFrame({"Close": [1.0, 2.0]}, index=index)
    during = completed_daily_bars(frame, datetime(2026, 11, 23, 12, 0, tzinfo=IST))
    after = completed_daily_bars(frame, datetime(2026, 11, 23, 16, 1, tzinfo=IST))
    assert list(during.index) == [index[0]]
    assert list(after.index) == list(index)


def test_future_bar_is_always_removed():
    index = pd.to_datetime(["2026-11-20", "2026-11-25"])
    frame = pd.DataFrame({"Close": [1.0, 2.0]}, index=index)
    result = completed_daily_bars(frame, datetime(2026, 11, 23, 17, 0, tzinfo=IST))
    assert list(result.index) == [index[0]]


def test_expected_session_uses_nse_holiday_calendar():
    assert expected_next_session("2026-11-23").date().isoformat() == "2026-11-25"
    latest = latest_expected_completed_session(datetime(2026, 11, 24, 1, 0, tzinfo=IST))
    assert latest.date().isoformat() == "2026-11-23"
