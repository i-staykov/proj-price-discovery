"""Line up one day of one-second bars with a release."""

from __future__ import annotations

import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np

_OPEN_TIME, _CLOSE, _TRADES = 0, 4, 8


def prices_around(
    release_utc: datetime, klines_zip: Path, before: int = 300, after: int = 3600
) -> tuple[np.ndarray, np.ndarray]:
    """Price at each second from -before to +after, and whether a trade happened in that second.

    A bar's close is known when the bar ends, so the price k seconds after the release is the close
    of the bar that opened at k - 1. At k = 0 this is the last price before the release.
    """
    with zipfile.ZipFile(klines_zip) as archive, archive.open(archive.namelist()[0]) as rows:
        opened, close, trades = np.loadtxt(
            rows, delimiter=",", usecols=(_OPEN_TIME, _CLOSE, _TRADES), unpack=True
        )
    # Binance switched from milliseconds to microseconds on 2025-01-01.
    per_second = 1e6 if opened[0] > 1e15 else 1e3
    closed = opened / per_second + 1 - release_utc.timestamp()

    seconds = np.arange(-before, after + 1)
    latest = np.searchsorted(closed, seconds, side="right") - 1
    if latest[0] < 0:
        raise ValueError(f"{klines_zip.name} starts after {release_utc} minus {before} s")
    # Quiet seconds have a bar too, with the old price and zero trades.
    traded = np.isin(seconds, closed[trades > 0])
    return close[latest], traded
