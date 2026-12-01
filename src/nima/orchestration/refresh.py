"""Pure, versioned policy and bounded query-date selection; not a change-feed cursor."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from nima.ingestion.config import PILOT_DAYS

VERSION = "kimdis-refresh-v1"
TIMEZONE = "Europe/Athens"
DEFAULT_HOUR = 4
CRON = f"0 {DEFAULT_HOUR} * * *"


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


def select_dates(policy: Policy, day: date, missing: tuple[date, ...]) -> tuple[date, ...]:
    if len(missing) > 7:
        raise ValueError("backlog_limit")
    recent = {day - timedelta(days=n) for n in range(1, 8) if day.toordinal() > n}
    return tuple(sorted(d for d in recent.union(missing) if policy.start <= d < day))


def pilot_dates(start: date, day: date) -> tuple[date, ...]:
    elapsed = (day - start).days
    if not 1 <= elapsed <= PILOT_DAYS:
        return ()
    return tuple(start + timedelta(days=offset) for offset in range(elapsed))
