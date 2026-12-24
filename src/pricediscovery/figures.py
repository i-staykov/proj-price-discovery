from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RELEASE, ORDINARY, ACCENT = "#1f5fbf", "#8a8a8a", "#d9622b"
INK, SOFT, GRID = "#1a1a1a", "#5f5f5f", "#e6e6e6"
TICKS = {1: "1 s", 10: "10 s", 60: "1 min", 600: "10 min", 3600: "1 h"}
DASHED = (0, (5, 3))
WHITE = {"facecolor": "white", "edgecolor": "none", "pad": 0.5}
DOT = {"color": RELEASE, "mec": "white", "mew": 1}

# Figures are drawn at the size at which the slides show them, so the text matches the slides.
plt.rcParams.update(
    {
        "font.family": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8.5,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": SOFT,
        "axes.labelcolor": SOFT,
        "axes.linewidth": 0.6,
        "axes.titlesize": 8.5,
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "text.color": INK,
        "lines.linewidth": 1.4,
        "legend.facecolor": "white",
        "legend.edgecolor": "none",
        "legend.framealpha": 1,
    }
)


def _time_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks(list(TICKS), TICKS.values())
    ax.minorticks_off()
    ax.set_xlim(1, 3600)
    ax.set_xlabel("Time since the release (log scale)")


def _no_scale(ax):
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])


def example(fig, results):
    ax, day = fig.subplots(), results["example"]
    ax.plot(day["seconds"], day["change"], color=RELEASE)
    ax.axvline(0, color=SOFT, lw=1, ls=DASHED)
    ax.text(
        -2,
        max(day["change"]) * 0.98,
        "08:30:00\nrelease",
        ha="right",
        va="top",
        color=SOFT,
        bbox=WHITE,
    )
    ax.set_xlim(-30, 120)
    ax.set_xlabel("Seconds since the release")
    ax.set_ylabel("Change in the Bitcoin price (%)")


def sample(fig, results):
    ax, days = fig.subplots(), results["days"]
    years = sorted(results["kept_by_year"] | results["dropped_by_year"])
    kept = np.array([results["kept_by_year"].get(y, 0) for y in years])
    dropped = np.array([results["dropped_by_year"].get(y, 0) for y in years])
    look = {"width": 0.7, "edgecolor": "white", "linewidth": 0.8}
    ax.bar(years, kept, color=RELEASE, label=f"Used ({days['kept']})", **look)
    left_out = f"Too little trading ({days['all'] - days['kept']})"
    ax.bar(years, dropped, bottom=kept, color="#cfcfcf", label=left_out, **look)
    ax.set_ylim(0, 30)
    ax.set_ylabel("Releases per year")
    ax.set_xticks(years, years, rotation=45)
    ax.tick_params(axis="x", length=0)
    ax.legend(loc="upper left", ncols=2, borderaxespad=0, columnspacing=1.2)


def typical_move(fig, results):
    ax, seconds = fig.subplots(), results["seconds"]
    for name, color, label in [
        ("release", RELEASE, "Release days"),
        ("ordinary", ORDINARY, "Ordinary days"),
    ]:
        line = {k: np.array(v) / 100 for k, v in results["typical_move"][name].items()}
        ax.fill_between(seconds, line["low"], line["high"], color=color, alpha=0.18, lw=0)
        ax.plot(seconds, line["median"], color=color, label=label)
    _time_axis(ax)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Typical size of the price move (%)")
    ax.legend(loc="upper left")


def decomposition(fig, results):
    """An illustration of the model with made-up numbers."""
    t = np.arange(0, 61)
    reaction = 1 - np.exp(-t / 8)
    steps = np.random.default_rng(4).normal(0, 0.055, len(t) - 1)
    noise = np.r_[0, np.cumsum(steps)]
    axes = fig.subplots(1, 3, sharey=True)
    for ax, line, color, title in zip(
        axes,
        (reaction + noise, reaction, noise),
        (INK, RELEASE, ORDINARY),
        ("Price move we observe", "Reaction to the news", "Random noise"),
        strict=True,
    ):
        ax.plot(t, line, color=color)
        ax.axhline(0, color=GRID, lw=0.8, zorder=0)
        ax.set_title(title, loc="center", color=color if color != ORDINARY else SOFT)
        ax.set_xlabel("time")
        _no_scale(ax)
    for ax, sign in zip(axes[1:], "=+", strict=True):
        ax.text(-0.1, 0.5, sign, transform=ax.transAxes, ha="center", va="center", size=15)


