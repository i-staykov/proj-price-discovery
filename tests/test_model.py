import numpy as np
import pytest

from pricediscovery.model import HORIZONS, LOG_RATE, LOG_STRENGTH, day_tables, fit, half_time, share
from pricediscovery.simulate import simulate_days


def test_half_of_the_move_is_done_at_the_half_time():
    for log_rate in (-10, -5, 0):
        t = half_time(log_rate, 3600)
        assert share(log_rate, t, 3600) == pytest.approx(0.5)


def test_table_matches_brute_force_integration():
    """The formula integrates out size and noise. Do the same integral numerically."""
    t = np.array(HORIZONS, float)
    returns = np.array([[4.0, 9.0, 20.0, 5.0, 60.0]])
    covariance = np.minimum.outer(t, t)
    log_noise = np.linspace(-6, 8, 4001)
    picks = [(200, 10), (260, 25), (300, 30)]

    brute = []
    for i, j in picks:
        x = share(LOG_RATE[i], t, t[-1])
        full = covariance + np.exp(2 * LOG_STRENGTH[j]) * np.outer(x, x)
        distance = returns[0] @ np.linalg.solve(full, returns[0])
        log_p = -len(t) * log_noise - 0.5 * distance * np.exp(-2 * log_noise)
        brute.append(np.trapezoid(np.exp(log_p), log_noise) / np.sqrt(np.linalg.det(full)))

    table = day_tables(returns, HORIZONS)[0]
    formula = np.array([table[i, j] for i, j in picks])
    assert formula / formula[0] == pytest.approx(np.array(brute) / brute[0], rel=1e-6)


def test_fit_finds_a_known_half_time():
    truth = -2.7
    returns = simulate_days(np.random.default_rng(0), truth, 0.5, np.log(50), 0.5)
    median, low, high = fit(returns).half_time()
    assert low < half_time(truth, 3600) < high
    assert high / low < 2


def test_direction_does_not_matter():
    returns = simulate_days(np.random.default_rng(1), -2.7, 0.5, np.log(50), 0.5, days=20)
    flipped = returns * np.random.default_rng(2).choice([-1, 1], (20, 1))
    assert fit(returns).half_time() == pytest.approx(fit(flipped).half_time())
