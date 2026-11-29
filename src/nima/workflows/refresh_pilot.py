"""Fixed scope of the first live KIMDIS refresh observation."""

from datetime import date, timedelta

from nima.ingestion.config import Limits

PILOT_VERSION = "kimdis-refresh-pilot-v1"
PILOT_DAYS = 7
PILOT_LIMITS = Limits(max_pages=2, max_attempts=1)
PILOT_ATTEMPTS = sum(range(1, PILOT_DAYS + 1)) * PILOT_LIMITS.max_pages


def pilot_dates(start: date, day: date) -> tuple[date, ...]:
    elapsed = (day - start).days
    if not 1 <= elapsed <= PILOT_DAYS:
        return ()
    return tuple(start + timedelta(days=offset) for offset in range(elapsed))
