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
        f"on {n['DaysKept']} of those days",
        f"{n['DaysAll']} official release times",
        f"about {float(n['HalfTime']):.0f} seconds after the release",
        f"{float(n['HalfTimeLow']):.0f} to {float(n['HalfTimeHigh']):.0f} seconds)",
        f"{n['FromTen']}% of release days keep moving",
        f"against {n['FromTenOrdinary']}% of ordinary days",
        f"half-time of {n['Planned']} seconds",
        f"only {n['PlannedCheck']}% of days",
        f"still said {n['PlannedFlipped']} seconds",
        f"gives {n['ImprovedFlipped']} seconds instead of {n['HalfTime']}",
        f"{n['FlipsAsGood'].lower()} of {n['Flips']} randomly flipped versions",
        f"{n['Covered']} of {n['Studies']} contained the truth",
        f"all {n['TooFast']} misses were too fast",
    ):
        assert claim in readme, claim
