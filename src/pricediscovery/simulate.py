"""Check the model on made-up data where the true half-time is known.

A sound 95% interval contains the truth in about 95 of 100 made-up studies.
"""

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pricediscovery.model import HORIZONS, NOISE_PRIOR, fit, half_time, noise_scale, share

RESULT = Path(__file__).resolve().parents[2] / "results/simulation.json"
STUDIES = 100
DAYS = 135


def simulate_days(rng, centre, spread, strength, strength_spread, noise=(0, 1), days=DAYS):
    t = np.array(HORIZONS, float)
    level = np.exp(rng.normal(np.log(1.2), 0.75, days))
    size = rng.normal(0, np.exp(rng.normal(strength, strength_spread, days)) * level)
    log_rate = rng.normal(centre, spread, days)
    steps = rng.normal(size=(days, len(t))) * np.sqrt(np.diff(t, prepend=0))
    steps *= noise_scale(HORIZONS, *noise)
    signal = size[:, None] * share(log_rate[:, None], t, t[-1])
    return signal + level[:, None] * steps.cumsum(1)


def any_market(seed):
    """Everything drawn from the assumptions the model starts with."""
    rng = np.random.default_rng([1, seed])
    centre = rng.normal(-2.7, 1.5)
    population = abs(rng.normal()), rng.normal(np.log(30), 1), abs(rng.normal())
    return centre, simulate_days(rng, centre, *population, np.exp(rng.normal(NOISE_PRIOR, 1.5)))


def market_like_ours(seed):
    """Speed, size and noise close to what the real days show."""
    rng = np.random.default_rng([2, seed])
    return -1.0, simulate_days(rng, -1.0, 1.9, 2.8, 0.2, (6, 60))


def slow_study(days, seed):
    """Upper end of the interval when the true half-time is one minute after the clock starts."""
    rng = np.random.default_rng([3, days, seed])
    returns = simulate_days(rng, np.log(np.log(2) / 60), 1.9, 2.8, 0.2, (6, 60), days)
    return fit(returns).half_time()[2]


def verdict(study, seed) -> str:
    centre, returns = study(seed)
    truth = half_time(centre, HORIZONS[-1])
    _, low, high = fit(returns).half_time()
    return "too_fast" if high < truth else "too_slow" if low > truth else "covered"


def main() -> None:
    result = {"studies": STUDIES}
    with ProcessPoolExecutor() as pool:
        for study in (any_market, market_like_ours):
            verdicts = pool.map(verdict, [study] * STUDIES, range(STUDIES))
            result[study.__name__] = Counter(verdicts)
        # The unseen test has 8 and 58 days. Its longest interval ends about 11 s after the release.
        result["slow_but_interval_below_11_s"] = {
            str(days): int(
                sum(np.array(list(pool.map(slow_study, [days] * STUDIES, range(STUDIES)))) < 10)
            )
            for days in (8, 58)
        }
    RESULT.parent.mkdir(exist_ok=True)
    RESULT.write_text(json.dumps(result, indent=1) + "\n")
    print(result)


if __name__ == "__main__":
    main()