def inputs(fig, results):
    ax, day = fig.subplots(), results["example"]
    seconds, change = np.array(day["seconds"]), np.array(day["change"])
    ax.plot(seconds[seconds > 0], change[seconds > 0], color="#b5b5b5", lw=0.9)
    ax.plot(list(TICKS), 100 * np.expm1(np.array(day["at_horizons"]) / 100), "o", ms=6, **DOT)
    _time_axis(ax)
    ax.set_xlim(0.85, 4300)
    ax.set_ylabel("Change in the Bitcoin price (%)")


def placebo(fig, results):
    day, x = results["example"], np.arange(len(TICKS) + 1)
    for ax, moves, color, title in zip(
        fig.subplots(2, 1, sharex=True, sharey=True),
        (day["at_horizons"], day["flipped"]),
        (RELEASE, ACCENT),
        ("10 November 2022: real data", "Same moves, random directions"),
        strict=True,
    ):
        ax.plot(x, [0, *moves], "o-", color=color, ms=3.5)
        ax.axhline(0, color=SOFT, lw=0.6, zorder=0)
        ax.set_title(title)
        ax.set_ylabel("Change (%)")
    ax.set_xticks(x, ["0", *TICKS.values()])


def noise_curve(fig, results):
    ax, seconds = fig.subplots(), np.arange(0, 361)
    extra = results["noise_start"] ** 2 - 1
    level = np.sqrt(1 + extra * np.exp(-seconds / results["noise_decay"]))
    ax.plot(seconds / 60, level, color=RELEASE, label="Improved model")
    ax.axhline(1, color=ORDINARY, ls=DASHED, label="First model")
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 3)
    ax.set_xlabel("Minutes since the clock started")
    ax.set_ylabel("Noise level (1 = normal)")
    ax.legend(loc="upper right")


def pattern(fig, results):
    """The moves of one day against the pattern that a fast and a slow reaction predict."""
    day = results["pattern"]
    moves = np.array(day["moves"])
    for ax, speed in zip(fig.subplots(1, 2, sharey=True), day["speeds"], strict=True):
        predicted = np.array(speed["predicted"])
        reach = 1.35 * max(predicted)
        ax.plot([0, reach], [0, reach], color=ACCENT, lw=1.2)
        ax.plot(predicted, moves, "o", ms=5, **DOT)
        ax.axhline(0, color=SOFT, lw=0.6, zorder=0)
        title = f"Half-time {speed['half_time']} s: $\\rho^2$ = {speed['rho2']:.2f}"
        ax.set_title(title, size=8)
        ax.set_xlabel("$x$ (predicted)")
        _no_scale(ax)
    fig.axes[0].set_ylabel("$y$ (actual)")


def speed_curves(fig, results):
    ax, curves = fig.subplots(), results["speed_curves"]
    for k, day in enumerate(curves["days"]):
        label = "Single days" if k == 0 else None
        ax.plot(curves["half_times"], day, color="#b5b5b5", lw=0.8, label=label)
    ax.plot(curves["half_times"], curves["together"], color=RELEASE, lw=2, label="All days")
    ax.set_xscale("log")
    ax.set_xticks([1, 3, 10, 60, 600], ["1 s", "3 s", "10 s", "1 min", "10 min"])
    ax.minorticks_off()
    ax.set_xlim(1, 600)
    ax.set_ylim(0, 1.32)
    ax.set_yticks([])
    ax.grid(False)
    ax.set_xlabel("Half-time (log scale)")
    ax.set_ylabel("Probability (highest = 1)")
    ax.legend(loc="upper right", ncols=2, borderaxespad=0)


def direct(fig, results):
    ax, estimate = fig.subplots(), results["direct_share"]
    k = estimate["seconds"].index(2)
    moves = np.array(estimate["moves"])
    early, final, slope = moves[:, k], moves[:, -1], 1 / estimate["share"][k]
    reach = np.array([-1, 1]) * 1.05 * np.abs(early).max()
    ax.axhline(0, color=SOFT, lw=0.6, zorder=0)
    ax.axvline(0, color=SOFT, lw=0.6, zorder=0)
    ax.plot(early, final, "o", ms=3.5, color=RELEASE, alpha=0.6, mew=0)
    ax.plot(reach, slope * reach, color=ACCENT, label=f"Slope {slope:.1f}")
    ax.set_xlabel("Move after 2 seconds (%)")
    ax.set_ylabel("Move after 5 minutes (%)")
    ax.legend(loc="upper left")


