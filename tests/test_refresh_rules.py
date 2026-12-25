"""The one set of refresh rules shared by planning, status and health reports."""

from datetime import date, timedelta
from pathlib import Path

import pytest

from nima.refresh import (
    PILOT_DAYS,
    Policy,
    coverage_day,
    pilot_dates,
    pilot_end,
    recent_dates,
    select_dates,
)
from scripts.dependency_graph import DEFAULT_SRC, build_graph

START = date(2026, 12, 1)


def test_the_rules_depend_on_no_other_nima_module() -> None:
    assert build_graph(DEFAULT_SRC)["nima.refresh"] == frozenset()


def test_storage_does_not_depend_on_orchestration() -> None:
    assert not [
        (name, target)
        for name, imported in build_graph(DEFAULT_SRC).items()
        if name.startswith("nima.storage")
        for target in imported
        if target.startswith("nima.orchestration")
    ]


@pytest.mark.parametrize(
    ("elapsed", "expected"),
    [(-1, []), (0, []), (1, [0]), (7, list(range(7))), (8, list(range(1, 8)))],
)
def test_recent_dates_are_the_last_seven_completed_days(elapsed: int, expected: list[int]) -> None:
    due = recent_dates(START, START + timedelta(days=elapsed))
    assert due == tuple(START + timedelta(days=n) for n in expected)


def test_recent_dates_do_not_run_off_the_calendar() -> None:
    assert recent_dates(date.min, date.min) == ()
    assert recent_dates(date.min, date(1, 1, 3)) == (date(1, 1, 1), date(1, 1, 2))


def test_a_pilot_stops_expecting_dates_after_its_last_day() -> None:
    end = pilot_end(START)
    assert end == START + timedelta(days=PILOT_DAYS)
    assert len(pilot_dates(START, end)) == PILOT_DAYS
    assert pilot_dates(START, end + timedelta(days=1)) == ()
    later = end + timedelta(days=30)
    assert coverage_day(START, later, pilot=True) == end
    assert coverage_day(START, START, pilot=True) == START
    assert coverage_day(START, later, pilot=False) == later


def test_gaps_join_the_recent_days_only_inside_the_policy(tmp_path: Path) -> None:
    policy = Policy(START, ("1",), tmp_path)
    day = START + timedelta(days=20)
    outside = (START - timedelta(days=1), day)
    assert select_dates(policy, day, (START, *outside)) == (START, *recent_dates(START, day))
    with pytest.raises(ValueError, match="^backlog_limit$"):
        select_dates(policy, day, tuple(START + timedelta(days=n) for n in range(8)))
