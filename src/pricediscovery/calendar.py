"""Release dates, and the moment of each release in UTC."""

import csv
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import NamedTuple
from zoneinfo import ZoneInfo

DATES = Path(__file__).parent / "release_calendar.csv"
UNSEEN_DATES = Path(__file__).parent / "unseen_calendar.csv"
_NEW_YORK = ZoneInfo("America/New_York")
_RELEASE_TIME = {
    "CPI": time(8, 30),
    "EmploymentSituation": time(8, 30),
    "PPI": time(8, 30),
    "FOMC": time(14, 0),
}


class Release(NamedTuple):
    date: date
    release_type: str


def to_utc(day: date, release_type: str) -> datetime:
    local = datetime.combine(day, _RELEASE_TIME[release_type], tzinfo=_NEW_YORK)
    return local.astimezone(UTC)


def load(path: Path = DATES) -> list[Release]:
    with path.open(newline="") as f:
        rows = csv.DictReader(f)
        return sorted(Release(date.fromisoformat(r["date"]), r["release_type"]) for r in rows)
