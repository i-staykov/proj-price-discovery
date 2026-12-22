"""Run the analysis: prices in, results/results.json, figures and the README table out."""

from __future__ import annotations

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from pricediscovery import figures
from pricediscovery.align import prices_around
from pricediscovery.calendar import PRIMARY_SAMPLE, load, to_utc
from pricediscovery.ingest import daily_klines
from pricediscovery.model import HORIZONS, fit

ROOT = Path(__file__).resolve().parents[2]
BEFORE, AFTER = 300, 4 * 3600
HOUR = 3600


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


def returns_bp(prices, horizons, baseline_seconds=1):
    """Log returns in basis points (hundredths of a percent) since the release."""
    baseline = prices[:, BEFORE + 1 - baseline_seconds : BEFORE + 1].mean(1, keepdims=True)
    return 1e4 * np.log(prices[:, BEFORE + np.array(horizons)] / baseline)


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


def half_time_row(label, returns, **options):
    median, low, high = fit(returns, **options).half_time()
    return {
        "label": label,
        "days": len(returns),
        "half_time_s": float(median),
        "low_s": float(low),
        "high_s": float(high),
    }


def analyse(prices, traded, types, years, fed_prices, fed_traded, ordinary_prices):
    keep = enough_trading(traded)
    kept, kept_types = prices[keep], types[keep]
    main = returns_bp(kept, HORIZONS)
    main_fit = fit(main)
    seconds = np.unique(np.geomspace(1, HOUR, 60).round().astype(int))

    half_hour, four_hours = (1, 10, 60, 600, 1800), (1, 10, 60, 600, 3600, 14400)
    checks = [
        half_time_row("Main result", main),
        half_time_row("Inflation (CPI) only", main[kept_types == "CPI"]),
        half_time_row("Jobs report only", main[kept_types == "EmploymentSituation"]),
        half_time_row("Window of 30 minutes", returns_bp(kept, half_hour), horizons=half_hour),
        half_time_row("Window of 4 hours", returns_bp(kept, four_hours), horizons=four_hours),
        half_time_row("Start price averaged over 10 s", returns_bp(kept, HORIZONS, 10)),
        half_time_row("Vaguer starting assumption", main, centre_sd=3.0),
        half_time_row("All days, no trading filter", returns_bp(prices, HORIZONS)),
        half_time_row(
            "Fed statements", returns_bp(fed_prices[enough_trading(fed_traded)], HORIZONS)
        ),
    ]
    return {
        "days": {"all": len(keep), "kept": int(keep.sum())},
        "dropped_by_year": dict(sorted(Counter(years[~keep].tolist()).items())),
        "half_times": checks,
        "population": {
            name: main_fit.quantile(i, [0.5, 0.025, 0.975]).tolist()
            for i, name in enumerate(["centre", "spread", "strength", "strength_spread"])
        },
        "share_done": {str(t): main_fit.share(t).tolist() for t in HORIZONS[:-1]},
        "continuation": {
            "release": continuation(main),
            "ordinary": continuation(returns_bp(ordinary_prices[keep], HORIZONS)),
        },
        "seconds": seconds.tolist(),
        "typical_move": {
            "release": typical_move(kept, seconds),
            "ordinary": typical_move(ordinary_prices[keep], seconds),
        },
        "share_curve": main_fit.share(np.geomspace(1, HOUR, 200)).T.tolist(),
    }


def readable(seconds: float) -> str:
    if seconds < 1:
        return "under 1 s"
    return f"{seconds:.1f} s" if seconds < 10 else f"{seconds:.0f} s"


def readme_table(results) -> str:
    lines = ["| Version | Days | Half-time | 95% interval |", "| :-- | --: | --: | :-- |"]
    for row in results["half_times"]:
        middle, low, high = (readable(row[k]) for k in ("half_time_s", "low_s", "high_s"))
        lines.append(f"| {row['label']} | {row['days']} | {middle} | {low} to {high} |")
    return "\n".join(lines)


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
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/results.json").write_text(json.dumps(results, indent=1) + "\n")
    figures.draw(results, ROOT / "figures")

    readme = (ROOT / "README.md").read_text()
    before, rest = readme.split("<!-- results -->")
    after = rest.split("<!-- /results -->")[1]
    block = f"<!-- results -->\n{readme_table(results)}\n<!-- /results -->"
    (ROOT / "README.md").write_text(before + block + after)
    print(readme_table(results))


if __name__ == "__main__":
    main()
