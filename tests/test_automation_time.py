from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from api import config, scheduler, vacation
from api.config import Settings
from api.local_time import local_time
from api.routers import schedules
from api.schemas import VacationConfig


@pytest.fixture(autouse=True)
def eastern(monkeypatch):
    monkeypatch.setattr(
        config, "_settings", Settings(_env_file=None, kasa_timezone="America/New_York")
    )


def test_invalid_zone_rejected():
    with pytest.raises(ValidationError, match="KASA_TIMEZONE"):
        Settings(_env_file=None, kasa_timezone="Not/AZone")


def test_gap_skips_weekly_rule_and_rejects_nonexistent_one_shot():
    before = local_time(datetime(2026, 3, 8, 6, 59, tzinfo=UTC))
    assert before.hour == 1
    after = local_time(before + timedelta(minutes=1))
    assert scheduler.minutes_to_evaluate(before, after)[0].hour == 3
    rule = {"kind": "fixed_time", "enabled": True, "days": [6], "time": "02:30"}
    upcoming = scheduler.next_run(rule, before)
    assert upcoming is not None
    assert upcoming.isoformat() == "2026-03-15T02:30:00-04:00"
    with pytest.raises(schedules.HTTPException, match="does not exist"):
        schedules._reject_unfireable_rule("once", "2026-03-08T02:30")


def test_fold_does_not_repeat_an_already_fired_rule():
    first = local_time(datetime(2026, 11, 1, 5, 30, tzinfo=UTC))
    rule = {"kind": "fixed_time", "enabled": True, "days": [6], "time": "01:30"}
    later = first + timedelta(minutes=5)
    repeat = scheduler.next_run(rule, later)
    assert repeat is not None and repeat.isoformat() == "2026-11-01T01:30:00-05:00"
    upcoming = scheduler.next_run(
        {**rule, "last_fired": {"ts": first.timestamp()}}, later
    )
    assert upcoming is not None and upcoming.day == 8
    assert scheduler._fired_at_this_label_recently(
        {**rule, "last_fired": {"ts": first.timestamp()}}, first
    )


@pytest.mark.parametrize("kind", ["sunrise", "sunset"])
def test_solar_preview_matches_scheduler(kind):
    now = local_time(datetime(2026, 6, 1, tzinfo=UTC))
    location = (40.71, -74.0)
    rule = {"kind": kind, "enabled": True, "days": [0], "offset_minutes": 300}
    assert scheduler.next_run(rule, now) is None
    upcoming = scheduler.next_run(rule, now, location=location)
    assert upcoming is not None and upcoming > now
    assert scheduler.rule_due_at(rule, upcoming, location=location)


def test_once_and_vacation_use_the_same_clock():
    now = local_time(datetime(2026, 7, 2, 0, 30, tzinfo=UTC))
    rule = {"kind": "once", "enabled": True, "at": "2026-07-01T21:00"}
    start = vacation._window_start(VacationConfig(start_time="21:00"), now.date(), None)
    assert start.isoformat() == "2026-07-01T21:00:00-04:00"
    assert scheduler.next_run(rule, now) == start
    assert scheduler.next_run(rule, start + timedelta(minutes=1)) is None
    assert scheduler.next_run({**rule, "enabled": False}, now) is None
