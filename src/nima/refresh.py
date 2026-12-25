"""Refresh policy rules: which query dates are due, on which day, and when a pilot ends.

Pure and dependency-free, so storage, orchestration and health reports share one answer.
Completed query dates are not a change-feed cursor. ``nima.intent`` keeps its own frozen
values on purpose: a saved policy must stay readable after these rules move on.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

VERSION = "kimdis-refresh-v1"
TIMEZONE = "Europe/Athens"
DEFAULT_HOUR = 4
CRON = f"0 {DEFAULT_HOUR} * * *"
RECENT_DAYS = 7
PILOT_DAYS = 7


@dataclass(frozen=True)
class Policy:
    start: date
    buyers: tuple[str, ...]
    root: Path
    pilot: bool = False
    hour: int = DEFAULT_HOUR

    @property
    def cron(self) -> str:
        return f"0 {self.hour} * * *"

    def __post_init__(self) -> None:
        if (
            type(self.hour) is not int
            or not 0 <= self.hour <= 23
            or (not self.pilot and self.hour != DEFAULT_HOUR)
        ):
            raise ValueError("policy_hour")
        if (
            not 1 <= len(self.buyers) <= (1 if self.pilot else 10)
            or len(set(self.buyers)) != len(self.buyers)
            or any(not b.isascii() or not b.isdecimal() or int(b) <= 0 for b in self.buyers)
        ):
            raise ValueError("policy_invalid")
        root = self.root.absolute()
        if (
            ".." in root.parts
            or len(str(root)) > 4096
            or root.is_file()
            or any(p.is_symlink() for p in (root, *root.parents))
        ):
            raise ValueError("archive_invalid")
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "buyers", tuple(sorted(self.buyers)))


def business_date(instant: datetime) -> date:
    if instant.utcoffset() is None:
        raise ValueError("timezone_required")
    return instant.astimezone(ZoneInfo(TIMEZONE)).date()


def recent_dates(start: date, day: date) -> tuple[date, ...]:
    """The completed days before ``day`` that every cycle collects again."""
    first = max(start.toordinal(), day.toordinal() - RECENT_DAYS)
    return tuple(date.fromordinal(n) for n in range(first, day.toordinal()))


def pilot_end(start: date) -> date:
    """The last business date on which a pilot runs."""
    return start + timedelta(days=PILOT_DAYS)


def coverage_day(start: date, day: date, *, pilot: bool) -> date:
    """The day before which query dates are expected; a finished pilot expects no more."""
    return min(day, pilot_end(start)) if pilot else day


def select_dates(policy: Policy, day: date, missing: tuple[date, ...]) -> tuple[date, ...]:
    if len(missing) > 7:
        raise ValueError("backlog_limit")
    recent = recent_dates(policy.start, day)
    return tuple(sorted({*recent, *(d for d in missing if policy.start <= d < day)}))


def pilot_dates(start: date, day: date) -> tuple[date, ...]:
    elapsed = (day - start).days
    if not 1 <= elapsed <= PILOT_DAYS:
        return ()
    return tuple(start + timedelta(days=offset) for offset in range(elapsed))
