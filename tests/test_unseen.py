import numpy as np

from pricediscovery import unseen
from pricediscovery.simulate import simulate_days


def test_a_clear_reaction_passes_and_noise_does_not(monkeypatch):
    monkeypatch.setattr(unseen, "FLIPS", 20)
    monkeypatch.setattr(unseen, "MOST_ALLOWED", 1)
    reaction = simulate_days(np.random.default_rng(0), -1, 0.5, np.log(100), 0.3, days=20)
    noise = simulate_days(np.random.default_rng(0), -1, 0.5, np.log(0.01), 0.3, days=20)
    assert unseen.check_group(reaction)["passed"]
    assert not unseen.check_group(noise)["passed"]
