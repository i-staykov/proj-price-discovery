"""Run the analysis: prices in, results/results.json out. Then update figures, README and deck."""

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from pricediscovery import report
from pricediscovery.align import prices_around
from pricediscovery.calendar import load, to_utc
from pricediscovery.ingest import daily_klines
from pricediscovery.model import HORIZONS, LOG_RATE, PLANNED_HORIZONS, fit, half_time, share

ROOT = Path(__file__).resolve().parents[2]
HOUR = 3600
BEFORE, AFTER = 300, 4 * HOUR + 1
EXAMPLE = date(2022, 11, 10)
FLIPS = 200

# Prices barely move in the first second, so the improved model starts its clock after it. Its
# half-times are still reported in seconds after the release.
CLOCK_START = 1
OTHER_STARTS = (0, 2, 3, 4, 5)

# From the planned model to the improved one, one change at a time.
STEPS = [
    {"label": "First model", "horizons": PLANNED_HORIZONS, "start": 0, "steady": True},
    {"label": "+ clock starts after 1 s", "horizons": PLANNED_HORIZONS, "start": 1, "steady": True},
    {"label": "+ noise fades over time", "horizons": PLANNED_HORIZONS, "start": 1, "steady": False},
    {"label": "+ 13 prices per day, not 5", "horizons": HORIZONS, "start": 1, "steady": False},
]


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


def direct_share(prices, seconds=(2, 3, 5, 10, 30, 60), end=300):
    """Share of the five-minute move done after t seconds, without the model: one over the slope of
    the five-minute move on the move after t seconds. With 95% bootstrap intervals over days."""
    returns = returns_bp(prices, (*seconds, end))

    def shares(r):
        return (r[:, :-1] ** 2).sum(0) / (r[:, :-1] * r[:, -1:]).sum(0)

    picks = np.random.default_rng(0).integers(len(returns), size=(2000, len(returns)))
    low, high = np.quantile([shares(returns[p]) for p in picks], [0.025, 0.975], axis=0)
    return {
        "seconds": list(seconds),
        "share": shares(returns).tolist(),
        "low": low.tolist(),
        "high": high.tolist(),
        "moves": (returns / 100).tolist(),
    }


def speed_curves(returns, result, every=15):
    """How probable each half-time is, for some single days and for all days together."""
    log_rate = LOG_RATE[(LOG_RATE > -7) & (LOG_RATE < 2)]
    days = result.probability_by_day(returns)[:, (LOG_RATE > -7) & (LOG_RATE < 2)]
    together = np.exp(-0.5 * ((log_rate - result.log_rate) / result.log_rate_sd) ** 2)
    return {
        "half_times": (CLOCK_START + half_time(log_rate, HOUR)).tolist(),
        "days": (days / days.max(1, keepdims=True))[::every].tolist(),
        "together": together.tolist(),
    }


def typical_move(prices, seconds):
    """Median absolute move across days, with a 95% bootstrap interval."""
    moves = np.abs(returns_bp(prices, seconds))
    picks = np.random.default_rng(0).integers(len(moves), size=(2000, len(moves)))
    resampled = np.array([np.median(moves[p], axis=0) for p in picks])
    low, high = np.quantile(resampled, [0.025, 0.975], axis=0)
    return {"median": np.median(moves, axis=0).tolist(), "low": low.tolist(), "high": high.tolist()}


def improved_half_time(
    prices, horizons=HORIZONS, averaged=1, prior_sd=1.5, clock_start=CLOCK_START, steady=False
):
    returns = returns_bp(prices, horizons, clock_start, averaged)
    return (clock_start + fit(returns, horizons, prior_sd, steady).half_time()).tolist()


def both_models(label, prices, until=HOUR, averaged=1, prior_sd=1.5):
    planned, improved = (
        tuple(t for t in horizons if t < until) + (until,)
        for horizons in (PLANNED_HORIZONS, HORIZONS)
    )
    returns = returns_bp(prices, planned, averaged=averaged)
    return {
        "label": label,
        "days": len(prices),
        "planned": fit(returns, planned, prior_sd, steady_noise=True).half_time().tolist(),
        "improved": improved_half_time(prices, improved, averaged, prior_sd),
    }


def improved_only(label, prices, **choices):
    row = {"label": label, "days": len(prices), "planned": None}
    return row | {"improved": improved_half_time(prices, **choices)}


def flip(returns, seed):
    """Give every stretch of every day a random direction. That keeps how much prices move in each
    stretch, but removes any reaction that carries on from one stretch to the next."""
    signs = np.random.default_rng(seed).choice([-1, 1], returns.shape)
    return np.cumsum(signs * np.diff(returns, axis=1, prepend=0), axis=1)


def one_fit(returns, step, seed=None):
    if seed is not None:
        returns = flip(returns, seed)
    result = fit(returns, step["horizons"], steady_noise=step["steady"])
    return step["start"] + result.half_time()[0], result.score, result.log_likelihood


