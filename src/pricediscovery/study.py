"""Run the analysis: prices in, results/results.json out. Then update figures, README and deck."""

from __future__ import annotations

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from pricediscovery import report
from pricediscovery.align import prices_around
from pricediscovery.calendar import PRIMARY_SAMPLE, load, to_utc
from pricediscovery.ingest import daily_klines
from pricediscovery.model import HORIZONS, fit

ROOT = Path(__file__).resolve().parents[2]
HOUR = 3600
BEFORE, AFTER = 300, 4 * HOUR + 1
EXAMPLE = date(2022, 11, 10)
FLIPS = 200

# Prices barely move in the first second, so the improved model starts its clock after it.
FIRST_MOVE = 1


def ordinary_day(day: date, release_days: set[date]) -> date:
    """The last weekday before a release that has no release itself."""
    day -= timedelta(days=1)
    while day.weekday() > 4 or day in release_days:
        day -= timedelta(days=1)
    return day


def load_prices(days, release_types):
    def one(day, release_type):
        return prices_around(to_utc(day, release_type), daily_klines(day), BEFORE, AFTER)

    with ThreadPoolExecutor(8) as pool:
        prices, traded = zip(*pool.map(one, days, release_types), strict=True)
    return np.array(prices), np.array(traded)


def enough_trading(traded):
    """The preregistered filter: 95% of seconds with a trade, and one in the last minute before."""
    window = traded[:, 1 : BEFORE + HOUR + 1]
    last_minute = traded[:, BEFORE - 59 : BEFORE + 1]
    return (window.mean(1) >= 0.95) & last_minute.any(1)


def returns_bp(prices, horizons, start=0, averaged=1):
    """Log returns in basis points (hundredths of a percent) since `start` seconds after release."""
    zero = BEFORE + start
    baseline = prices[:, zero + 1 - averaged : zero + 1].mean(1, keepdims=True)
    return 1e4 * np.log(prices[:, zero + np.array(horizons)] / baseline)


def continuation(returns):
    """How often the next stretch moves in the direction of the move so far, with 95% intervals."""
    z = 1.96
    rows = []
    for k in range(returns.shape[1] - 1):
        product = returns[:, k] * (returns[:, k + 1] - returns[:, k])
        n = int((product != 0).sum())
        p = float((product > 0).sum() / n)
        middle = (p + z**2 / (2 * n)) / (1 + z**2 / n)
        reach = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
        rows.append({"share": p, "low": float(middle - reach), "high": float(middle + reach)})
    return rows


def typical_move(prices, seconds, seed=0):
    """Median absolute move across days, with a 95% bootstrap interval."""
    moves = np.abs(returns_bp(prices, seconds))
    picks = np.random.default_rng(seed).integers(len(moves), size=(2000, len(moves)))
    resampled = np.array([np.median(moves[p], axis=0) for p in picks])
    low, high = np.quantile(resampled, [0.025, 0.975], axis=0)
    return {"median": np.median(moves, axis=0).tolist(), "low": low.tolist(), "high": high.tolist()}


def both_models(label, prices, horizons=HORIZONS, averaged=1, prior_sd=1.5):
    planned = returns_bp(prices, horizons, averaged=averaged)
    improved = returns_bp(prices, horizons, FIRST_MOVE, averaged)
    return {
        "label": label,
        "days": len(prices),
        "planned": fit(planned, horizons, prior_sd, steady_noise=True).half_time().tolist(),
        "improved": fit(improved, horizons, prior_sd).half_time().tolist(),
    }


def one_flip(seed, planned, improved):
    """Give every stretch of every day a random direction. That keeps how much prices move in each
    stretch, but removes any reaction that carries on from one stretch to the next."""
    signs = np.random.default_rng(seed).choice([-1, 1], planned.shape)

    def flipped(returns):
        return np.cumsum(signs * np.diff(returns, axis=1, prepend=0), axis=1)

    planned_half_time = fit(flipped(planned), steady_noise=True).half_time()[0]
    return float(planned_half_time), fit(flipped(improved)).score


