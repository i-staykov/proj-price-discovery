import numpy as np
import pytest

from pricediscovery.model import (
    HORIZONS,
    LOG_RATE,
    LOG_STRENGTH,
    PLANNED_HORIZONS,
    fit,
    half_time,
    log_likelihood,
    noise_scale,
    share,
)
from pricediscovery.simulate import simulate_days


def test_half_of_the_move_is_done_at_the_half_time():
    for log_rate in (-10, -5, 0):
        t = half_time(log_rate, 3600)
        assert share(log_rate, t, 3600) == pytest.approx(0.5)


def test_noise_adds_up_and_fades():
    extra, decay = 6.0, 60.0
    seconds = np.arange(1, 3601)
    each_second = noise_scale(seconds, extra, decay) ** 2
    stretches = noise_scale(HORIZONS, extra, decay) ** 2 * np.diff(HORIZONS, prepend=0)
    assert stretches.sum() == pytest.approx(each_second.sum())
    assert each_second[0] == pytest.approx(1 + extra, rel=0.01)
    assert each_second[-1] == pytest.approx(1)


def test_formula_matches_brute_force_integration():
    """The formula integrates out size and noise level. Do the same integral numerically."""
    t = np.array(PLANNED_HORIZONS, float)
    noise = np.array([2.0, 4.0, 3.0, 1.5, 1.0])
    returns = np.array([[4.0, 9.0, 20.0, 5.0, 60.0]])
    unit = noise * np.sqrt(np.diff(t, prepend=0))
    y = np.diff(returns[0], prepend=0)
    log_level = np.linspace(-8, 8, 4001)
    picks = [(80, 5), (104, 17), (120, 20)]

    brute = []
    for i, j in picks:
        x = np.diff(share(LOG_RATE[i], t, t[-1]), prepend=0)
        covariance = np.diag(unit**2) + np.exp(2 * LOG_STRENGTH[j]) * np.outer(x, x)
        distance = y @ np.linalg.solve(covariance, y)
        p = np.exp(-len(t) * log_level - 0.5 * distance * np.exp(-2 * log_level))
        brute.append(np.log(np.trapezoid(p, log_level)) - 0.5 * np.linalg.slogdet(covariance)[1])

    table = log_likelihood(returns, PLANNED_HORIZONS, noise)[0]
    formula = np.array([table[i, j] for i, j in picks])
    assert formula - formula[0] == pytest.approx(np.array(brute) - brute[0], abs=1e-6)


@pytest.mark.parametrize("steady_noise", [True, False])
def test_fit_finds_a_known_half_time(steady_noise):
    returns = simulate_days(np.random.default_rng(0), -2.7, 0.5, np.log(50), 0.5)
    middle, low, high = fit(returns, steady_noise=steady_noise).half_time()
    assert low < half_time(-2.7, 3600) < high
    assert high / low < 3


def test_rises_and_falls_count_the_same():
    returns = simulate_days(np.random.default_rng(1), -2.7, 0.5, np.log(50), 0.5, days=20)
    mirrored = returns * np.random.default_rng(2).choice([-1, 1], (20, 1))
    assert fit(returns).half_time() == pytest.approx(fit(mirrored).half_time())


def test_a_clear_day_is_most_probable_near_its_own_speed():
    t = np.array(HORIZONS, float)
    result = fit(simulate_days(np.random.default_rng(0), -2.7, 0.5, np.log(50), 0.5))
    day = 1000 * share(-3.0, t, t[-1])[None, :]
    best = LOG_RATE[result.probability_by_day(day)[0].argmax()]
    assert best == pytest.approx(-3.0, abs=0.2)
