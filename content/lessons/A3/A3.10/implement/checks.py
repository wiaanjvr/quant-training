import csv
import math
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PathCollection
from matplotlib.figure import Figure

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["name", "sector", "market_cap_m", "pe", "ev_ebitda"]
LOSSES = ["ELB", "HLD", "HXR", "LDR", "SBT", "TRS"]
_CACHE = {}


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def reference():
    """Independent reference built from the raw files with the csv module."""
    if "table" in _CACHE:
        return _CACHE["table"]
    fundamentals = rows("fundamentals.csv")
    year = max(int(r["fiscal_year"]) for r in fundamentals)
    fy = {r["ticker"]: r for r in fundamentals if int(r["fiscal_year"]) == year}
    prices = rows("prices.csv")
    last = max(r["date"] for r in prices)
    close = {r["ticker"]: float(r["close"]) for r in prices if r["date"] == last}
    out = {}
    for r in rows("securities.csv"):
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
    _CACHE["table"] = pd.DataFrame.from_dict(out, orient="index")[COLUMNS]
    return _CACHE["table"]


def inputs():
    return (
        pd.read_csv("fundamentals.csv"),
        pd.read_csv("securities.csv"),
        pd.read_csv("prices.csv", parse_dates=["date"]),
    )


def player_table(s):
    result = s.call("valuation_table", *inputs())
    expect.true(isinstance(result, pd.DataFrame), f"`valuation_table(fundamentals, securities, prices)` should return a DataFrame, but it returned {short(result)}.")
    return result


def column_of(table, column):
    expect.true(column in table.columns, f"The table has no {column!r} column; its columns are {list(table.columns)}.")
    return table[column]


def compare(actual, expected, column, tol=1e-6):
    for ticker, want in expected.items():
        expect.true(ticker in actual.index, f"The table has no row for {ticker}.")
        got = actual[ticker]
        if math.isnan(want):
            expect.true(pd.isna(got), f'`table.loc["{ticker}", "{column}"]` should be NaN (not meaningful), but it is {float(got)!r}.')
        else:
            expect.true(not pd.isna(got), f'`table.loc["{ticker}", "{column}"]` should be {want:.4f}, but it is NaN.')
            expect.close(float(got), want, tol=tol, what=f'table.loc["{ticker}", "{column}"]')


def chart(s, table, column, label):
    fig = s.call("distribution_chart", table, column, label)
    if not isinstance(fig, Figure):
        raise CheckFailed(f"`distribution_chart(table, {column!r}, {label!r})` should return the Figure, but it returned {short(fig)}.")
    axes = sorted(fig.axes, key=lambda ax: ax.get_position().x0)
    if len(axes) != 2:
        plt.close(fig)
        raise CheckFailed(f"The figure should have two panels side by side; it has {len(axes)}.")
    fig.canvas.draw()
    return fig, axes[0], axes[1]


def title_of(ax):
    return " ".join([ax.get_title(loc="left"), ax.get_title(), ax.get_title(loc="right")])


@check(
    "valuation_table: one row per company, indexed by ticker, with the five columns",
    concept="ds.pandas_reshape",
    feedback="Start from the securities table indexed by ticker, keep `name` and `sector`, and add "
    "`market_cap_m`, `pe` and `ev_ebitda`. Columns assigned from Series indexed by ticker line up by ticker.",
)
def table_shape(s):
    table = player_table(s)
    expect.equal(sorted(table.index), sorted(reference().index), what="sorted(table.index)")
    expect.equal(list(table.columns), COLUMNS, what="list(table.columns)")


@check(
    "market_cap_m: the latest close times the latest fiscal year's shares in issue",
    category="numerical",
    concept="ds.pandas_reshape",
    feedback="Use the close on the last date in `prices` (30 October 2026) and the shares from the latest fiscal "
    "year in `fundamentals` (FY2025). Both are in millions of the listing currency once multiplied.",
)
def market_cap(s):
    table = player_table(s)
    compare(column_of(table, "market_cap_m"), reference()["market_cap_m"], "market_cap_m", tol=1e-6)
    expect.close(round(float(table.loc["ALD", "market_cap_m"]), 1), 4392.4, tol=0.05, what='table.loc["ALD", "market_cap_m"]')