def flip_test(prices):
    planned, improved = returns_bp(prices, HORIZONS), returns_bp(prices, HORIZONS, FIRST_MOVE)
    with ProcessPoolExecutor() as pool:
        flips = pool.map(one_flip, range(FLIPS), [planned] * FLIPS, [improved] * FLIPS)
        planned_half_times, scores = map(np.array, zip(*flips, strict=True))
    score = fit(improved).score
    return {
        "flips": FLIPS,
        "planned_half_times": np.quantile(planned_half_times, [0.5, 0.025, 0.975]).tolist(),
        "real_score": score,
        "best_flipped_score": float(scores.max()),
        "flips_as_good_as_real": int((scores >= score).sum()),
    }


def one_day(prices, day):
    """Percentage change from the last price before the release, for the illustration."""
    seconds = np.arange(-30, 121)
    change = 100 * (prices[BEFORE + seconds] / prices[BEFORE] - 1)
    return {"day": day.isoformat(), "seconds": seconds.tolist(), "change": change.tolist()}


def analyse(prices, traded, types, years, fed_prices, fed_traded, ordinary_prices):
    keep = enough_trading(traded)
    kept, kept_types, ordinary = prices[keep], types[keep], ordinary_prices[keep]
    seconds = np.unique(np.r_[HORIZONS, np.geomspace(1, HOUR, 60).round()]).astype(int)
    curve_seconds = np.geomspace(0.1, HOUR, 200)
    half_hour, four_hours = (1, 10, 60, 600, 1800), (1, 10, 60, 600, 3600, 14400)
    return {
        "days": {"all": len(keep), "kept": int(keep.sum())},
        "dropped_by_year": dict(sorted(Counter(years[~keep].tolist()).items())),
        "half_times": [
            both_models("Main result", kept),
            both_models("Inflation (CPI) only", kept[kept_types == "CPI"]),
            both_models("Jobs reports only", kept[kept_types == "EmploymentSituation"]),
            both_models("30 minutes instead of 1 hour", kept, half_hour),
            both_models("4 hours instead of 1 hour", kept, four_hours),
            both_models("Start price averaged over 10 s", kept, averaged=10),
            both_models("Vaguer starting assumption", kept, prior_sd=3.0),
            both_models("All days, no trading filter", prices),
            both_models("Fed statements instead", fed_prices[enough_trading(fed_traded)]),
        ],
        "flip_test": flip_test(kept),
        "continuation": {
            "release": continuation(returns_bp(kept, HORIZONS)),
            "ordinary": continuation(returns_bp(ordinary, HORIZONS)),
        },
        "continuation_2_to_10s": {
            "release": continuation(returns_bp(kept, (2, 10)))[0],
            "ordinary": continuation(returns_bp(ordinary, (2, 10)))[0],
        },
        "seconds": seconds.tolist(),
        "typical_move": {
            "release": typical_move(kept, seconds),
            "ordinary": typical_move(ordinary, seconds),
        },
        "curve_seconds": (curve_seconds + FIRST_MOVE).tolist(),
        "curve": fit(returns_bp(kept, HORIZONS, FIRST_MOVE)).share(curve_seconds).tolist(),
    }


def main() -> None:
    releases = load()
    release_days = {r.date for r in releases}
    primary = [r for r in releases if r.release_type in PRIMARY_SAMPLE]
    fed = [r for r in releases if r.release_type == "FOMC"]
    days, types = [r.date for r in primary], [r.release_type for r in primary]

    prices, traded = load_prices(days, types)
    fed_prices, fed_traded = load_prices([r.date for r in fed], ["FOMC"] * len(fed))
    ordinary_prices, _ = load_prices([ordinary_day(d, release_days) for d in days], types)

    years = np.array([d.year for d in days])
    results = analyse(
        prices, traded, np.array(types), years, fed_prices, fed_traded, ordinary_prices
    )
    results["example"] = one_day(prices[days.index(EXAMPLE)], EXAMPLE)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/results.json").write_text(json.dumps(results, indent=1) + "\n")
    report.write(ROOT)


if __name__ == "__main__":
    main()
