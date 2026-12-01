import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from qcheck import CheckFailed, check, expect, short

CORE = {ticker: 0.10 for ticker in ["ABE", "ALD", "BMH", "BSA", "EMW", "FEL", "IRA", "LDR", "NGB", "TMH"]}
TOO_PRECISE = re.compile(r"\d\.\d{2,}")
_DATA = {}


def market():
    """The files, read once. Reading them is not part of what is assessed."""
    if not _DATA:
        prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
        index = pd.read_csv("index.csv", parse_dates=["date"], index_col="date")["level"]
        _DATA.update(prices=prices, index=index)
    return _DATA["prices"], _DATA["index"]


def reference(prices, index, weights, start):
    """Independent reference: walk the dates by hand from the first trading day on or after start."""
    start = pd.Timestamp(start)
    positions = [i for i, d in enumerate(prices.index) if d >= start]
    first = positions[0]
    columns = {t: prices[t].to_numpy(dtype=float) for t in weights}
    bench_levels = index.to_numpy(dtype=float)
    model, bench = [], []
    for i in positions:
        model.append(sum(w * 100 * columns[t][i] / columns[t][first] for t, w in weights.items()))
        bench.append(100 * bench_levels[i] / bench_levels[first])
    relative = [(m / b - 1) * 100 for m, b in zip(model, bench)]

    def falls(levels):
        peak, out = -np.inf, []
        for level in levels:
            peak = max(peak, level)
            out.append((level / peak - 1) * 100)
        return np.array(out)

    return {
        "model": np.array(model),
        "index": np.array(bench),
        "relative": np.array(relative),
        "model_drawdown": falls(model),
        "index_drawdown": falls(bench),
    }


def page(s, prices, index, weights, start, name):
    fig = s.call("committee_page", prices, index, weights, start, name)
    if not isinstance(fig, Figure):
        raise CheckFailed(
            f"`committee_page(...)` should return the matplotlib Figure it drew, but it returned {short(fig)} "
            f"({type(fig).__name__})."
        )
    axes = [ax for ax in fig.axes if ax.get_label() != "<colorbar>"]
    if len(axes) != 3:
        plt.close(fig)
        raise CheckFailed(f"The page should have three panels, one above the other, but the figure has {len(axes)}.")
    fig.canvas.draw()
    return (fig, *sorted(axes, key=lambda ax: ax.get_position().y0, reverse=True))


def lines_like(ax, values, tol=1e-6):
    want = np.asarray(values, dtype=float)
    out = []
    for line in ax.lines:
        got = np.asarray(line.get_ydata(), dtype=float)
        if got.shape == want.shape and np.allclose(got, want, atol=tol):
            out.append(line)
    return out


def shows_percent(ax, values):
    """True if `values` (already in percent) appear as a line, as a filled area, or as decimals under a PercentFormatter."""
    values = np.asarray(values, dtype=float)
    formatter = ax.yaxis.get_major_formatter()
    candidates = [values]
    if isinstance(formatter, PercentFormatter) and abs(formatter.xmax - 1) < 1e-12:
        candidates.append(values / 100)
    for wanted in candidates:
        if lines_like(ax, wanted):
            return True
        for collection in ax.collections:
            paths = collection.get_paths()
            if not paths:
                continue
            ys = np.sort(np.concatenate([np.asarray(p.vertices[:, 1], dtype=float) for p in paths]))
            if ys.size == 0:
                continue
            nearest = np.clip(np.searchsorted(ys, wanted), 1, ys.size - 1)
            gap = np.minimum(np.abs(ys[nearest] - wanted), np.abs(ys[nearest - 1] - wanted))
            if float(gap.max()) < 1e-6:
                return True
    return False


def states(text, value):
    """True if `text` shows `value` to one decimal place as a number on its own (111.6, not 111.63)."""
    return re.search(r"(?<![\d.])" + re.escape(f"{value:.1f}") + r"(?![\d])", text) is not None


def titles(fig, ax):
    return " ".join(
        [ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), fig.get_suptitle() or ""]
    )


