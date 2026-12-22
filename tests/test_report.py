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
        f"about {float(n['HalfTime']):.0f} seconds after that first move",
        f"under 1 to {float(n['HalfTimeHigh']):.0f} seconds",
        f"half-time of {n['Planned']} seconds",
        f"still said {n['PlannedFlipped']} seconds",
        f"{n['FlipsAsGoodStart']} of {n['Flips']} randomly flipped versions",
        f"{n['CoveredOurs']} of {n['Studies']} intervals",
    ):
        assert claim in readme, claim
    assert float(n["HalfTimeLow"]) < 1
