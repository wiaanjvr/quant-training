import csv
import math
import re

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["name", "sector", "market_cap_m", "pe", "ev_ebitda"]
_CACHE = {}


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def reference(year):
    """Independent reference from the raw files: the last close of the fiscal year over that year's accounts."""
    if year in _CACHE:
        return _CACHE[year]
    if "raw" not in _CACHE:
        _CACHE["raw"] = (rows("fundamentals.csv"), rows("securities.csv"), rows("prices.csv"))
    fundamentals, securities, prices = _CACHE["raw"]
    fy = {r["ticker"]: r for r in fundamentals if int(r["fiscal_year"]) == year}
    last = max(r["date"] for r in prices if r["date"].startswith(str(year)))
    close = {r["ticker"]: float(r["close"]) for r in prices if r["date"] == last}
    out = {}
    for r in securities:
        t = r["ticker"]
        cap = close[t] * float(fy[t]["shares_m"])
        income, ebitda, debt = float(fy[t]["net_income_m"]), float(fy[t]["ebitda_m"]), float(fy[t]["total_debt_m"])
        out[t] = {
            "name": r["name"],
            "sector": r["sector"],
            "market_cap_m": cap,
            "pe": cap / income if income > 0 else math.nan,
            "ev_ebitda": (cap + debt) / ebitda if ebitda > 0 and r["sector"] != "Financials" else math.nan,
        }
    table = pd.DataFrame.from_dict(out, orient="index")[COLUMNS]
    table.index.name = "ticker"
    _CACHE[year] = table
    return table


def inputs():
    return pd.read_csv("fundamentals.csv"), pd.read_csv("securities.csv"), pd.read_csv("prices.csv", parse_dates=["date"])


def player_table(s, *args):
    table = s.call("multiples_at", *args)
    expect.true(isinstance(table, pd.DataFrame), f"`multiples_at(...)` should return a DataFrame, but it returned {short(table)}.")
    expect.equal(list(table.columns), COLUMNS, what="list(multiples_at(...).columns)")
    return table


def compare(table, expected, columns=("market_cap_m", "pe", "ev_ebitda")):
    for ticker in expected.index:
        expect.true(ticker in table.index, f"The table has no row for {ticker}.")
        for column in columns:
            want, got = expected.at[ticker, column], table.at[ticker, column]
            what = f'multiples_at(...).loc["{ticker}", "{column}"]'
            if pd.isna(want):
                expect.true(pd.isna(got), f"`{what}` should be NaN (not meaningful), but it is {float(got)!r}.")
            else:
                expect.true(not pd.isna(got), f"`{what}` should be {want:.4f}, but it is NaN.")
                expect.close(float(got), float(want), tol=1e-6, what=what)


def view(s, table, multiple, label):
    fig = s.call("sector_view", table, multiple, label)
    if not (hasattr(fig, "data") and hasattr(fig, "layout") and hasattr(fig, "to_json")):
        raise CheckFailed(f"`sector_view(table, {multiple!r}, {label!r})` should return a Plotly figure, but it returned {short(fig)}.")
    return fig


def points(fig):
    """Every plotted point as (x, y, the strings a hover box can show for it)."""
    out = []
    for trace in fig.data:
        xs = getattr(trace, "x", None)
        ys = getattr(trace, "y", None)
        if xs is None or ys is None:
            continue
        xs, ys = list(xs), list(ys)
        sources = []
        for attribute in ("hovertext", "text"):
            value = getattr(trace, attribute, None)
            if value is not None and not isinstance(value, str) and len(value) == len(xs):
                sources.append([[str(item)] for item in value])
        customdata = getattr(trace, "customdata", None)
        if customdata is not None and len(customdata) == len(xs):
            sources.append([[str(item) for item in np.atleast_1d(row)] for row in customdata])
        for i, (x, y) in enumerate(zip(xs, ys)):
            labels = set()
            for source in sources:
                labels.update(source[i])
            out.append((x, y, labels))
    return out


def expect_every_company(fig, table, multiple):
    expected = table.dropna(subset=[multiple])
    found = {}
    for x, y, labels in points(fig):
        matches = [t for t in expected.index if t in labels or expected.at[t, "name"] in labels]
        if not matches:
            raise CheckFailed(
                f"A point at x = {x!r} has no company name in its hover box, or belongs to a company whose {multiple} "
                "is not meaningful. Use `hover_name=\"name\"` and plot only the companies with a value."
            )
        ticker = matches[0]
        try:
            value = float(x)
        except (TypeError, ValueError):
            raise CheckFailed(f"The points' x values should be the {multiple} itself, but {ticker}'s point has x = {x!r}.") from None
        expect.close(value, float(expected.at[ticker, multiple]), tol=1e-6, what=f"the x position of {ticker}'s point")
        expect.equal(str(y), expected.at[ticker, "sector"], what=f"the y position (sector) of {ticker}'s point")
        found[ticker] = found.get(ticker, 0) + 1
    missing = sorted(set(expected.index) - set(found))
    expect.true(not missing, f"These companies have a meaningful {multiple} but are not on the chart: {missing}.")
    twice = sorted(t for t, n in found.items() if n > 1)
    expect.true(not twice, f"These companies are drawn more than once: {twice}.")


