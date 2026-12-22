"""Estimate how fast prices react, from the returns at a few horizons after each release.

On one day the return at time t is  size * share(t) + noise,  where

    share(t) = (1 - exp(-rate * t)) / (1 - exp(-rate * H))

and the noise is a random walk. Each day has its own size, noise level and rate. Rates and relative
sizes follow bell curves across days, on a log scale:

    log(rate)          ~ Normal(centre, spread)
    log(relative size) ~ Normal(strength, strength_spread)

Relative size is measured in units of the day's own noise. These four population numbers are all
that is left to estimate, because a day's size and noise level integrate out exactly.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

HORIZONS = (1, 10, 60, 600, 3600)

LOG_RATE = np.arange(-13, 5, 0.04)
LOG_STRENGTH = np.arange(-2, 9.6, 0.2)

# centre, spread, strength, strength_spread. The lower limits on the spreads keep the bell curves
# wider than the spacing of the grids above.
LOWEST = np.array([-13, 0.05, -2, 0.15])
HIGHEST = np.array([5, 4, 9.6, 4])


def share(log_rate, t, horizon):
    """Fraction of the move completed by second t."""
    rate = np.exp(log_rate)
    return np.expm1(-rate * t) / np.expm1(-rate * horizon)


def half_time(log_rate, horizon):
    """The time at which share(t) is one half."""
    rate = np.exp(log_rate)
    return (np.log(2) - np.log1p(np.exp(-rate * horizon))) / rate


def day_tables(returns, horizons):
    """Probability of each day's returns for every (rate, strength), up to a constant per day.

    Returns are cut into non-overlapping steps and divided by sqrt(length), so the noise is the same
    in each: y = size * x(rate) + noise. With size ~ N(0, (s * noise)^2) and a flat prior on
    log(noise), integrating both out leaves

        (1 + s^2 x.x)^(-1/2) * (y.y - s^2 (x.y)^2 / (1 + s^2 x.x))^(-K/2)
    """
    t = np.array(horizons, float)
    root_length = np.sqrt(np.diff(t, prepend=0))
    y = np.diff(returns, axis=1, prepend=0) / root_length
    x = np.diff(share(LOG_RATE[:, None], t, t[-1]), axis=1, prepend=0) / root_length

    s2 = np.exp(2 * LOG_STRENGTH)
    inflation = 1 + s2 * (x**2).sum(1)[:, None]
    explained = (y @ x.T)[:, :, None] ** 2 * (s2 / inflation)
    unexplained = (y**2).sum(1)[:, None, None] - explained
    log_p = -0.5 * np.log(inflation) - 0.5 * len(t) * np.log(unexplained)
    return np.exp(log_p - log_p.max((1, 2), keepdims=True))


def _bell_curves(grid, centres, spreads):
    """One column of weights per (centre, spread) pair."""
    centre, spread = (m.ravel() for m in np.meshgrid(centres, spreads, indexing="ij"))
    log_w = -0.5 * ((grid[:, None] - centre) / spread) ** 2
    w = np.exp(log_w - log_w.max(0))
    return w / w.sum(0)


def _posterior(tables, axes, centre_sd):
    centre, spread, strength, strength_spread = axes
    rates = _bell_curves(LOG_RATE, centre, spread).T
    strengths = _bell_curves(LOG_STRENGTH, strength, strength_spread)
    log_p = sum(np.log(rates @ table @ strengths) for table in tables)
    log_p = log_p.reshape([len(axis) for axis in axes])
    log_p -= 0.5 * ((centre + 2.7) / centre_sd)[:, None, None, None] ** 2
    log_p -= 0.5 * spread[:, None, None] ** 2
    log_p -= 0.5 * (strength - np.log(30))[:, None] ** 2
    log_p -= 0.5 * strength_spread**2
    p = np.exp(log_p - log_p.max())
    return p / p.sum()


@dataclass(frozen=True)
class Fit:
    axes: list[np.ndarray]
    posterior: np.ndarray
    horizon: int

    def marginal(self, parameter: int) -> np.ndarray:
        return self.posterior.sum(tuple(i for i in range(4) if i != parameter))

    def quantile(self, parameter: int, q) -> np.ndarray:
        weights, axis = self.marginal(parameter), self.axes[parameter]
        cumulative = np.r_[0, np.cumsum((weights[1:] + weights[:-1]) / 2)]
        return np.interp(q, cumulative / cumulative[-1], axis)

    def half_time(self, q=(0.5, 0.025, 0.975)) -> np.ndarray:
        """Median and 95% interval. A higher rate means a shorter time, so quantiles swap."""
        return half_time(self.quantile(0, 1 - np.array(q)), self.horizon)

    def share(self, t, q=(0.5, 0.025, 0.975)) -> np.ndarray:
        return share(self.quantile(0, np.array(q)), np.asarray(t)[..., None], self.horizon)


def fit(returns, horizons=HORIZONS, centre_sd=1.5) -> Fit:
    """Evaluate the posterior on a four-dimensional grid, zooming in on where its mass is."""
    tables = day_tables(returns, horizons)
    low, high = LOWEST, HIGHEST
    for points in (15, 15, 15, 15, 15, 25):
        axes = [np.linspace(a, b, points) for a, b in zip(low, high, strict=True)]
        result = Fit(axes, _posterior(tables, axes, centre_sd), horizons[-1])
        marginals = [result.marginal(i) for i in range(4)]
        mean = np.array([m @ a for m, a in zip(marginals, axes, strict=True)])
        sd = np.sqrt([m @ (a - c) ** 2 for m, a, c in zip(marginals, axes, mean, strict=True)])
        reach = np.maximum(5 * sd, 2 * (high - low) / (points - 1))
        low, high = np.maximum(LOWEST, mean - reach), np.minimum(HIGHEST, mean + reach)
    return result
