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


def unseen_table(results, unseen) -> list[list[str]]:
    main, last = results["half_times"][0], results["flip_test"][-1]
    rows = [
        [
            "Data used to build the model",
            str(main["days"]),
            estimate(main["improved"]),
            f"{last['flipped_half_time']:.1f}",
            f"{last['flips_as_good']} of {len(last['flipped_scores'])}",
        ]
    ]
    for name, group in unseen.items():
        rows.append(
            [
                name,
                str(group["days"]["kept"]),
                estimate(group["half_time"]),
                f"{group['flipped_half_time']:.1f}",
                f"{group['flips_as_good']} of {len(last['flipped_scores'])}",
            ]
        )
    return rows


def numbers(results, simulation) -> dict[str, str]:
    main = results["half_times"][0]
    first, *_, last = steps = results["flip_test"]
    main_half = main["improved"][0]
    days = results["continuation"]
    from_two = results["continuation_2_to_10s"]
    example = dict(zip(results["example"]["seconds"], results["example"]["change"], strict=True))
    ours = simulation["market_like_ours"]

    def move(second, days="release"):
        i = results["seconds"].index(second)
        return f"{results['typical_move'][days]['median'][i] / 100:.2f}"

    def seconds(value):
        return f"{value:.1f}" if value < 10 else f"{value:.0f}"

    rows = {r["label"]: r["improved"][0] for r in results["half_times"]}
    fed = rows["Fed rate decisions instead"]
    later = [v for label, v in rows.items() if label.startswith("Clock") and "after 0" not in label]
    others = [v for label, v in rows.items() if "Clock" not in label and v not in (fed, main_half)]
    direct = dict(
        zip(results["direct_share"]["seconds"], results["direct_share"]["share"], strict=True)
    )

    def percent(row):
        return f"{100 * row['share']:.0f}"

    return {
        "DaysAll": str(results["days"]["all"]),
        "DaysKept": str(results["days"]["kept"]),
        "Planned": f"{main['planned'][0]:.1f}",
        "PlannedLow": f"{main['planned'][1]:.1f}",
        "PlannedHigh": f"{main['planned'][2]:.1f}",
        "PlannedFlipped": f"{first['flipped_half_time']:.1f}",
        "HalfTime": f"{main['improved'][0]:.1f}",
        "HalfTimeLow": f"{main['improved'][1]:.1f}",
        "HalfTimeHigh": f"{main['improved'][2]:.1f}",
        "ImprovedFlipped": f"{last['flipped_half_time']:.1f}",
        "Flips": str(len(last["flipped_scores"])),
        "FlipsAsGood": str(last["flips_as_good"] or "None"),
        "FirstAsSlow": str(first["flips_as_slow"]),
        "FirstAsGood": str(first["flips_as_good"]),
        "FitGain": f"{steps[2]['log_likelihood'] - steps[1]['log_likelihood']:.0f}",
        "NoiseExtra": f"{results['noise_start'] ** 2 - 1:.0f}",
        "NoiseTotal": f"{results['noise_start'] ** 2:.0f}",
        "NoiseStart": f"{results['noise_start']:.1f}",
        "NoiseDecay": f"{results['noise_decay']:.0f}",
        "ClockZero": seconds(rows["Clock starts after 0 s, not 1 s"]),
        "Fed": seconds(fed),
        "PlannedCheck": percent(days["release"][0]),
        "OthersLow": seconds(min(others)),
        "OthersHigh": seconds(max(others)),
        "LaterLow": seconds(min(later)),
        "LaterHigh": seconds(max(later)),
        "DaysFast": seconds(results["across_days"][0]),
        "DaysSlow": seconds(results["across_days"][1]),
        "DirectSlope": f"{1 / direct[2]:.1f}",
        "DirectTwo": f"{100 * direct[2]:.0f}",
        "DirectTen": f"{100 * direct[10]:.0f}",
        "DirectHalfMinute": f"{100 * direct[30]:.0f}",
        "DirectMinute": f"{100 * direct[60]:.0f}",
        "FromTwo": percent(from_two["release"]),
        "FromTwoOrdinary": percent(from_two["ordinary"]),
        "FromTen": percent(days["release"][1]),
        "FromTenOrdinary": percent(days["ordinary"][1]),
        "MoveOne": move(1),
        "MoveTwo": move(2),
        "MoveMinute": move(60),
        "MoveMinuteOrdinary": move(60, "ordinary"),
        "ExampleTen": f"{example[10]:.1f}",
        "ExampleMinute": f"{example[60]:.1f}",
        "Studies": str(simulation["studies"]),
        "Covered": str(ours["covered"]),
        "SlowButShort": str(max(simulation["slow_but_interval_below_11_s"].values())),
        "CoveredAny": str(simulation["any_market"]["covered"]),
    }


def write(root: Path) -> None:
    results = json.loads((root / "results/results.json").read_text())
    simulation = json.loads((root / "results/simulation.json").read_text())
    unseen = json.loads((root / "results/unseen.json").read_text())
    figures.draw(results, root / "figures")

    values = numbers(results, simulation)
    values["StepRows"] = "".join(
        f"{step['label']} & {step['half_time']:.1f} s & {step['flipped_half_time']:.1f} s & "
        f"{step['flips_as_slow']} & {step['flips_as_good']} \\\\\n"
        for step in results["flip_test"]
    )
    new, ppi = unseen.values()
    last_flips = results["flip_test"][-1]["flipped_scores"]
    values |= {
        "UnseenBeaten": str(
            100 - 100 * max(g["flips_as_good"] for g in unseen.values()) // len(last_flips)
        ),
        "NewKept": str(new["days"]["kept"]),
        "NewAsGood": str(new["flips_as_good"]),
        "PpiKept": str(ppi["days"]["kept"]),
        "PpiAsGood": str(ppi["flips_as_good"]),
    }
    values["UnseenRows"] = "".join(
        " & ".join(row) + " \\\\\n" for row in unseen_table(results, unseen)
    )
    macros = "".join(f"\\newcommand{{\\{name}}}{{{v}}}\n" for name, v in values.items())
    (root / "docs/numbers.tex").write_text(macros)

    versions = [
        "| Version | Days | Planned model | Improved model |",
        "| :-- | --: | :-- | :-- |",
        *("| " + " | ".join(row) + " |" for row in table(results)),
    ]
    steps = [
        "| Model | Half-time, real data | Half-time, placebo | Placebos that fit as well |",
        "| :-- | --: | --: | --: |",
        *(
            f"| {step['label']} | {step['half_time']:.1f} s | {step['flipped_half_time']:.1f} s | "
            f"{step['flips_as_good']} of {len(step['flipped_scores'])} |"
            for step in results["flip_test"]
        ),
    ]
    new_data = [
        "| Data | Days | Half-time in seconds | Half-time, placebo (median) | "
        "Placebos that fit as well |",
        "| :-- | --: | :-- | --: | --: |",
        *("| " + " | ".join(row) + " |" for row in unseen_table(results, unseen)),
    ]
    readme = (root / "README.md").read_text()
    for name, lines in (("table", versions), ("steps", steps), ("unseen", new_data)):
        before, rest = readme.split(f"<!-- {name} -->")
        after = rest.split(f"<!-- /{name} -->")[1]
        block = "\n".join([f"<!-- {name} -->", *lines, f"<!-- /{name} -->"])
        readme = before + block + after
    (root / "README.md").write_text(readme)


if __name__ == "__main__":
    write(Path(__file__).resolve().parents[2])