def axis_share(fig, values):
    """The share of the x-axis taken by the middle 80% of the values, measured on the axis's own scale."""
    axis = fig.layout.xaxis
    log = axis.type == "log"
    plotted = np.asarray(values, dtype=float)
    scale = np.log10(plotted) if log else plotted
    if axis.range is not None:
        low, high = (float(v) for v in axis.range)
        outside = int(((scale < low - 1e-9) | (scale > high + 1e-9)).sum())
        if outside:
            sits = "company sits" if outside == 1 else "companies sit"
            them = "it" if outside == 1 else "them"
            raise CheckFailed(f"{outside} {sits} outside the x-axis range, where nobody can hover over {them}.")
    else:
        low, high = float(scale.min()), float(scale.max())
    p10, p90 = np.percentile(scale, [10, 90])
    return (p90 - p10) / (high - low)


@check(
    "multiples_at: FY2024 valued at the last close of 2024",
    category="numerical",
    concept="ds.pandas_reshape",
    feedback="A multiple at the end of a fiscal year divides that year's accounts into the price on the last trading "
    "day of the same year, 31 December 2024 here, not the latest price in the file.",
)
def fy2024(s):
    table = player_table(s, *inputs(), 2024)
    compare(table, reference(2024))


@check(
    "multiples_at: losses, negative EBITDA and Financials are not meaningful",
    category="edge",
    concept="ds.outlier_rules",
    feedback="P/E means nothing for a loss; EV/EBITDA means nothing for negative EBITDA, and is not used for "
    "Financials. Mark each NaN rather than leaving a negative multiple in the table.",
)
def not_meaningful(s):
    table = player_table(s, *inputs(), 2024)
    expected = reference(2024)
    for column in ("pe", "ev_ebitda"):
        want = sorted(expected[expected[column].isna()].index)
        got = sorted(table[table[column].isna()].index)
        expect.equal(got, want, what=f"the tickers whose {column} is NaN in FY2024")


@check(
    "flag_extremes: the multiples above the upper fence, Q3 + 1.5 x IQR",
    concept="ds.outlier_rules",
    feedback="Compute the quartiles over the meaningful values only, set the fence at Q3 + 1.5 x (Q3 - Q1), and "
    "return the sorted tickers above it. A flag is a list of companies to look at, not a list to delete.",
)
def flags(s):
    table = reference(2024)
    for column, want in (("pe", ["CSM", "SBT"]), ("ev_ebitda", ["HXR", "SBT"])):
        got = s.call("flag_extremes", table[column])
        expect.true(isinstance(got, list), f"`flag_extremes(table[{column!r}])` should return a list, but it returned {short(got)}.")
        expect.equal(got, want, what=f"flag_extremes(table[{column!r}])")


@check(
    "sector_view: every company with a meaningful P/E is one point, at its value, on its sector, named on hover",
    concept="ds.plotly_interactive",
    feedback="Plot the multiple along the x-axis and the sector along the y-axis, one point per company with a "
    "meaningful value, and give each point the company's name in its hover box (`hover_name=\"name\"`). Every "
    "company with a value belongs on the chart, the extremes included; leave out only the not-meaningful ones.",
)
def every_company(s):
    table = reference(2024)
    fig = view(s, table, "pe", "P/E (x)")
    expect_every_company(fig, table, "pe")


@check(
    "sector_view: one P/E of 120x does not squash the other fifty-four",
    concept="ds.chart_design",
    feedback="On a linear axis Sable's 120x pushes every other company into the left fifth of the chart. Keep it on "
    "the chart at its true value, where Tobias can hover over it, and choose an axis on which the middle 80% of "
    "companies fill at least 30% of the width. Multiples are ratios: think about which scale treats 10x to 20x "
    "the same as 20x to 40x.",
)
def not_squashed(s):
    table = reference(2024)
    fig = view(s, table, "pe", "P/E (x)")
    share = axis_share(fig, table["pe"].dropna())
    expect.true(share >= 0.3, f"The middle 80% of companies fill {share:.0%} of the x-axis; the specification asks for at least 30%.")


