import csv
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.container import BarContainer
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from qcheck import CheckFailed, check, expect, short

CORE = ["ABE", "ALD", "BMH", "BSA", "EMW", "FEL", "IRA", "LDR", "NGB", "TMH"]
RETURNS = pd.DataFrame(
    {"Model": [0.0856, -0.0713, -0.0151, 0.1242], "Index": [0.1059, -0.1771, 0.1778, 0.0632]},
    index=[2023, 2024, 2025, 2026],
)
TOO_PRECISE = re.compile(r"\d\.\d{2,}")


def daily_levels(start, end, anchors, seed):
    """Business-day levels with chosen values on chosen dates and a random path in between."""
    dates = pd.bdate_range(start, end)
    rng = np.random.default_rng(seed)
    values = pd.Series(np.nan, index=dates)
    for date, value in anchors.items():
        values[pd.Timestamp(date)] = value
    anchor_positions = [dates.get_loc(pd.Timestamp(d)) for d in sorted(anchors)]
    for left, right in zip(anchor_positions, anchor_positions[1:]):
        steps = right - left
        path = np.cumsum(rng.normal(0, 0.01, steps - 1))
        straight = np.linspace(np.log(values.iloc[left]), np.log(values.iloc[right]), steps + 1)[1:-1]
        values.iloc[left + 1 : right] = np.exp(straight + path - np.linspace(0, path[-1] if len(path) else 0, steps - 1))
    return values


THREE_YEARS = pd.DataFrame(
    {
        "A": daily_levels("2021-06-01", "2023-03-31", {"2021-06-01": 100.0, "2021-12-31": 110.0, "2022-12-30": 99.0, "2023-03-31": 108.9}, 1),
        "B": daily_levels("2021-06-01", "2023-03-31", {"2021-06-01": 50.0, "2021-12-31": 45.0, "2022-12-30": 54.0, "2023-03-31": 59.4}, 2),
    }
)
WHOLE_YEARS = pd.DataFrame(
    {"A": daily_levels("2022-01-03", "2023-12-29", {"2022-01-03": 80.0, "2022-12-30": 92.0, "2023-12-29": 82.8}, 3)}
)


