"""Test the finished model on releases that were not used to build it.

The rules are in PREREGISTRATION.md and were published before any of these prices were opened.
"""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from pricediscovery.calendar import UNSEEN_DATES, load
from pricediscovery.model import HORIZONS, fit
from pricediscovery.study import (
    CLOCK_START,
    FLIPS,
    ROOT,
    direct_share,
    enough_trading,
    flip,
    load_prices,
    returns_bp,
)

GROUPS = {
    "New CPI and jobs reports": ("CPI", "EmploymentSituation"),
    "Producer price reports (PPI)": ("PPI",),
}
MOST_ALLOWED = 10


def fit_or_none(returns, seed=None):
    try:
        return fit(returns if seed is None else flip(returns, seed))
    except (RuntimeError, np.linalg.LinAlgError):
        return None


def check_group(returns):
    """A flipped version that cannot be fitted counts against the model."""
    real = fit_or_none(returns)
    if real is None:
        return {"half_time": None, "flips_as_good": None, "passed": False}
    with ProcessPoolExecutor() as pool:
        flips = list(pool.map(fit_or_none, [returns] * FLIPS, range(FLIPS)))
    as_good = sum(f is None or f.score >= real.score for f in flips)
    return {
        "half_time": (CLOCK_START + real.half_time()).tolist(),
        "flipped_half_time": float(
            np.median([CLOCK_START + f.half_time()[0] for f in flips if f is not None])
        ),
        "flips_as_good": as_good,
        "flips_not_fitted": sum(f is None for f in flips),
        "passed": as_good <= MOST_ALLOWED,
    }


def main() -> None:
    results = {}
    for name, types in GROUPS.items():
        releases = [r for r in load(UNSEEN_DATES) if r.release_type in types]
        prices, traded = load_prices([r.date for r in releases], [r.release_type for r in releases])
        kept = prices[enough_trading(traded)]
        results[name] = {
            "days": {"all": len(prices), "kept": len(kept)},
            **check_group(returns_bp(kept, HORIZONS, CLOCK_START)),
            "direct_share": direct_share(kept),
        }
        print(name, {k: v for k, v in results[name].items() if k != "direct_share"})
    (ROOT / "results/unseen.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
