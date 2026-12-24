"""Estimate how fast prices react, from the returns at a few horizons after each release.

On one day the return at time t is  size * share(t) + noise,  where

    share(t) = (1 - exp(-rate * t)) / (1 - exp(-rate * H))

and the noise is a random walk. Right after a release it is stronger and then settles down:

    variance per second = level^2 * (1 + extra * exp(-t / decay))

Each day has its own size, noise level and rate. Rates and relative sizes follow bell curves across
days, on a log scale:

    log(rate)          ~ Normal(centre, spread)
    log(relative size) ~ Normal(strength, strength_spread)

Relative size is measured in units of the day's own noise. A day's size and noise level integrate
out exactly, so only these four numbers are estimated, plus `extra` and `decay`, which all days
share. In textbook terms this is a hierarchical Bayesian model with a
Laplace approximation.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

HORIZONS = (1, 2, 4, 7, 10, 20, 30, 60, 120, 300, 600, 1800, 3600)
PLANNED_HORIZONS = (1, 10, 60, 600, 3600)

LOG_RATE = np.arange(-13, 5, 0.1)
LOG_STRENGTH = np.arange(-2, 9.6, 0.3)
NOISE_PRIOR = np.log([5, 60])  # extra variance after a release, and seconds until it fades


def share(log_rate, t, horizon):
    """Fraction of the move completed by second t."""
    rate = np.exp(log_rate)
    return np.expm1(-rate * t) / np.expm1(-rate * horizon)


def half_time(log_rate, horizon):
    """The time at which share(t) is one half."""
    rate = np.exp(log_rate)
    return (np.log(2) - np.log1p(np.exp(-rate * horizon))) / rate


def noise_scale(horizons, extra, decay):
    """Noise in each stretch between two horizons, compared with noise that has settled down."""
    t = np.array(horizons, float)
    left = np.exp(-np.r_[0, t] / decay)
    return np.sqrt(1 + extra * decay * (left[:-1] - left[1:]) / np.diff(t, prepend=0))


def log_likelihood(returns, horizons, noise):
    """Log probability of each day's returns for every (rate, strength).

    Returns are cut into non-overlapping stretches and divided by noise * sqrt(length), so that the
    random part is the same in each: y = size * x(rate) + random. With size ~ N(0, (s * level)^2)
    and a flat prior on log(level), integrating both out leaves

        (1 + s^2 x.x)^(-1/2) * (y.y - s^2 (x.y)^2 / (1 + s^2 x.x))^(-K/2)
    """
    t = np.array(horizons, float)
    unit = noise * np.sqrt(np.diff(t, prepend=0))
    y = np.diff(returns, axis=1, prepend=0) / unit
    x = np.diff(share(LOG_RATE[:, None], t, t[-1]), axis=1, prepend=0) / unit

    s2 = np.exp(2 * LOG_STRENGTH)
    inflation = 1 + s2 * (x**2).sum(1)[:, None]
    explained = (y @ x.T)[:, :, None] ** 2 * (s2 / inflation)
    unexplained = (y**2).sum(1)[:, None, None] - explained
    return -0.5 * np.log(inflation) - 0.5 * len(t) * np.log(unexplained) - np.log(noise).sum()


def _bell_curve(grid, centre, spread):
    # The added width keeps a very narrow curve from falling between the grid points.
    width = np.hypot(spread, 0.8 * (grid[1] - grid[0]))
    log_w = -0.5 * ((grid - centre) / width) ** 2
    return np.exp(log_w - logsumexp(log_w))


@dataclass(frozen=True)
class Fit:
    log_rate: float
    log_rate_sd: float
    log_rate_spread: float
    """How much the log rate differs between days."""
    log_strength: float
    log_strength_spread: float
    extra_noise: float
    noise_decay: float
    horizon: int
    score: float
    """Log probability at the best fit. Higher means the data fit the model better."""
    log_likelihood: float
    """The same without the prior."""

    def _middle_low_high(self):
        return self.log_rate + 1.96 * self.log_rate_sd * np.array([0, -1, 1])

    def half_time(self) -> np.ndarray:
        """Estimate and 95% interval. A higher rate means a shorter time, so the ends swap."""
        return half_time(self._middle_low_high()[[0, 2, 1]], self.horizon)

    def share(self, t) -> np.ndarray:
        return share(self._middle_low_high()[:, None], np.asarray(t), self.horizon)

    def probability_by_day(self, returns, horizons=HORIZONS) -> np.ndarray:
        """How probable each day's returns are at every speed in LOG_RATE."""
        noise = noise_scale(horizons, self.extra_noise, self.noise_decay)
        days = log_likelihood(returns, horizons, noise)
        strengths = _bell_curve(LOG_STRENGTH, self.log_strength, self.log_strength_spread)
        return np.exp(days - days.max((1, 2), keepdims=True)) @ strengths

    def half_time_across_days(self) -> np.ndarray:
        """The range that holds the middle two thirds of days, shortest first."""
        return half_time(self.log_rate + self.log_rate_spread * np.array([1, -1]), self.horizon)


