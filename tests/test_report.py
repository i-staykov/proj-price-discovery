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
        f"half-time of {n['Planned']} seconds",
        f"still said {n['PlannedFlipped']} seconds",
        f"only {n['PlannedCheck']}% of days",
        f"which gives {n['LaterLow']} to {n['LaterHigh']} seconds",
        f"Starting at the release gives {n['ClockZero']}",
        f"{n['DirectTwo']}% of the reaction after 2 seconds and {n['DirectHalfMinute']}% after 30",
        f"at most {n['SlowButShort']} of {n['Studies']} simulated studies",
        f"{n['Covered']} of {n['Studies']} contained the truth",
        f"Across very different markets it was {n['CoveredAny']}",
    ):
        assert claim in readme, claim


def test_unseen_result_is_described_correctly():
    unseen = json.loads((ROOT / "results/unseen.json").read_text())
    assert all(group["passed"] for group in unseen.values())
    assert "Both groups pass" in (ROOT / "README.md").read_text()
