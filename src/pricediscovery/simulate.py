"""Check the model on made-up data where the true half-time is known.

Each simulated study draws its population from the model's priors, creates 212 days of returns and
fits them. A sound 95% interval contains the truth in about 95 of 100 studies.
"""

from __future__ import annotations

import numpy as np

from pricediscovery.model import HORIZONS, fit, half_time, share

STUDIES = 100
DAYS = 212


def simulate_days(rng, centre, spread, strength, strength_spread, days=DAYS) -> np.ndarray:
    t = np.array(HORIZONS, float)
    noise_level = np.exp(rng.normal(np.log(1.2), 0.75, days))
    relative_size = np.exp(rng.normal(strength, strength_spread, days))
    size = rng.normal(0, relative_size * noise_level)
    log_rate = rng.normal(centre, spread, days)
    steps = rng.normal(size=(days, len(t))) * np.sqrt(np.diff(t, prepend=0))
    signal = size[:, None] * share(log_rate[:, None], t, t[-1])
    return signal + noise_level[:, None] * steps.cumsum(1)


def studies_covered(studies=STUDIES) -> int:
    covered = 0
    for seed in range(studies):
        rng = np.random.default_rng([2026, seed])
        centre = rng.normal(-2.7, 1.5)
        returns = simulate_days(
            rng, centre, abs(rng.normal()), rng.normal(np.log(30), 1), abs(rng.normal())
        )
        _, low, high = fit(returns).half_time()
        covered += low <= half_time(centre, HORIZONS[-1]) <= high
    return covered


if __name__ == "__main__":
    print(f"{studies_covered()} of {STUDIES} intervals contain the true half-time")