@check(
    "The title counts the companies shown and those not meaningful; the axis is labelled",
    category="quality",
    concept="ds.chart_design",
    feedback="Build the title from the data, for example \"P/E (x) by sector: 55 companies, 5 not meaningful\", and "
    "set the x-axis title to the label you were given, so the unit is on the chart.",
)
def titled(s):
    table = reference(2024)
    fig = view(s, table, "pe", "P/E (x)")
    title = fig.layout.title.text or ""
    numbers = re.findall(r"\d+", title)
    expect.true("55" in numbers and "5" in numbers, f"The title should count 55 companies and 5 not meaningful; it reads {title!r}.")
    expect.equal((fig.layout.xaxis.title.text or "").strip(), "P/E (x)", what="the x-axis title")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.pandas_reshape",
    feedback="A hidden case asks for another fiscal year. The price must be the last close of that same fiscal year, "
    "and the accounts must be that year's: nothing from later years.",
)
def other_year(s):
    table = player_table(s, *inputs(), 2023)
    compare(table, reference(2023))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.outlier_rules",
    feedback="A hidden case gives prices that continue after the fiscal year, a company with exactly zero earnings, "
    "and fiscal years with no closing prices, one of them with accounts. Use only closes from inside the year, "
    "treat zero earnings as not meaningful, and raise a ValueError naming the year when either the accounts or "
    "the prices to value them with are missing.",
)
def point_in_time(s):
    fundamentals = pd.DataFrame(
        {
            "ticker": ["AAA", "BBB", "AAA", "BBB"], "fiscal_year": [2030, 2030, 2031, 2031],
            "revenue_m": [100.0] * 4, "ebitda_m": [40.0, 25.0, 44.0, 30.0], "net_income_m": [20.0, 0.0, 22.0, 6.0],
            "total_assets_m": [500.0] * 4, "total_equity_m": [200.0] * 4, "total_debt_m": [60.0, 100.0, 60.0, 90.0],
            "free_cash_flow_m": [5.0] * 4, "shares_m": [10.0, 20.0, 10.0, 20.0], "dividend_per_share": [0.5] * 4,
        }
    )
    securities = pd.DataFrame(
        {"ticker": ["AAA", "BBB"], "name": ["Alpha", "Beta"], "sector": ["Energy", "Utilities"],
         "currency": ["USD", "EUR"], "listed": ["2001-01-01"] * 2, "beta": [1.0, 0.8]}
    )
    prices = pd.DataFrame(
        {"date": pd.to_datetime(["2031-01-02", "2031-01-02", "2030-12-31", "2030-12-31", "2030-12-30", "2030-12-30"]),
         "ticker": ["AAA", "BBB", "AAA", "BBB", "AAA", "BBB"],
         "close": [99.0, 99.0, 42.0, 7.5, 40.0, 7.0], "volume": [100] * 6}
    )
    table = player_table(s, fundamentals, securities, prices, 2030)
    expected = pd.DataFrame(
        {"name": ["Alpha", "Beta"], "sector": ["Energy", "Utilities"], "market_cap_m": [420.0, 150.0],
         "pe": [21.0, math.nan], "ev_ebitda": [12.0, 10.0]},
        index=["AAA", "BBB"],
    )
    compare(table, expected)
    error = expect.raises(ValueError, s.fn("multiples_at"), fundamentals, securities, prices, 2029)
    expect.true("2029" in str(error), "the error names the year")
    error = expect.raises(ValueError, s.fn("multiples_at"), *inputs(), 2022)
    expect.true("2022" in str(error), "the error names the year")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.outlier_rules",
    feedback="A hidden case passes a column with not-meaningful values in it, and another with no extreme values at "
    "all. The quartiles come from the meaningful values only, and when nothing is above the fence the answer is "
    "an empty list.",
)
def fence_hidden(s):
    values = pd.Series(
        [8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 40.0, math.nan, math.nan, math.nan],
        index=["A", "B", "C", "D", "E", "F", "G", "H", "Z", "N1", "N2", "N3"],
    )
    expect.equal(s.call("flag_extremes", values), ["Z"], what="extremes with NaN present")
    calm = pd.Series([10.0, 11.0, 12.0, 13.0, math.nan], index=["A", "B", "C", "D", "E"])
    expect.equal(s.call("flag_extremes", calm), [], what="no extremes")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.chart_design",
    feedback="A hidden case draws a different multiple with two far more extreme values and a few companies that "
    "are not meaningful. Every meaningful company must still be on the chart at its true value with its name on "
    "hover, the extremes included, and the middle of the distribution must still fill a fair share of the axis.",
)
def extremes_hidden(s):
    values = list(np.geomspace(6, 40, 24)) + [160.0, 240.0, math.nan, math.nan, math.nan]
    sectors = ["Energy", "Utilities", "Materials", "Industrials"]
    table = pd.DataFrame(
        {
            "name": [f"Company {i:02d}" for i in range(len(values))],
            "sector": [sectors[i % 4] for i in range(len(values))],
            "market_cap_m": [1000.0] * len(values),
            "pe": [15.0] * len(values),
            "ev_ebitda": values,
        },
        index=pd.Index([f"C{i:02d}" for i in range(len(values))], name="ticker"),
    )
    fig = view(s, table, "ev_ebitda", "EV/EBITDA (x)")
    expect_every_company(fig, table, "ev_ebitda")
    expect.true(axis_share(fig, table["ev_ebitda"].dropna()) >= 0.3, "not squashed")
    numbers = re.findall(r"\d+", fig.layout.title.text or "")
    expect.true("26" in numbers and "3" in numbers, "title counts")
