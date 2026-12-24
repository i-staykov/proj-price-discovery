from datetime import date

import numpy as np

from pricediscovery import study
from pricediscovery.study import AFTER, BEFORE

SECONDS = np.arange(-BEFORE, AFTER + 1)


def test_returns_start_at_the_release_or_one_second_later():
    jump = np.exp(np.where(SECONDS < 1, 0, 5) / 1e4)[None, :]  # 5 basis points in second 1
    assert np.allclose(study.returns_bp(jump, (1, 10)), 5)
    assert np.allclose(study.returns_bp(jump, (1, 10), start=1), 0)


def test_quiet_days_are_left_out():
    traded = np.ones((3, len(SECONDS)), bool)
    traded[1, ::10] = False
    traded[2, BEFORE - 59 : BEFORE + 1] = False
    assert study.enough_trading(traded).tolist() == [True, False, False]


def test_continuation_counts_moves_in_the_same_direction():
    returns = np.array([[1, 2], [-1, -3], [1, 3], [1, 0]])
    assert study.continuation(returns)[0]["share"] == 0.75


def test_direct_share_finds_the_share_done():
    size = np.random.default_rng(0).normal(0, 50, 200)[:, None]
    done = np.where(SECONDS < 1, 0, np.where(SECONDS < 10, 0.5, 1))
    result = study.direct_share(np.exp(size * done / 1e4), seconds=(2, 10))
    assert np.allclose(result["share"], [0.5, 1])


def test_ordinary_day_skips_weekends_and_releases():
    assert study.ordinary_day(date(2024, 6, 10), {date(2024, 6, 7)}) == date(2024, 6, 6)


def test_a_flip_keeps_the_size_of_every_stretch():
    returns = np.array([[1.0, 3.0, -2.0], [2.0, 2.5, 7.0]])
    flipped = study.flip(returns, seed=1)
    sizes = [np.abs(np.diff(r, axis=1, prepend=0)) for r in (returns, flipped)]
    assert np.allclose(*sizes)
    assert not np.allclose(returns, flipped)


def test_a_day_matches_the_speed_that_made_it():
    done = np.where(SECONDS < 0, 0, 1 - 0.5 ** (SECONDS / 20))
    fast, slow = study.pattern(np.exp(done / 1e4), date(2024, 6, 7), (3, 20))["speeds"]
    assert slow["rho2"] > 0.999 > fast["rho2"]
