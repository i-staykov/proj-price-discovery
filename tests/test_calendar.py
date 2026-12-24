from collections import Counter
from datetime import UTC, date, datetime

import pytest

from pricediscovery.calendar import UNSEEN_DATES, load, to_utc
from pricediscovery.study import ordinary_day


@pytest.mark.parametrize(
    ("day", "release_type", "utc_hour_and_minute"),
    [
        (date(2021, 3, 12), "CPI", (13, 30)),  # winter time, two days before the change
        (date(2021, 3, 15), "CPI", (12, 30)),  # summer time, one day after it
        (date(2024, 1, 31), "FOMC", (19, 0)),
    ],
)
def test_new_york_time_converts_to_utc(day, release_type, utc_hour_and_minute):
    expected = datetime(day.year, day.month, day.day, *utc_hour_and_minute, tzinfo=UTC)
    assert to_utc(day, release_type) == expected


def test_number_of_releases():
    counts = Counter(r.release_type for r in load())
    assert counts == {"CPI": 106, "EmploymentSituation": 106, "FOMC": 71}


def test_no_release_type_appears_twice_in_a_month():
    months = Counter((r.release_type, r.date.year, r.date.month) for r in load())
    assert max(months.values()) == 1


def test_releases_cancelled_by_the_2025_shutdown_are_missing():
    months = {(r.release_type, r.date.year, r.date.month) for r in load()}
    assert ("CPI", 2025, 11) not in months
    assert ("EmploymentSituation", 2025, 10) not in months


def test_unseen_days_were_not_used_before():
    release_days = {r.date for r in load()}
    ordinary = {ordinary_day(r.date, release_days) for r in load() if r.release_type != "FOMC"}
    unseen = load(UNSEEN_DATES)
    assert Counter(r.release_type for r in unseen) == {
        "PPI": 82,
        "CPI": 5,
        "EmploymentSituation": 5,
    }
    assert not {r.date for r in unseen} & (release_days | ordinary)
