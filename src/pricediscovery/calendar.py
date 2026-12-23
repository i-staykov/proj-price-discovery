"""Release dates, and the moment of each release in UTC."""

import csv
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import NamedTuple
from zoneinfo import ZoneInfo

_DATES = Path(__file__).parent / "release_calendar.csv"
_NEW_YORK = ZoneInfo("America/New_York")
_RELEASE_TIME = {"CPI": time(8, 30), "EmploymentSituation": time(8, 30), "FOMC": time(14, 0)}


class Release(NamedTuple):
    date: date
    release_type: str


def to_utc(day: date, release_type: str) -> datetime:
    local = datetime.combine(day, _RELEASE_TIME[release_type], tzinfo=_NEW_YORK)
    return local.astimezone(UTC)


def load() -> list[Release]:
    with _DATES.open(newline="") as f:
        rows = csv.DictReader(f)
        return sorted(Release(date.fromisoformat(r["date"]), r["release_type"]) for r in rows)
