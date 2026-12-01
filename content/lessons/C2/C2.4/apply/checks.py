import math

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from qcheck import CheckFailed, check, chart_title, expect, short

COLUMNS = ["net_margin", "asset_turnover", "roa", "equity_multiplier", "roe", "loss_to_wipe_out"]
# The banks' figures as the brief's file states them: (revenue, net income, assets, equity)
BANKS = {
    ("HKB", 2023): (2160.0, 518.40, 36000.0, 4500.0), ("HKB", 2024): (2280.0, 558.60, 38000.0, 4750.0),
    ("HKB", 2025): (2400.0, 600.00, 40000.0, 5000.0), ("SWB", 2023): (2700.0, 518.40, 72000.0, 4500.0),
    ("SWB", 2024): (2850.0, 558.60, 76000.0, 4750.0), ("SWB", 2025): (3000.0, 600.00, 80000.0, 5000.0),
}


def expected(ticker, year):
    revenue, income, assets, equity = BANKS[(ticker, year)]
    return {"net_margin": income / revenue, "asset_turnover": revenue / assets, "roa": income / assets,
            "equity_multiplier": assets / equity, "roe": income / equity, "loss_to_wipe_out": equity / assets}


def banks():
    return pd.read_csv("two_banks.csv")


def dupont(s, frame, year):
    what = f"bank_dupont(banks, {year})"
    table = s.call("bank_dupont", frame, year)
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(table)}.")
    if list(table.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(table.columns)}.")
    expect.equal([str(t) for t in table.index], ["HKB", "SWB"], what=f"list({what}.index)")
    return table, what


def same(table, what, year, columns=COLUMNS[:5]):
    for ticker in ["HKB", "SWB"]:
        want = expected(ticker, year)
        for column in columns:
            expect.close(float(table.loc[ticker, column]), want[column], tol=1e-12, rel=1e-9,
                         what=f'{what}.loc["{ticker}", "{column}"]')


def figure(s):
    table = pd.DataFrame([expected("HKB", 2025), expected("SWB", 2025)], index=pd.Index(["HKB", "SWB"], name="ticker"))
    fig = s.call("leverage_chart", table)
    if not isinstance(fig, Figure):
        raise CheckFailed(f"`leverage_chart(table)` should return a matplotlib Figure, but it returned {short(fig)}. "
                          "End the function with `return fig`.")
    axes = [ax for ax in fig.axes if any(isinstance(p, Rectangle) for p in ax.patches)]
    if len(axes) != 2:
        raise CheckFailed(f"The figure should have two panels of bars; it has {len(axes)}.")
    return fig, axes


def heights(ax):
    return [round(p.get_height(), 9) for p in ax.patches if isinstance(p, Rectangle)]


@check("Both banks in FY2025: the same ROE, built differently", concept="fin.roe_dupont",
       feedback="Net margin is net income over revenue, asset turnover revenue over total assets, and their product "
       "is ROA; the equity multiplier is total assets over equity, and ROA times it is ROE.")
def fy2025(s):
    table, what = dupont(s, banks(), 2025)
    same(table, what, 2025)


@check("The asset loss that wipes out each bank", concept="fin.leverage_ratios",
       feedback="Equity is wiped out when the loss on assets equals the equity: a fraction equity / assets of the "
       "assets, which is one over the equity multiplier.")
def wipe_out(s):
    table, what = dupont(s, banks(), 2025)
    expect.close(float(table.loc["HKB", "loss_to_wipe_out"]), 0.125, tol=1e-12, what=f'{what}.loc["HKB", "loss_to_wipe_out"]')
    expect.close(float(table.loc["SWB", "loss_to_wipe_out"]), 0.0625, tol=1e-12, what=f'{what}.loc["SWB", "loss_to_wipe_out"]')


@check("Another year, rows in another order", category="edge", concept="fin.roe_dupont",
       feedback="Filter on the year you are given and sort by ticker, whatever order the rows arrive in.")
def fy2023(s):
    table, what = dupont(s, banks().iloc[::-1].reset_index(drop=True), 2023)
    same(table, what, 2023)


@check("A 3% fall in asset values, and a fall large enough to wipe a bank out", concept="fin.leverage_ratios",
       feedback="The share of equity lost is the asset loss times the equity multiplier, because the liabilities "
       "are still owed in full; it cannot exceed 1.0, so cap it.")
def stress(s):
    lost = s.call("equity_lost", banks(), 2025, 0.03)
    if not isinstance(lost, pd.Series):
        raise CheckFailed(f"`equity_lost(banks, 2025, 0.03)` should return a Series, but it returned {short(lost)}.")
    expect.equal([str(t) for t in lost.index], ["HKB", "SWB"], what="list(equity_lost(banks, 2025, 0.03).index)")
    expect.seq_close([float(v) for v in lost], [0.24, 0.48], tol=1e-12, what="equity_lost(banks, 2025, 0.03)")
    lost = s.call("equity_lost", banks(), 2025, 0.08)
    expect.seq_close([float(v) for v in lost], [0.64, 1.0], tol=1e-12, what="equity_lost(banks, 2025, 0.08)")


@check("The chart: two panels, ROA and equity multiplier, one bar per bank", concept="ds.chart_design",
       feedback="Make one figure with two axes (`plt.subplots(1, 2)`): bars of `roa` in one and of "
       "`equity_multiplier` in the other, one bar per bank, and return the figure.")
def chart_bars(s):
    fig, axes = figure(s)
    found = sorted(tuple(heights(ax)) for ax in axes)
    want = sorted([(0.015, 0.0075), (8.0, 16.0)])
    expect.true(found == want, f"The two panels' bar heights should be ROA (0.015 and 0.0075) and the equity "
                f"multiplier (8.0 and 16.0); they are {found}.")
    fig.canvas.draw()
    for ax in axes:
        labels = [t.get_text() for t in ax.get_xticklabels()]
        expect.true("HKB" in labels and "SWB" in labels, f"Each bar should be labelled with its bank's ticker; a panel's "
                    f"x-axis labels are {labels}.")


@check("The chart is honest: titles, labelled axes, bars from zero", category="quality", concept="ds.chart_design",
       feedback="Give each panel a title and a y-axis label, and make the y-axis start at zero (`ax.set_ylim(bottom=0)`). "
       "A bar's length is its message: cut the axis and a doubling stops looking like one.")
def chart_honest(s):
    fig, axes = figure(s)
    for ax in axes:
        expect.true(chart_title(ax).strip() != "", "Each panel needs a title.")
        expect.true(ax.get_ylabel().strip() != "", f"The panel '{chart_title(ax)}' needs a y-axis label.")
        bottom = ax.get_ylim()[0]
        expect.true(bottom <= 1e-12, f"The panel '{chart_title(ax)}' starts its y-axis at {bottom:g}, not at zero.")


@check("The script prints the table and the 3% stress, and the table passed in is unchanged", category="quality",
       concept="fin.roe_dupont",
       feedback="Work on filtered copies of `banks`, and print the FY2025 table and `equity_lost(banks, 2025, 0.03)` "
       "at the end of your script.")
def unchanged(s):
    frame = banks()
    before = frame.copy(deep=True)
    s.call("bank_dupont", frame, 2025)
    s.fn("equity_lost")(frame, 2025, 0.03)
    expect.true(frame.equals(before), "A function changed the `banks` table it was given.")
    expect.true("0.48" in s.stdout and "0.24" in s.stdout, "Your script's output should show the 3% stress: 0.24 and 0.48.")