@check(
    "pe: market cap over net income for every profitable company",
    concept="ds.seaborn_distributions",
    feedback="P/E is market capitalisation divided by net income, both in millions of the listing currency, so "
    "the currency cancels and no exchange rate is needed.",
)
def pe_values(s):
    table = player_table(s)
    expected = reference()["pe"].dropna()
    compare(column_of(table, "pe"), expected, "pe")


@check(
    "pe: the six loss-makers are not meaningful (NaN), and no P/E is negative",
    category="edge",
    concept="ds.outlier_rules",
    feedback="A loss gives a negative P/E, which is not a cheap share: it is not meaningful. "
    "`(market_cap / net_income).where(net_income > 0)` turns every loss, and zero earnings, into NaN.",
)
def loss_makers(s):
    pe = column_of(player_table(s), "pe")
    missing = sorted(pe[pe.isna()].index)
    expect.equal(missing, LOSSES, what="the tickers whose P/E is NaN")
    expect.true(bool((pe.dropna() > 0).all()), "Some P/Es are zero or negative; they should be NaN.")


@check(
    "ev_ebitda: market cap plus debt over EBITDA, NaN for Financials and negative EBITDA",
    category="edge",
    concept="ds.outlier_rules",
    feedback="Enterprise value here is market cap plus total debt, because the file has no cash. EV/EBITDA is not "
    "meaningful where EBITDA is zero or negative, and it is not used for Financials, whose debt is part of the "
    "business rather than a way of financing it.",
)
def ev_values(s):
    table = player_table(s)
    compare(column_of(table, "ev_ebitda"), reference()["ev_ebitda"], "ev_ebitda")


@check(
    "valuation_table uses the latest year and date it is given, and zero earnings are not meaningful",
    category="edge",
    concept="ds.outlier_rules",
    feedback="Pick the fiscal year and the date with `.max()` rather than writing 2025 or a date into the code, "
    "and test `net_income > 0` and `ebitda > 0`: zero divides into `inf`, which is no more meaningful than a "
    "negative multiple.",
)
def synthetic(s):
    fundamentals = pd.DataFrame(
        {
            "ticker": ["AAA", "BBB", "CCC", "AAA", "BBB", "CCC"],
            "fiscal_year": [2030, 2030, 2030, 2031, 2031, 2031],
            "revenue_m": [100.0] * 6,
            "ebitda_m": [30.0, 20.0, 10.0, 40.0, 0.0, 12.0],
            "net_income_m": [10.0, 5.0, 2.0, 20.0, 0.0, 6.0],
            "total_assets_m": [500.0] * 6,
            "total_equity_m": [200.0] * 6,
            "total_debt_m": [50.0, 80.0, 30.0, 60.0, 90.0, 24.0],
            "free_cash_flow_m": [5.0] * 6,
            "shares_m": [10.0, 20.0, 5.0, 10.0, 20.0, 6.0],
            "dividend_per_share": [0.5] * 6,
        }
    )
    securities = pd.DataFrame(
        {"ticker": ["AAA", "BBB", "CCC"], "name": ["Alpha", "Beta", "Gamma"], "sector": ["Energy", "Utilities", "Financials"],
         "currency": ["USD", "GBP", "ZAR"], "listed": ["2001-01-01"] * 3, "beta": [1.0, 0.8, 1.2]}
    )
    prices = pd.DataFrame(
        {"date": pd.to_datetime(["2032-03-02", "2032-03-02", "2032-03-02", "2032-03-01", "2032-03-01", "2032-03-01"]),
         "ticker": ["AAA", "BBB", "CCC", "AAA", "BBB", "CCC"],
         "close": [42.0, 7.5, 9.0, 40.0, 7.0, 8.0], "volume": [1000] * 6}
    )
    table = s.call("valuation_table", fundamentals, securities, prices)
    expect.true(isinstance(table, pd.DataFrame), f"`valuation_table(...)` should return a DataFrame, but it returned {short(table)}.")
    expected = {
        "market_cap_m": {"AAA": 420.0, "BBB": 150.0, "CCC": 54.0},
        "pe": {"AAA": 21.0, "BBB": math.nan, "CCC": 9.0},
        "ev_ebitda": {"AAA": 12.0, "BBB": math.nan, "CCC": math.nan},
    }
    for column, values in expected.items():
        compare(column_of(table, column), pd.Series(values), column, tol=1e-9)