def share_done(fig, results):
    ax = fig.subplots()
    seconds, (middle, low, high) = results["curve_seconds"], 100 * np.array(results["curve"])
    direct = {k: np.array(v) for k, v in results["direct_share"].items()}
    ax.fill_between(seconds, low, high, color=RELEASE, alpha=0.18, lw=0)
    ax.plot(seconds, middle, color=RELEASE, label="Model, typical day")
    share, error = (
        100 * direct["share"],
        100 * np.array([direct["share"] - direct["low"], direct["high"] - direct["share"]]),
    )
    look = {"fmt": "o", "ms": 4.5, "lw": 1.1, "color": ACCENT}
    ax.errorbar(direct["seconds"], share, error, label="Direct estimate, no model", **look)
    ax.axhline(50, color=SOFT, lw=0.8, ls=DASHED, zorder=0)
    _time_axis(ax)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Share of the reaction completed (%)")
    ax.legend(loc="lower right")


def robustness(fig, results):
    ax = fig.subplots()
    # The slide before this one already shows the changes to the model itself.
    shown_before = ("Equal noise all hour", "5 prices per day, not 13")
    rows = [r for r in results["half_times"] if r["label"] not in shown_before]
    for y, row in enumerate(rows):
        middle, low, high = row["improved"]
        color = RELEASE if y == 0 else ACCENT if "Clock" in row["label"] else SOFT
        ax.plot([low, high], [y, y], color=color, lw=1.6)
        ax.plot(middle, y, "o", ms=6, color=color, mec="white", mew=0.8)
        digits = 1 if middle < 10 else 0
        ax.text(1.02, y, f"{middle:.{digits}f} s", transform=ax.get_yaxis_transform(), va="center")
    ax.axvline(rows[0]["improved"][0], color=RELEASE, lw=0.8, ls=DASHED, zorder=0)
    ax.set_yticks(range(len(rows)), [r["label"] for r in rows])
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 10, 30, 100], ["1 s", "2 s", "5 s", "10 s", "30 s", "100 s"])
    ax.minorticks_off()
    ax.set_xlim(1, 160)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Half-time after the release, with 95% interval (log scale)")


def continuation(fig, results):
    ax = fig.subplots()
    names = ["1 to\n10 s", "2 to\n10 s*", "10 s to\n1 min", "1 to\n10 min", "10 min\nto 1 h"]
    for name, color, label, shift in [
        ("release", RELEASE, "Release days", -0.08),
        ("ordinary", ORDINARY, "Ordinary days", 0.08),
    ]:
        rows = list(results["continuation"][name])
        rows.insert(1, results["continuation_2_to_10s"][name])
        middle, low, high = (100 * np.array([r[k] for r in rows]) for k in ("share", "low", "high"))
        x = np.arange(len(names)) + shift
        error = [middle - low, high - middle]
        ax.errorbar(x, middle, error, fmt="o", ms=5, lw=1.4, color=color, label=label)
    ax.axhline(50, color=SOFT, lw=1, ls=DASHED)
    ax.set_xticks(range(len(names)), names)
    ax.set_xlim(-0.5, len(names) - 0.5)
    ax.set_xlabel("Stretch of time after the release")
    ax.set_ylabel("Days keeping direction (%)")
    ax.legend(loc="upper right")


# Width and height in inches. A slide is 6.3 inches wide.
PANELS = {
    example: (3.15, 2.25),
    sample: (2.95, 2.15),
    typical_move: (3.2, 2.3),
    decomposition: (5.4, 1.3),
    inputs: (2.75, 2.0),
    placebo: (2.55, 2.3),
    noise_curve: (2.55, 1.6),
    pattern: (2.8, 1.5),
    speed_curves: (2.45, 2.1),
    direct: (2.6, 2.2),
    share_done: (3.2, 2.3),
    robustness: (5.3, 2.25),
    continuation: (3.2, 2.3),
}


def draw(results, folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    for panel, size in PANELS.items():
        fig = plt.figure(figsize=size, layout="constrained")
        panel(fig, results)
        # Without a creation date, unchanged figures stay byte-for-byte the same.
        fig.savefig(folder / f"{panel.__name__}.pdf", metadata={"CreationDate": None})
        if panel is typical_move:
            fig.savefig(folder / "typical_move.png", dpi=400)  # for the README
        plt.close(fig)