def returns_from(s, levels, what):
    result = s.call("calendar_returns", levels)
    expect.true(isinstance(result, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    return result


def expect_years(result, expected, what):
    try:
        years = [int(y) for y in result.index]
    except (TypeError, ValueError):
        raise CheckFailed(f"The index of `{what}` should hold years such as 2021, but it holds {short(list(result.index))}.") from None
    first = expected.index[0]
    if years == list(expected.index[1:]):
        raise CheckFailed(
            f"`{what}` has no row for {first}, the first year in the data. It is a part year, but it has a return: "
            "from the first close in the data to the last close of that year."
        )
    expect.equal(years, list(expected.index), what=f"list({what}.index)")
    for column in expected.columns:
        expect.true(column in result.columns, f"`{what}` has no column {column!r}; its columns are {list(result.columns)}.")
        expect.seq_close(list(result[column]), list(expected[column]), tol=1e-9, what=f"{what}[{column!r}]")


def bar_chart(s, returns, part_years):
    fig = s.call("returns_bar_chart", returns, part_years)
    if not isinstance(fig, Figure):
        raise CheckFailed(
            f"`returns_bar_chart(returns, part_years)` should return the Figure it drew on, but it returned "
            f"{short(fig)} ({type(fig).__name__})."
        )
    axes = [ax for ax in fig.axes if ax.containers]
    if not axes:
        plt.close(fig)
        raise CheckFailed("The figure has no bars. Draw them with `ax.bar(...)`, one call per column.")
    fig.canvas.draw()
    return fig, axes[0]


def bars_for(ax, column, values):
    """The bars showing `values` (decimals), in percent or as decimals under a PercentFormatter."""
    formatter = ax.yaxis.get_major_formatter()
    decimal_ok = isinstance(formatter, PercentFormatter) and abs(formatter.xmax - 1) < 1e-12
    candidates = [c for c in ax.containers if isinstance(c, BarContainer)]
    labelled = [c for c in candidates if c.get_label() == column] or candidates
    for container in labelled:
        patches = sorted(container.patches, key=lambda p: p.get_x())
        heights = np.array([p.get_height() for p in patches], dtype=float)
        if heights.shape != (len(values),):
            continue
        if np.allclose(heights, np.asarray(values) * 100, atol=1e-6):
            return container, "percent"
        if np.allclose(heights, np.asarray(values), atol=1e-9):
            return container, "decimal" if not decimal_ok else "percent"
    return None, None


@check("calendar_returns: one row per year, from the previous year's last close", concept="ds.pandas_resample",
       feedback="A year's return runs from the last close of the year before to the last close of the year, and "
       "the first year runs from the first close in the data. Starting a year from its own first close leaves out "
       "the move on its first trading day.")
def three_years(s):
    result = returns_from(s, THREE_YEARS, "calendar_returns(levels)")
    expected = pd.DataFrame({"A": [0.10, -0.10, 0.10], "B": [-0.10, 0.20, 0.10]}, index=[2021, 2022, 2023])
    expect_years(result, expected, "calendar_returns(levels)")


@check(
    "calendar_returns: the first year is measured from the first close, not dropped",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="Here the data starts on the first trading day of 2022, so 2022's return runs from that first close "
    "to the last close of 2022, and 2023's from there to the last close of 2023. `pct_change()` on year-end "
    "values leaves the first year empty; it has a return all the same.",
)
def first_year(s):
    result = returns_from(s, WHOLE_YEARS, "calendar_returns(levels)")
    expected = pd.DataFrame({"A": [0.15, -0.10]}, index=[2022, 2023])
    expect_years(result, expected, "calendar_returns(levels)")
    expect.true(not result.isna().any().any(), "`calendar_returns(levels)` contains NaN. Every year in the data has a return.")


@check(
    "calendar_returns: the index holds the years as integers and the input is unchanged",
    category="edge",
    concept="ds.pandas_resample",
    feedback="`levels.resample(\"YE\").last()` is indexed by year-end dates; `.index.year` turns them into "
    "the years. Build a new DataFrame rather than changing the one you were given.",
)
def index_and_input(s):
    levels = THREE_YEARS.copy()
    result = s.fn("calendar_returns")(levels)
    expect.true(isinstance(result, pd.DataFrame), f"`calendar_returns(levels)` should return a DataFrame, but it returned {short(result)}.")
    expect.true(
        all(isinstance(y, (int, np.integer)) for y in result.index),
        f"The index should hold the years as integers (2021), but it holds {short(list(result.index))}.",
    )
    expect.equal(list(result.columns), ["A", "B"], what="list(calendar_returns(levels).columns)")
    try:
        pd.testing.assert_frame_equal(levels, THREE_YEARS)
    except AssertionError:
        raise CheckFailed("`calendar_returns` changed the DataFrame it was given.") from None


@check(
    "calendar_returns on the trust's data: the model and the index, year by year",
    category="numerical",
    concept="ds.pandas_pct_change",
    feedback="Compare your table with the year-end values of `levels` by hand: 2024 should run from the close "
    "on 29 December 2023 to the close on 31 December 2024.",
)
def trust_years(s):
    closes, dates = {}, []
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] in CORE:
                closes.setdefault(row["ticker"], []).append(float(row["close"]))
                if row["ticker"] == CORE[0]:
                    dates.append(row["date"])
    with open("index.csv", encoding="utf-8", newline="") as handle:
        index_levels = [float(row["level"]) for row in csv.DictReader(handle)]
    model = [sum(0.10 * 100 * closes[t][i] / closes[t][0] for t in CORE) for i in range(len(dates))]
    last_of_year, first_position = {}, 0
    for position, date in enumerate(dates):
        last_of_year[int(date[:4])] = position
    expected = {"Core Equity": [], "Index": []}
    start = first_position
    for year in sorted(last_of_year):
        end = last_of_year[year]
        expected["Core Equity"].append(model[end] / model[start] - 1)
        expected["Index"].append(index_levels[end] / index_levels[start] - 1)
        start = end
    levels = pd.DataFrame(
        {"Core Equity": model, "Index": index_levels}, index=pd.to_datetime(dates)
    )
    result = returns_from(s, levels, "calendar_returns(levels)")
    expect_years(result, pd.DataFrame(expected, index=sorted(last_of_year)), "calendar_returns(levels)")
    expect.close(round(float(result.loc[2025, "Index"]), 4), 0.1778, tol=1e-4, what="the index's return in 2025")


@check(
    "returns_bar_chart: one bar per year for each column, its height the return in percent",
    concept="ds.matplotlib_basics",
    feedback="Draw each column with its own `ax.bar(...)` call, labelled with the column name, shifting the x "
    "positions by a fraction of a bar width so the groups sit side by side. The heights are the returns "
    "multiplied by 100, because the axis is in percent.",
)
def bar_heights(s):
    fig, ax = bar_chart(s, RETURNS, (2023, 2026))
    try:
        for column in RETURNS.columns:
            container, unit = bars_for(ax, column, list(RETURNS[column]))
            expect.true(container is not None, f"No set of bars shows the {column!r} returns, one bar per year, in year order.")
            expect.true(
                unit == "percent",
                f"The {column!r} bars are decimals (0.0856) on an axis labelled in percent. Multiply by 100 when you draw them.",
            )
        expect.true(ax.get_legend() is not None, "The chart needs a legend saying which bars are which. Pass `label=column` and call `ax.legend()`.")
    finally:
        plt.close(fig)


@check(
    "The bars stand on zero and the axis includes zero",
    concept="ds.chart_design",
    feedback="A bar shows its value by its length, measured from zero. Leave the bars' baseline at zero and do "
    "not set y-limits that cut it off: a truncated axis makes small differences look large.",
)
def zero_baseline(s):
    fig, ax = bar_chart(s, RETURNS, (2023, 2026))
    try:
        for container in ax.containers:
            for patch in container.patches:
                expect.true(abs(patch.get_y()) < 1e-9, f"A bar starts at {patch.get_y():.2f} instead of zero.")
        low, high = ax.get_ylim()
        expect.true(low <= 0 <= high, f"The y-axis runs from {low:.1f} to {high:.1f}, so zero is not on the chart.")
        expect.true(low <= RETURNS.min().min() * 100 and high >= RETURNS.max().max() * 100, "The y-axis cuts off some of the bars.")
    finally:
        plt.close(fig)


@check(
    "Each bar is labelled with its return to one decimal place, and nothing claims more precision",
    category="quality",
    concept="ds.chart_design",
    feedback="`ax.bar_label(bars, fmt=\"%.1f\")` writes each bar's height on it to one decimal place. A label "
    "such as -7.13 claims a precision the committee cannot use and would read as information.",
)
def value_labels(s):
    fig, ax = bar_chart(s, RETURNS, (2023, 2026))
    try:
        texts = [t.get_text().replace("−", "-").strip() for t in ax.texts]
        for column in RETURNS.columns:
            for value in RETURNS[column]:
                label = f"{value * 100:.1f}"
                expect.true(
                    any(text == label or text == label + "%" for text in texts),
                    f"No bar is labelled {label!r}. Label every bar with its return to one decimal place.",
                )
        every_text = texts + [t.get_text() for t in fig.texts] + [title for title in (ax.get_title(loc="left"), ax.get_title())]
        crowded = [text for text in every_text if TOO_PRECISE.search(text)]
        expect.true(not crowded, f"These labels show more than one decimal place: {short(crowded)}.")
    finally:
        plt.close(fig)


@check(
    "Part years are marked with an asterisk, and a note explains it",
    category="edge",
    concept="ds.chart_design",
    feedback="A two-month return beside full-year returns is not like for like. Mark those years in the tick "
    "labels (\"2023*\") and add a note starting with \"*\" that says what the asterisk means, for example "
    "with `fig.text(...)`.",
)
def part_years(s):
    fig, ax = bar_chart(s, RETURNS, (2023, 2026))
    try:
        ticks = sorted(
            (tick.get_position()[0], tick.get_text()) for tick in ax.get_xticklabels() if tick.get_text().strip()
        )
        labels = [text.strip() for _, text in ticks]
        expect.equal(labels, ["2023*", "2024", "2025", "2026*"], what="the x tick labels")
        notes = [t.get_text() for t in fig.texts] + [t.get_text() for t in ax.texts]
        expect.true(any(note.strip().startswith("*") for note in notes), "Add a note to the figure, starting with \"*\", that explains the asterisk.")
    finally:
        plt.close(fig)
    fig, ax = bar_chart(s, RETURNS.loc[[2024, 2025]], ())
    try:
        labels = [tick.get_text().strip() for tick in ax.get_xticklabels() if tick.get_text().strip()]
        expect.true("*" not in "".join(labels), f"With no part years, no tick label should carry an asterisk: {labels}.")
    finally:
        plt.close(fig)


@check(
    "The chart has a title and a y label in percent",
    category="quality",
    concept="ds.chart_design",
    feedback="Say what is shown and in which unit: a title such as \"Calendar-year price returns in USD\" and "
    "a y label of \"Return (%)\".",
)
def chart_labels(s):
    fig, ax = bar_chart(s, RETURNS, (2023, 2026))
    try:
        title = " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right"), fig.get_suptitle() or ""])
        expect.true(title.strip(), "The chart has no title.")
        expect.true("%" in ax.get_ylabel(), f"The y label should give the unit, percent; it is {ax.get_ylabel()!r}.")
    finally:
        plt.close(fig)