def every_text(fig):
    texts = [fig.get_suptitle() or ""] + [t.get_text() for t in fig.texts]
    for ax in fig.axes:
        texts += [ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), ax.get_ylabel(), ax.get_xlabel()]
        texts += [t.get_text() for t in ax.texts]
        if ax.get_legend() is not None:
            texts += [t.get_text() for t in ax.get_legend().get_texts()]
    return [t for t in texts if t]


def expect_growth(top, ref, name):
    model = lines_like(top, ref["model"])
    expect.true(
        model,
        f"The top panel has no line showing {name}'s growth of 100. It should start at 100 on the first trading day "
        f"on or after the start date and end at {ref['model'][-1]:.2f}.",
    )
    expect.true(any(line.get_label() == name for line in model), f"The model's line should be labelled {name!r}.")
    bench = lines_like(top, ref["index"])
    expect.true(bench, f"The top panel has no line showing the index's growth of 100, ending at {ref['index'][-1]:.2f}.")
    expect.true(any(line.get_label() == "Index" for line in bench), "The index's line should be labelled \"Index\".")


@check(
    "Three panels, one above the other, on one date axis",
    concept="ds.subplots",
    feedback="One figure with three stacked panels: growth of 100, relative performance, drawdown. Share the x "
    "axis so that a date sits at the same place in all three.",
)
def three_panels(s):
    prices, index = market()
    fig, top, middle, bottom = page(s, prices, index, CORE, "2023-11-01", "Core Equity")
    try:
        expect.true(
            top.get_shared_x_axes().joined(top, middle) and top.get_shared_x_axes().joined(top, bottom),
            "The three panels do not share one x-axis.",
        )
    finally:
        plt.close(fig)


@check(
    "Growth of 100: the held model and the index, labelled, on an axis that includes 100",
    concept="fin.compounding",
    feedback="A model bought once and held is worth the weighted sum of its holdings' growth of 100, with the "
    "weights fixed on the day it was bought. Both lines start at 100 on the same day, and over three years the "
    "axis stays linear.",
)
def growth_panel(s):
    prices, index = market()
    ref = reference(prices, index, CORE, "2023-11-01")
    fig, top, middle, bottom = page(s, prices, index, CORE, "2023-11-01", "Core Equity")
    try:
        expect_growth(top, ref, "Core Equity")
        expect.true(top.get_legend() is not None, "The growth panel needs a legend.")
        low, high = top.get_ylim()
        expect.true(low <= 100 <= high, f"The growth panel's axis runs from {low:.1f} to {high:.1f} and leaves out 100, the common base.")
        expect.true(top.get_yscale() == "linear", "Three years of data belong on a linear axis; the specification asks for a log scale only beyond ten years.")
    finally:
        plt.close(fig)


@check(
    "Relative performance in percent, with the zero line on the axis",
    concept="ds.chart_design",
    feedback="Relative performance is the model's growth divided by the index's growth, minus one, in percent. "
    "Draw a horizontal line at zero, the line of no difference, and keep zero on the axis: it is what lets a "
    "reader see that -2% is small.",
)
def relative_panel(s):
    prices, index = market()
    ref = reference(prices, index, CORE, "2023-11-01")
    fig, top, middle, bottom = page(s, prices, index, CORE, "2023-11-01", "Core Equity")
    try:
        expect.true(
            shows_percent(middle, ref["relative"]),
            f"The middle panel has no line showing relative performance in percent; it should end at {ref['relative'][-1]:.2f}.",
        )
        zero_lines = [
            line for line in middle.lines
            if np.asarray(line.get_ydata(), dtype=float).size and np.allclose(np.asarray(line.get_ydata(), dtype=float), 0)
        ]
        expect.true(zero_lines, "The middle panel has no line at zero. `ax.axhline(0)` draws one.")
        low, high = middle.get_ylim()
        expect.true(low <= 0 <= high, f"The relative panel's axis runs from {low:.1f} to {high:.1f} and leaves out zero.")
    finally:
        plt.close(fig)


