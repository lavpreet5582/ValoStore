"""UTC store rotation boundaries.

Daily offers reset at a configurable UTC hour; Night Market offers reset
weekly at a configurable UTC weekday+hour. All datetimes are timezone-aware.
"""

from datetime import datetime, timedelta, timezone

from app.core.config import settings

MARKET_TYPES = ("daily", "night_market", "bundles")

# Maximum offers served per market type per rotation.
MARKET_LIMITS = {"daily": 4, "night_market": 6, "bundles": 6}


def _reset_for(market_type: str, now: datetime) -> datetime:
    "Datetime of the most recent reset boundary at or before `now`."""
    if market_type == "night_market":
        # Weekly reset: configured weekday (0=Mon) at configured UTC hour.
        days_back = (now.weekday() - settings.store_night_market_reset_weekday) % 7
        reset = (now - timedelta(days=days_back)).replace(
            hour=settings.store_night_market_reset_hour_utc,
            minute=0,
            second=0,
            microsecond=0,
        )
        if reset > now:
            reset -= timedelta(days=7)
        return reset
    # Daily reset at configured UTC hour.
    reset = now.replace(
        hour=settings.store_daily_reset_hour_utc,
        minute=0,
        second=0,
        microsecond=0,
    )
    if reset > now:
        reset -= timedelta(days=1)
    return reset


def next_reset(market_type: str, now: datetime | None = None) -> datetime:
    """Next upcoming rotation boundary (exclusive)."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    last = _reset_for(market_type, now)
    if market_type == "night_market":
        return last + timedelta(days=7)
    return last + timedelta(days=1)


def current_rotation_id(market_type: str, now: datetime | None = None) -> str:
    """Stable identifier for the rotation containing `now`."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    last = _reset_for(market_type, now)
    if market_type == "night_market":
        iso = last.isocalendar()
        return f"night:{iso.year}-W{iso.week:02d}"
    return f"daily:{last.date().isoformat()}"


def rotation_for_timestamp(market_type: str, ts: datetime) -> str:
    """Rotation id for an arbitrary past timestamp (used by migrations)."""
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return current_rotation_id(market_type, ts)
