"""Download one day of one-second Bitcoin prices from Binance, once, and verify its checksum."""

import hashlib
import os
import urllib.request
from datetime import date
from pathlib import Path

_CACHE = Path(__file__).resolve().parents[2] / "data/BTCUSDT/1s"
_ARCHIVE = "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1s/"


class ChecksumMismatch(Exception):
    pass


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as resp:
        return resp.read()


def daily_klines(day: date, cache_dir: Path = _CACHE) -> Path:
    name = f"BTCUSDT-1s-{day.isoformat()}.zip"
    cached = cache_dir / name
    if cached.exists():
        return cached

    archive = _download(_ARCHIVE + name)
    expected = _download(_ARCHIVE + name + ".CHECKSUM").decode().split()[0]
    actual = hashlib.sha256(archive).hexdigest()
    if actual != expected:
        raise ChecksumMismatch(f"{name}: expected {expected}, got {actual}")

    # Renaming is atomic, so an interrupted write never looks like a finished download.
    cache_dir.mkdir(parents=True, exist_ok=True)
    unfinished = cached.with_suffix(".part")
    unfinished.write_bytes(archive)
    os.replace(unfinished, cached)
    return cached
