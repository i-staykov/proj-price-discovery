"""Turn the saved results into figures, the README table and the numbers in the deck."""

from __future__ import annotations

import json
from pathlib import Path

from pricediscovery import figures


def estimate(row) -> str:
    """Prices come once per second, so anything shorter is only known to be below 1."""

    def short(value):
        if value < 1:
            return "<1"
        return f"{value:.1f}" if value < 15 else f"{value:.0f}"

    middle, low, high = map(short, row)
    return f"{middle} s ({low} to {high})"


def table(results) -> list[list[str]]:
    return [
        [row["label"], str(row["days"]), estimate(row["planned"]), estimate(row["improved"])]
        for row in results["half_times"]
    ]


def numbers(results, simulation) -> dict[str, str]:
    main = results["half_times"][0]
    flips = results["flip_test"]
    planned_check, second_stretch, *_ = results["continuation"]["release"]
    from_two = results["continuation_2_to_10s"]
    example = dict(zip(results["example"]["seconds"], results["example"]["change"], strict=True))

    def move(kind, second):
        i = results["seconds"].index(second)
        return f"{results['typical_move'][kind]['median'][i] / 100:.2f}"

    def percent(row):
        return f"{100 * row['share']:.0f}"

    planned_low, planned_high = (f"{v:.1f}" for v in main["planned"][1:])
    low, high = (f"{v:.1f}" for v in main["improved"][1:])
    return {
        "DaysAll": str(results["days"]["all"]),
        "DaysKept": str(results["days"]["kept"]),
        "Planned": f"{main['planned'][0]:.1f}",
        "PlannedLow": planned_low,
        "PlannedHigh": planned_high,
        "PlannedFlipped": f"{flips['planned_half_times'][0]:.1f}",
        "HalfTime": f"{main['improved'][0]:.1f}",
        "HalfTimeLow": low,
        "HalfTimeHigh": high,
        "Flips": str(flips["flips"]),
        "FlipsAsGoodStart": str(flips["flips_as_good_as_real"] or "None"),
        "PlannedCheck": percent(planned_check),
        "SecondStretch": percent(second_stretch),
        "FromTwo": percent(from_two["release"]),
        "FromTwoOrdinary": percent(from_two["ordinary"]),
        "MoveOne": move("release", 1),
        "MoveTwo": move("release", 2),
        "MoveMinute": move("release", 60),
        "ExampleTen": f"{example[10]:.1f}",
        "ExampleMinute": f"{example[60]:.1f}",
        "Studies": str(simulation["studies"]),
        "CoveredAny": str(simulation["any_market"]),
        "CoveredOurs": str(simulation["market_like_ours"]),
    }


def write(root: Path) -> None:
    results = json.loads((root / "results/results.json").read_text())
    simulation = json.loads((root / "results/simulation.json").read_text())
    figures.draw(results, root / "figures")

    values = numbers(results, simulation)
    values["TableRows"] = "".join(" & ".join(row) + " \\\\\n" for row in table(results))
    macros = "".join(f"\\newcommand{{\\{name}}}{{{v}}}\n" for name, v in values.items())
    (root / "docs/numbers.tex").write_text(macros)

    lines = [
        "| Version | Days | Planned model | Improved model |",
        "| :-- | --: | :-- | :-- |",
        *("| " + " | ".join(row) + " |" for row in table(results)),
    ]
    readme = (root / "README.md").read_text()
    before, rest = readme.split("<!-- table -->")
    after = rest.split("<!-- /table -->")[1]
    block = "<!-- table -->\n" + "\n".join(lines) + "\n<!-- /table -->"
    (root / "README.md").write_text(before + block + after)


if __name__ == "__main__":
    write(Path(__file__).resolve().parents[2])