@check(
    "Drawdown in percent from the running peak, on daily closes, for the model and the index",
    category="numerical",
    concept="fin.drawdown",
    feedback="Measure the drawdown on the daily values you were given. Month-end or weekly values miss falls "
    "that happen between sampling dates: on month-end values the model's worst fall looks about six points "
    "shallower than it was.",
)
def drawdown_panel(s):
    prices, index = market()
    ref = reference(prices, index, CORE, "2023-11-01")
    fig, top, middle, bottom = page(s, prices, index, CORE, "2023-11-01", "Core Equity")
    try:
        expect.true(
            shows_percent(bottom, ref["model_drawdown"]),
            f"The bottom panel does not show the model's daily drawdown in percent; its worst point is {ref['model_drawdown'].min():.2f}.",
        )
        expect.true(
            shows_percent(bottom, ref["index_drawdown"]),
            f"The bottom panel does not show the index's daily drawdown in percent; its worst point is {ref['index_drawdown'].min():.2f}.",
        )
        low, high = bottom.get_ylim()
        expect.true(low <= ref["index_drawdown"].min() and high >= 0, "The drawdown panel's axis should run from below the deepest fall up to zero.")
    finally:
        plt.close(fig)


@check(
    "The final values in the growth panel's title to one decimal place, and no text more precise",
    category="quality",
    concept="ds.chart_design",
    feedback="Prices are quoted to the cent, so growth of 100 is good to one decimal place. Put the two final "
    "values in the growth panel's title with `:.1f`, label every panel with its unit, and check that no title, "
    "label, legend or note shows two or more decimal places.",
)
def precision(s):
    prices, index = market()
    ref = reference(prices, index, CORE, "2023-11-01")
    fig, top, middle, bottom = page(s, prices, index, CORE, "2023-11-01", "Core Equity")
    try:
        title = titles(fig, top)
        for value in (ref["model"][-1], ref["index"][-1]):
            expect.true(states(title, value), f"The growth panel's title should state {value:.1f}; it reads {title.strip()!r}.")
        crowded = [text for text in every_text(fig) if TOO_PRECISE.search(text)]
        expect.true(not crowded, f"This text shows more than one decimal place: {short(crowded)}.")
        expect.true(top.get_ylabel().strip(), "The growth panel needs a y label saying what is plotted.")
        for panel, what in ((middle, "relative performance"), (bottom, "drawdown")):
            expect.true("%" in panel.get_ylabel(), f"The {what} panel's y label should give the unit, percent; it is {panel.get_ylabel()!r}.")
    finally:
        plt.close(fig)


