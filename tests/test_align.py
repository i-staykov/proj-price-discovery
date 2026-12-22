import zipfile
from datetime import UTC, datetime

import numpy as np
import pytest

from pricediscovery.align import prices_around

RELEASE = datetime(2024, 6, 12, 12, 30, tzinfo=UTC)


def _write(path, bars, release=RELEASE, per_second=1_000):
    """bars: {second the bar opens, relative to the release: (close, trades)}"""
    start = round(release.timestamp())
    lines = [
        f"{(start + s) * per_second},0,0,0,{close},0,0,0,{trades},0,0,0"
        for s, (close, trades) in sorted(bars.items())
    ]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("bars.csv", "\n".join(lines))
    return path


def _jump_at_release():
    return {s: (100.0 if s < 0 else 110.0, 1) for s in range(-5, 5)}


@pytest.mark.parametrize(
    ("release", "per_second"),
    [(RELEASE, 1_000), (datetime(2025, 1, 10, 13, 30, tzinfo=UTC), 1_000_000)],
)
def test_a_jump_in_the_release_second_shows_up_after_one_second(tmp_path, release, per_second):
    path = _write(tmp_path / "day.zip", _jump_at_release(), release, per_second)
    price, _ = prices_around(release, path, before=3, after=3)
    assert price.tolist() == [100, 100, 100, 100, 110, 110, 110]  # seconds -3 to 3


def test_quiet_and_missing_seconds_keep_the_old_price_and_count_as_untraded(tmp_path):
    bars = _jump_at_release()
    bars[1] = (110.0, 0)
    del bars[2]
    price, traded = prices_around(RELEASE, _write(tmp_path / "day.zip", bars), before=0, after=4)
    assert price.tolist() == [100, 110, 110, 110, 110]
    assert traded.tolist() == [True, True, False, False, True]


def test_a_file_that_starts_too_late_is_an_error(tmp_path):
    path = _write(tmp_path / "day.zip", {s: (100.0, 1) for s in range(5)})
    with pytest.raises(ValueError, match="starts after"):
        prices_around(RELEASE, path, before=0, after=3)


def test_order_of_rows_is_chronological(tmp_path):
    price, _ = prices_around(
        RELEASE, _write(tmp_path / "day.zip", _jump_at_release()), before=2, after=2
    )
    assert np.all(np.diff(price) >= 0)