def flip_test(prices):
    """Fit every step to the real days and to flipped versions of them."""
    rows = []
    with ProcessPoolExecutor() as pool:
        for step in STEPS:
            returns = returns_bp(prices, step["horizons"], step["start"])
            half_time, score, log_likelihood = one_fit(returns, step)
            flips = pool.map(one_fit, [returns] * FLIPS, [step] * FLIPS, range(FLIPS))
            half_times, scores, _ = np.array(list(flips)).T
            rows.append(
                {
                    "label": step["label"],
                    "half_time": half_time,
                    "score": score,
                    "log_likelihood": log_likelihood,
                    "flipped_half_time": float(np.median(half_times)),
                    "flips_as_slow": int((half_times >= half_time).sum()),
                    "flips_as_good": int((scores >= score).sum()),
                    "flipped_scores": scores.tolist(),
                }
            )
    return rows


def pattern(prices, day, half_times=(3, 20)):
    """How well the moves of one day line up with what a fast and a slow reaction predict."""
    t = np.array(PLANNED_HORIZONS, float)
    unit = np.sqrt(np.diff(t, prepend=0))
    moves = np.diff(returns_bp(prices[None, :], PLANNED_HORIZONS)[0], prepend=0) / unit
    result = {"day": day.isoformat(), "moves": moves.tolist(), "speeds": []}
    for half in half_times:
        predicted = np.diff(share(np.log(np.log(2) / half), t, HOUR), prepend=0) / unit
        match = (predicted @ moves) / (predicted @ predicted)
        rho2 = (predicted @ moves) ** 2 / (predicted @ predicted) / (moves @ moves)
        scaled = (match * predicted).tolist()
        result["speeds"].append({"half_time": half, "predicted": scaled, "rho2": float(rho2)})
    return result


def one_day(prices, day):
    """Percentage change from the last price before the release, for the illustration."""
    seconds = np.arange(-30, HOUR + 1)
    change = 100 * (prices[BEFORE + seconds] / prices[BEFORE] - 1)
    stretches = returns_bp(prices[None, :], PLANNED_HORIZONS)
    return {
        "day": day.isoformat(),
        "seconds": seconds.tolist(),
        "change": change.tolist(),
        "at_horizons": (stretches[0] / 100).tolist(),
        "flipped": (flip(stretches, seed=5)[0] / 100).tolist(),
    }


def analyse(prices, traded, types, years, fed_prices, fed_traded, ordinary_prices):
    keep = enough_trading(traded)
    kept, kept_types, ordinary = prices[keep], types[keep], ordinary_prices[keep]
    seconds = np.unique(np.r_[PLANNED_HORIZONS, np.geomspace(1, HOUR, 60).round()]).astype(int)
    curve_seconds = np.geomspace(0.1, HOUR, 200)
    improved_returns = returns_bp(kept, HORIZONS, CLOCK_START)
    improved = fit(improved_returns)
    return {
        "days": {"all": len(keep), "kept": int(keep.sum())},
        "kept_by_year": dict(sorted(Counter(years[keep].tolist()).items())),
        "dropped_by_year": dict(sorted(Counter(years[~keep].tolist()).items())),
        "half_times": [
            both_models("Main result", kept),
            both_models("Inflation (CPI) only", kept[kept_types == "CPI"]),
            both_models("Jobs reports only", kept[kept_types == "EmploymentSituation"]),
            both_models("30 minutes instead of 1 hour", kept, until=HOUR // 2),
            both_models("4 hours instead of 1 hour", kept, until=4 * HOUR),
            both_models("Start price averaged over 10 s", kept, averaged=10),
            both_models("Wider prior on the speed", kept, prior_sd=3.0),
            both_models("All days, no trading filter", prices),
            both_models("Fed rate decisions instead", fed_prices[enough_trading(fed_traded)]),
            improved_only("Equal noise all hour", kept, steady=True),
            improved_only("5 prices per day, not 13", kept, horizons=PLANNED_HORIZONS),
            *(
                improved_only(f"Clock starts after {start} s, not 1 s", kept, clock_start=start)
                for start in OTHER_STARTS
            ),
        ],
        "flip_test": flip_test(kept),
        "continuation": {
            "release": continuation(returns_bp(kept, PLANNED_HORIZONS)),
            "ordinary": continuation(returns_bp(ordinary, PLANNED_HORIZONS)),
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
        "curve_seconds": (curve_seconds + CLOCK_START).tolist(),
        "curve": improved.share(curve_seconds).tolist(),
        "across_days": (CLOCK_START + improved.half_time_across_days()).tolist(),
        "noise_start": float(np.sqrt(1 + improved.extra_noise)),
        "noise_decay": improved.noise_decay,
        "direct_share": direct_share(kept),
        "speed_curves": speed_curves(improved_returns, improved),
    }


def main() -> None:
    releases = load()
    release_days = {r.date for r in releases}
    primary = [r for r in releases if r.release_type != "FOMC"]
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
    results["pattern"] = pattern(prices[days.index(EXAMPLE)], EXAMPLE)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/results.json").write_text(json.dumps(results, indent=1) + "\n")
    report.write(ROOT)


if __name__ == "__main__":
    main()