def fit(returns, horizons=HORIZONS, prior_sd=1.5, steady_noise=False) -> Fit:
    """Find the most probable values, then read the uncertainty from the curvature there.

    With `steady_noise` the noise is equally strong all the time, which was the original plan.
    """

    def log_p_and_prior(point):
        centre, log_spread, strength, log_strength_spread = point[:4]
        log_extra, log_decay = point[4:] if len(point) > 4 else (-np.inf, 0)
        noise = noise_scale(horizons, np.exp(log_extra), np.exp(log_decay))
        spread, strength_spread = np.exp(log_spread), np.exp(log_strength_spread)

        days = log_likelihood(returns, horizons, noise)
        best = days.max((1, 2), keepdims=True)
        rates = _bell_curve(LOG_RATE, centre, spread)
        strengths = _bell_curve(LOG_STRENGTH, strength, strength_spread)
        log_p = best.sum() + np.log(rates @ np.exp(days - best) @ strengths).sum()

        log_prior = -0.5 * (
            ((centre + 2.7) / prior_sd) ** 2
            + spread**2
            + (strength - np.log(30)) ** 2
            + strength_spread**2
        )
        if len(point) > 4:
            log_prior -= 0.5 * (((point[4:] - NOISE_PRIOR) / 1.5) ** 2).sum()
        return log_p, log_prior + log_spread + log_strength_spread

    def minus_log_posterior(point):
        return -sum(log_p_and_prior(point))

    noise_start = [] if steady_noise else NOISE_PRIOR
    starts = [np.r_[centre, -0.2, 3, -0.5, noise_start] for centre in (-3.5, -1)]
    with np.errstate(all="ignore"):  # the search may try absurd values and reject them
        results = [minimize(minus_log_posterior, s, method="BFGS", tol=1e-2) for s in starts]
    best = min(results, key=lambda r: r.fun)
    if np.abs(best.jac).max() > 0.5:
        raise RuntimeError("the search for the most probable values did not settle")
    covariance = np.linalg.pinv(_curvature(minus_log_posterior, best.x), hermitian=True)
    return Fit(
        log_rate=best.x[0],
        log_rate_sd=float(np.sqrt(covariance[0, 0])),
        log_rate_spread=float(np.exp(best.x[1])),
        log_strength=float(best.x[2]),
        log_strength_spread=float(np.exp(best.x[3])),
        extra_noise=0.0 if steady_noise else float(np.exp(best.x[4])),
        noise_decay=0.0 if steady_noise else float(np.exp(best.x[5])),
        horizon=horizons[-1],
        score=-float(best.fun),
        log_likelihood=float(log_p_and_prior(best.x)[0]),
    )


def _curvature(f, point, step=0.08):
    """Matrix of second derivatives, by central differences."""
    moves = step * np.eye(len(point))
    return np.array(
        [
            [
                f(point + a + b) - f(point + a - b) - f(point - a + b) + f(point - a - b)
                for a in moves
            ]
            for b in moves
        ]
    ) / (4 * step**2)