@check(
    "A later start date: everything is rebased and measured from that day",
    category="edge",
    concept="fin.compounding",
    feedback="The committee may ask for any start date. The model is bought on that day in the given proportions, "
    "so the weights apply then, not on the first date in the file. On that day both lines are 100, relative "
    "performance is zero and the drawdown is zero: nothing before the start belongs on the page.",
)
def later_start(s):
    prices, index = market()
    ref = reference(prices, index, CORE, "2025-07-01")
    fig, top, middle, bottom = page(s, prices, index, CORE, "2025-07-01", "Core Equity")
    try:
        expect_growth(top, ref, "Core Equity")
        expect.true(shows_percent(bottom, ref["model_drawdown"]), "The model's drawdown should be measured from the start date.")
    finally:
        plt.close(fig)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.drawdown",
    feedback="A hidden case starts the page on a day the market is closed, shortly after a peak. The page begins "
    "on the first trading day on or after the start date; the lines are rebased there, and the running peak "
    "starts there too, so a high reached before the start cannot make the first day look like a fall.",
)
def weekend_start_after_peak(s):
    dates = pd.bdate_range("2024-01-01", periods=30)
    prices = pd.DataFrame(
        {
            "A": [100, 102, 104, 106, 108, 110, 112, 114, 116, 118, 110, 108, 111, 113, 109,
                  107, 112, 115, 117, 119, 118, 120, 121, 119, 122, 124, 123, 125, 126, 127],
            "B": [50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 55, 56, 57, 54, 53,
                  55, 58, 60, 61, 62, 61, 60, 63, 64, 62, 65, 66, 67, 66, 68],
        },
        index=dates,
        dtype=float,
    )
    index = pd.Series(
        [1000, 1010, 1020, 1030, 1040, 1050, 1060, 1070, 1080, 1090, 1040, 1050, 1045, 1060, 1030,
         1025, 1055, 1070, 1080, 1085, 1090, 1095, 1100, 1092, 1105, 1110, 1108, 1115, 1120, 1125],
        index=dates,
        dtype=float,
    )
    weights = {"A": 0.5, "B": 0.5}
    ref = reference(prices, index, weights, "2024-01-13")
    fig, top, middle, bottom = page(s, prices, index, weights, "2024-01-13", "Balanced")
    try:
        expect_growth(top, ref, "Balanced")
        expect.true(shows_percent(middle, ref["relative"]), "relative performance from the start")
        expect.true(shows_percent(bottom, ref["model_drawdown"]), "drawdown from the start")
        expect.true(shows_percent(bottom, ref["index_drawdown"]), "index drawdown from the start")
    finally:
        plt.close(fig)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.chart_design",
    feedback="A hidden case covers more than ten years, and another a little under ten. Over long periods the "
    "growth panel needs a logarithmic scale, so that a 20% fall early on is drawn as large as a 20% fall at the "
    "end; under ten years the specification keeps it linear.",
)
def long_history(s):
    for first, last, scale in (("2012-01-02", "2024-06-28", "log"), ("2015-01-01", "2023-12-29", "linear")):
        dates = pd.bdate_range(first, last)
        steps = np.arange(len(dates))
        prices = pd.DataFrame({"A": 40 * np.exp(0.0004 * steps + 0.08 * np.sin(steps / 90))}, index=dates)
        index = pd.Series(1000 * np.exp(0.0003 * steps + 0.05 * np.sin(steps / 120)), index=dates)
        fig, top, middle, bottom = page(s, prices, index, {"A": 1.0}, first, "Long run")
        try:
            expect.true(top.get_yscale() == scale, f"growth panel scale should be {scale}")
        finally:
            plt.close(fig)


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="ds.chart_design",
    feedback="A hidden case uses a different model whose final values are not the Core Equity ones. The title must "
    "be built from the values just calculated, rounded to one decimal place, for whatever data the page is given.",
)
def computed_title(s):
    dates = pd.bdate_range("2025-03-03", periods=20)
    prices = pd.DataFrame({"A": np.linspace(50, 43.63, 20), "Z": np.linspace(9, 12, 20)}, index=dates)
    index = pd.Series(np.linspace(1000, 1318.4, 20), index=dates)
    fig, top, middle, bottom = page(s, prices, index, {"A": 1.0}, "2025-03-03", "Income")
    try:
        title = titles(fig, top)
        expect.true(states(title, 87.26) and states(title, 131.84), "final values in the title")
        expect.true(not [t for t in every_text(fig) if TOO_PRECISE.search(t)], "no text beyond one decimal place")
    finally:
        plt.close(fig)


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="fin.compounding",
    feedback="A hidden case holds some of the available shares in unequal proportions, and `prices` holds shares "
    "that are not in `weights`. The weights say how the money was split on the day the model was bought; after "
    "that each holding grows on its own, and nothing is rebalanced. Shares that are not in `weights` are not held.",
)
def unequal_weights(s):
    dates = pd.bdate_range("2025-05-05", periods=4)
    prices = pd.DataFrame(
        {"A": [100.0, 200.0, 100.0, 150.0], "B": [100.0, 50.0, 100.0, 75.0], "C": [10.0, 11.0, 12.0, 13.0]},
        index=dates,
    )
    index = pd.Series([1000.0, 1100.0, 1000.0, 1050.0], index=dates)
    weights = {"A": 0.7, "B": 0.3}
    ref = reference(prices, index, weights, "2025-05-05")
    fig, top, middle, bottom = page(s, prices, index, weights, "2025-05-05", "Tilted")
    try:
        expect_growth(top, ref, "Tilted")
    finally:
        plt.close(fig)
