import json
from pathlib import Path

from pricediscovery.report import numbers

ROOT = Path(__file__).resolve().parents[1]


def test_readme_text_matches_the_results():
    results = json.loads((ROOT / "results/results.json").read_text())
    simulation = json.loads((ROOT / "results/simulation.json").read_text())
    n = numbers(results, simulation)
    readme = " ".join((ROOT / "README.md").read_text().split())
    for claim in (
        f"after {n['DaysKept']} US inflation and jobs reports",
        f"about {float(n['HalfTime']):.0f} seconds after the release",
        f"{float(n['HalfTimeLow']):.0f} to {float(n['HalfTimeHigh']):.0f} seconds)",
        f"random directions, {n['Flips']} times",
        f"Other starts give {n['LaterLow']} to {n['LaterHigh']} seconds",
    ):
        assert claim in readme, claim
    assert float(n["LaterLow"]) <= float(n["ClockZero"]) <= float(n["LaterHigh"])


def test_unseen_result_is_described_correctly():
    unseen = json.loads((ROOT / "results/unseen.json").read_text())
    assert all(group["passed"] for group in unseen.values())
    assert "The reaction also shows up in unseen data" in (ROOT / "README.md").read_text()