@check(
    "valuation_table leaves its three input tables unchanged",
    category="edge",
    concept="ds.pandas_reshape",
    feedback="Filter, `set_index` and `copy` into new objects. Adding columns to `securities` itself, or "
    "setting an index in place, changes a table the caller still relies on.",
)
def no_mutation(s):
    originals = inputs()
    copies = [frame.copy() for frame in originals]
    s.fn("valuation_table")(*originals)
    for name, before, after in zip(["fundamentals", "securities", "prices"], copies, originals):
        try:
            pd.testing.assert_frame_equal(after, before)
        except AssertionError:
            raise CheckFailed(f"`valuation_table` changed the `{name}` table it was given.") from None


@check(
    "distribution_chart: a histogram with a KDE on the left, titled with the counts",
    concept="ds.seaborn_distributions",
    feedback="`sns.histplot(values, bins=12, kde=True, ax=left)` on the meaningful values only (`dropna()`). The "
    "title states how many companies are drawn and how many are not meaningful, because a distribution without "
    "its count invites the reader to guess.",
)
def histogram(s):
    table = reference()
    fig, left, right = chart(s, table, "pe", "P/E (x)")
    try:
        counts = sum(p.get_height() for p in left.patches)
        expect.true(abs(counts - 54) < 1e-9, f"The histogram's bars add up to {counts:g} companies; 54 have a meaningful P/E.")
        expect.true(any(len(line.get_xdata()) > 20 for line in left.lines), "The histogram has no KDE curve. Pass `kde=True`.")
        title = title_of(left)
        numbers = re.findall(r"\d+", title)
        expect.true("54" in numbers and "6" in numbers, f"The left title should state 54 companies and 6 not meaningful; it reads {title.strip()!r}.")
    finally:
        plt.close(fig)


@check(
    "distribution_chart: a box plot by sector, highest median first, with every company drawn on top",
    concept="ds.seaborn_distributions",
    feedback="Order the sectors with `table.groupby(\"sector\")[column].median().sort_values(ascending=False).index`, "
    "pass that as `order=` to both `sns.boxplot` and `sns.stripplot`, and draw the strip on the same Axes so that "
    "each of the six or so companies per sector is visible.",
)
def by_sector(s):
    table = reference()
    for column in ("pe", "ev_ebitda"):
        fig, left, right = chart(s, table, column, "x")
        try:
            medians = table.groupby("sector")[column].median().dropna().sort_values(ascending=False)
            ticks = sorted(right.get_yticklabels(), key=lambda t: t.get_position()[1])
            labels = [t.get_text() for t in ticks if t.get_text() in medians.index]
            expect.equal(labels, list(medians.index), what=f"the sectors on the right panel, top to bottom, for {column!r}")
            points = [c for c in right.collections if isinstance(c, PathCollection) and len(c.get_offsets())]
            xs = np.sort(np.concatenate([np.asarray(c.get_offsets())[:, 0] for c in points])) if points else np.array([])
            want = np.sort(table[column].dropna().to_numpy())
            expect.true(
                xs.shape == want.shape and np.allclose(xs, want, atol=1e-6),
                f"The right panel should draw one point per company with a meaningful {column}: {len(want)} points at "
                f"their values. It draws {len(xs)}.",
            )
        finally:
            plt.close(fig)


@check(
    "Both panels carry the label, with the unit",
    category="quality",
    concept="ds.chart_design",
    feedback="Pass `label` to `set_xlabel` on both panels, so the unit, times (x), is never left to the reader.",
)
def labels(s):
    fig, left, right = chart(s, reference(), "ev_ebitda", "EV/EBITDA (x)")
    try:
        expect.equal(left.get_xlabel(), "EV/EBITDA (x)", what="the left panel's x label")
        expect.equal(right.get_xlabel(), "EV/EBITDA (x)", what="the right panel's x label")
        expect.true(title_of(left).strip() and title_of(right).strip(), "Give both panels a title.")
    finally:
        plt.close(fig)
