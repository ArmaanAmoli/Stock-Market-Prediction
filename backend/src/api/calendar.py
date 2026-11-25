"""NSE session helpers; calendar dates are expectations, not exchange guarantees."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import pandas_market_calendars as mcal

IST = ZoneInfo("Asia/Kolkata")
NSE_CALENDAR = mcal.get_calendar("XNSE")
CLOSE_GRACE = timedelta(minutes=30)


def _now_ist(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(IST)
    if now.tzinfo is None:
        return now.replace(tzinfo=IST)
    return now.astimezone(IST)


def completed_daily_bars(frame: pd.DataFrame, now: datetime | None = None) -> pd.DataFrame:
    """Drop future rows and today's bar until the close plus a provider-settling grace."""
    current = _now_ist(now)
    today = current.date()
    data = frame.copy()
    dates = pd.to_datetime(data.index).date
    keep = dates < today
    if today in dates:
        try:
            close = NSE_CALENDAR.schedule(start_date=today, end_date=today).iloc[0]["market_close"].to_pydatetime()
        except (IndexError, KeyError):
            close = datetime.combine(today, time(15, 30), tzinfo=IST)
        if current >= close.astimezone(IST) + CLOSE_GRACE:
            keep |= dates == today
    return data.loc[keep]


def expected_next_session(session: pd.Timestamp | datetime | str) -> pd.Timestamp:
    start = pd.Timestamp(session).date() + timedelta(days=1)
    schedule = NSE_CALENDAR.schedule(start_date=start, end_date=start + timedelta(days=20))
    if schedule.empty:
        raise ValueError("NSE calendar has no expected session in the next 20 days")
    return pd.Timestamp(schedule.index[0]).tz_localize(None)


def latest_expected_completed_session(now: datetime | None = None) -> pd.Timestamp:
    current = _now_ist(now)
    start = current.date() - timedelta(days=35)
    schedule = NSE_CALENDAR.schedule(start_date=start, end_date=current.date())
    completed = []
    for session, row in schedule.iterrows():
        close = row["market_close"].to_pydatetime().astimezone(IST) + CLOSE_GRACE
        if current >= close:
            completed.append(pd.Timestamp(session).tz_localize(None))
    if not completed:
        raise ValueError("No recently completed NSE session found")
    return completed[-1]
