"""Turn the saved results into figures, the README table and the numbers in the deck."""

import json
from pathlib import Path

from pricediscovery import figures


def estimate(row) -> str:
    if row is None:
        return "–"
    middle, low, high = (f"{value:.1f}" if value < 15 else f"{value:.0f}" for value in row)
    return f"{middle} ({low} to {high})"


def table(results) -> list[list[str]]:
    return [
        [row["label"], str(row["days"]), estimate(row["planned"]), estimate(row["improved"])]
        for row in results["half_times"]
    ]


def numbers(results, simulation) -> dict[str, str]:
    main = results["half_times"][0]
    flips = results["flip_test"]
    days = results["continuation"]
    from_two = results["continuation_2_to_10s"]
    example = dict(zip(results["example"]["seconds"], results["example"]["change"], strict=True))
    ours = simulation["market_like_ours"]

    def move(second):
        i = results["seconds"].index(second)
        return f"{results['typical_move']['release']['median'][i] / 100:.2f}"

    def percent(row):
        return f"{100 * row['share']:.0f}"

    return {
        "DaysAll": str(results["days"]["all"]),
        "DaysKept": str(results["days"]["kept"]),
        "Planned": f"{main['planned'][0]:.1f}",
        "PlannedLow": f"{main['planned'][1]:.1f}",
        "PlannedHigh": f"{main['planned'][2]:.1f}",
        "PlannedFlipped": f"{flips['planned_half_time']:.1f}",
        "HalfTime": f"{main['improved'][0]:.1f}",
        "HalfTimeLow": f"{main['improved'][1]:.1f}",
        "HalfTimeHigh": f"{main['improved'][2]:.1f}",
        "ImprovedFlipped": f"{flips['improved_half_time']:.1f}",
        "Flips": str(flips["flips"]),
        "FlipsAsGood": str(flips["flips_as_good_as_real"] or "None"),
        "PlannedCheck": percent(days["release"][0]),
        "FromTwo": percent(from_two["release"]),
        "FromTwoOrdinary": percent(from_two["ordinary"]),
        "FromTen": percent(days["release"][1]),
        "FromTenOrdinary": percent(days["ordinary"][1]),
        "MoveOne": move(1),
        "MoveTwo": move(2),
        "MoveMinute": move(60),
        "ExampleTen": f"{example[10]:.1f}",
        "ExampleMinute": f"{example[60]:.1f}",
        "Studies": str(simulation["studies"]),
        "Covered": str(ours["covered"]),
        "TooFast": str(ours["too_fast"]),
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
