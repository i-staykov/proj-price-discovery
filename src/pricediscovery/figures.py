from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RELEASE, ORDINARY = "#257de0", "#8a8a8a"
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
TICKS = {1: "1 s", 10: "10 s", 60: "1 min", 600: "10 min", 3600: "1 h"}

plt.rcParams.update(
    {
        "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": SOFT,
        "axes.labelcolor": SOFT,
        "axes.titlesize": 12,
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "text.color": INK,
        "lines.linewidth": 2,
    }
)


def _time_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks(list(TICKS), TICKS.values())
    ax.minorticks_off()
    ax.set_xlim(1, 3600)
    ax.set_xlabel("Time since the release (log scale)")


def typical_move(ax, results):
    seconds = results["seconds"]
    for name, color, label in [
        ("release", RELEASE, "Release days"),
        ("ordinary", ORDINARY, "Ordinary days"),
    ]:
        line = {k: np.array(v) / 100 for k, v in results["typical_move"][name].items()}
        ax.fill_between(seconds, line["low"], line["high"], color=color, alpha=0.18, lw=0)
        ax.plot(seconds, line["median"], color=color, label=label)
    _time_axis(ax)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Typical price move so far (%)")
    ax.legend(frameon=False, loc="upper left")


def share_done(ax, results):
    seconds, (middle, low, high) = results["curve_seconds"], 100 * np.array(results["curve"])
    half = results["half_times"][0]["improved"][0]
    ax.fill_between(seconds, low, high, color=RELEASE, alpha=0.18, lw=0)
    ax.plot(seconds, middle, color=RELEASE)
    ax.axhline(50, color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.plot(1 + half, 50, "o", ms=9, color=RELEASE, mec="white", mew=2)
    ax.annotate(
        f"half done {half:.1f} s after\nthe first second",
        (1 + half, 50),
        xytext=(14, -34),
        textcoords="offset points",
    )
    _time_axis(ax)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Share of the reaction done (%)")


def continuation(ax, results):
    names = ["1–10 s", "2–10 s*", "10 s–1 min", "1–10 min", "10 min–1 h"]
    for name, color, label, shift in [
        ("release", RELEASE, "Release days", -0.08),
        ("ordinary", ORDINARY, "Ordinary days", 0.08),
    ]:
        rows = list(results["continuation"][name])
        rows.insert(1, results["continuation_2_to_10s"][name])
        middle, low, high = (100 * np.array([r[k] for r in rows]) for k in ("share", "low", "high"))
        x = np.arange(len(names)) + shift
        error = [middle - low, high - middle]
        ax.errorbar(x, middle, error, fmt="o", ms=8, lw=2, color=color, label=label)
    ax.axhline(50, color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.text(0.5, 50.5, "coin flip", ha="center", color=SOFT, fontsize=10)
    ax.set_xticks(range(len(names)), names)
    ax.set_xlim(-0.5, len(names) - 0.5)
    ax.set_xlabel("Stretch of time after the release (* added afterwards)")
    ax.set_ylabel("Days continuing the same way (%)")
    ax.legend(frameon=False, loc="upper right")


def example(ax, results):
    day = results["example"]
    ax.plot(day["seconds"], day["change"], color=RELEASE)
    ax.axvline(0, color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.text(-1.5, max(day["change"]) * 0.97, "release", ha="right", va="top", color=SOFT)
    ax.set_xlim(-30, 120)
    ax.set_xlabel("Seconds since the release")
    ax.set_ylabel("Bitcoin price change (%)")


def draw(results, folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    panels = {
        "example": example,
        "typical_move": typical_move,
        "share_done": share_done,
        "continuation": continuation,
    }
    for name, panel in panels.items():
        fig, ax = plt.subplots(figsize=(5.6, 3.7), layout="constrained")
        panel(ax, results)
        fig.savefig(folder / f"{name}.png", dpi=250)
        plt.close(fig)
