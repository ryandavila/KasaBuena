"""Automation wall clock. Keep fixed offsets on instants for elapsed-time math."""

from datetime import UTC, datetime, timezone
from zoneinfo import ZoneInfo

from .config import get_settings


def local_time(instant: datetime) -> datetime:
    zone = get_settings().kasa_timezone
    if not zone:
        return instant.astimezone()
    local = instant.astimezone(ZoneInfo(zone))
    offset = local.utcoffset()
    assert offset is not None
    return local.astimezone(timezone(offset, local.tzname() or zone))


def local_now() -> datetime:
    return local_time(datetime.now(UTC))


def wall_time(label: datetime) -> datetime:
    """Resolve a naive clock label including its fold, normalizing DST gaps."""
    zone = get_settings().kasa_timezone
    if zone:
        label = label.replace(tzinfo=ZoneInfo(zone))
    return local_time(label.astimezone(UTC))
