import csv
import math
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from qcheck import CheckFailed, chart_title, check, expect, short

FLAGS = ["loss_maker", "one_off_items", "receivables_build", "inventory_build", "payables_stretch",
         "rising_accruals", "capitalising_more"]
FILES = ["securities.csv", "prices.csv", "income_statement.csv", "balance_sheet.csv", "cash_flow.csv"]
STORY = ["GRB", "PNF", "HLD", "ELB", "SBT", "HXR", "TRS", "TMH"]
NAN = math.nan


# ---- an independent reference for the flags ----------------------------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def change(values):
    *earlier, latest = values
    earlier = [v for v in earlier if not math.isnan(v)]
    if math.isnan(latest) or not earlier:
        return NAN
    return latest - sum(earlier) / len(earlier)


def reference_flags(ticker):
    sector = {r["ticker"]: r["sector"] for r in rows("securities.csv")}[ticker]
    get = lambda name: {int(r["fiscal_year"]): {k: float(v) for k, v in r.items() if k.endswith("_m")} for r in rows(name) if r["ticker"] == ticker}
    inc, bal, cf = get("income_statement.csv"), get("balance_sheet.csv"), get("cash_flow.csv")
    years = sorted(inc)
    last = years[-1]

    def safe(top, bottom):
        return top / bottom if bottom > 0 else NAN

    cap = [safe(-cf[y]["capitalised_development_m"], inc[y]["operating_expenses_m"] - cf[y]["capitalised_development_m"]) for y in years]
    flags = {
        "loss_maker": inc[last]["net_income_m"] < 0,
        "one_off_items": inc[last]["impairment_m"] != 0 or inc[last]["other_operating_income_m"] != 0,
        "capitalising_more": change(cap) > 0.02,
    }
    if sector == "Financials":
        flags.update(receivables_build=None, inventory_build=None, payables_stretch=None, rising_accruals=None)
    else:
        dso = [safe(bal[y]["receivables_m"] * 365, inc[y]["revenue_m"]) for y in years]
        dio = [safe(bal[y]["inventory_m"] * 365, inc[y]["cost_of_sales_m"]) for y in years]
        dpo = [safe(bal[y]["payables_m"] * 365, inc[y]["cost_of_sales_m"]) for y in years]
        acc = [safe(inc[y]["net_income_m"] - cf[y]["cash_from_operations_m"], (bal[y]["total_assets_m"] + bal[y - 1]["total_assets_m"]) / 2)
               for y in years]
        flags.update(receivables_build=change(dso) > 15, inventory_build=change(dio) > 15, payables_stretch=change(dpo) > 15,
                     rising_accruals=change(acc) > 0.01)
    return {k: flags[k] for k in FLAGS}


# ---- helpers -----------------------------------------------------------------------------------------


def flags_of(s, ticker):
    company = s.call("load_company", ticker)
    flags = s.call("quality_flags", company, s.call("ratios", company))
    what = f"quality_flags(load_company({ticker!r}), ratios(...))"
    expect.true(isinstance(flags, dict) and list(flags) == FLAGS, f"`{what}` should return a dict with the keys {FLAGS} in that order; it returned {short(flags)}.")
    return flags, what


def compare_flags(s, ticker):
    flags, what = flags_of(s, ticker)
    for key, want in reference_flags(ticker).items():
        got = flags[key]
        if want is None:
            expect.true(got is None, f"`{what}[{key!r}]` should be None (not applicable to Financials); it is {got!r}.")
        else:
            expect.true(type(got).__name__ in ("bool", "bool_") and bool(got) == bool(want), f"`{what}[{key!r}]` should be {bool(want)}; it is {got!r}.")


def lines_of(ax):
    return [list(map(float, line.get_ydata())) for line in ax.get_lines() if len(line.get_ydata()) > 1]


def figure_of(s, ticker):
    company = s.call("load_company", ticker)
    fig = s.call("chart_pack", company, s.call("ratios", company))
    expect.true(type(fig).__name__ == "Figure", f"`chart_pack(...)` should return a matplotlib Figure; it returned {short(fig)}.")
    return fig, company


def close_enough(series, values):
    return len(series) == len(values) and all(abs(a - b) < 1e-6 for a, b in zip(series, values))


def broken_delivery():
    folder = Path("deliveries") / "broken"
    folder.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copy(f, folder / f)
    table = pd.read_csv(folder / "cash_flow.csv")
    mask = (table["ticker"] == "TMH") & (table["fiscal_year"] == 2024)
    table.loc[mask, "cash_from_investing_m"] = table.loc[mask, "cash_from_investing_m"] + 3.0
    table.to_csv(folder / "cash_flow.csv", index=False)
    return str(folder)


# ---- checks ------------------------------------------------------------------------------------------


@check("Flags for ordinary companies and loss-makers", concept="fin.accrual_ratio",
       feedback="Each days or ratio flag compares the latest year with the mean of the earlier years, against the "
       "thresholds in the brief. Loss and one-off flags read the latest year only.")
def flags_ordinary(s):
    for ticker in ["TMH", "TRS", "SBT", "HXR", "ALD"]:
        compare_flags(s, ticker)


@check("Financials: four flags are not applicable", concept="fin.accrual_ratio",
       feedback="A bank has no receivables, inventory or payables in the template, and its accrual ratio is a modelling "
       "artefact. Those four flags are None, which says 'does not apply', not False, which would say 'checked and clear'.")
def flags_financials(s):
    for ticker in ["GRB", "PNF", "MMU"]:
        compare_flags(s, ticker)


@check("Flags for every company in the universe", category="edge", concept="fin.accrual_ratio",
       feedback="Every company must produce seven flags without an error. An undefined comparison (no capitalised "
       "development, no history) is False, never an exception.")
def flags_everyone(s):
    for ticker in sorted(r["ticker"] for r in rows("securities.csv")):
        compare_flags(s, ticker)


@check("The chart page: four titled panels drawn from the company's figures", concept="ds.subplots",
       feedback="Use a two-by-two grid. The top-left panel plots revenue and net income, the bottom-right net income and "
       "operating cash flow, each panel with a title and a legend.")
def chart(s):
    fig, company = figure_of(s, "TMH")
    axes = fig.get_axes()
    expect.true(len(axes) == 4, f"The figure should have four panels; it has {len(axes)}.")
    for ax in axes:
        expect.true(chart_title(ax).strip() != "", "Every panel needs a title.")
        expect.true(ax.get_legend() is not None, f"The panel {chart_title(ax)!r} needs a legend.")
    revenue = list(company["income"]["revenue_m"])
    cfo = list(company["cash_flow"]["cash_from_operations_m"])
    expect.true(any(close_enough(line, revenue) for line in lines_of(axes[0])), "The top-left panel should plot revenue by year.")
    expect.true(any(close_enough(line, cfo) for line in lines_of(axes[3])), "The bottom-right panel should plot operating cash flow by year.")
    plt.close(fig)


@check("A bank's chart leaves out the series that are undefined", category="edge", concept="ds.subplots",
       feedback="A series that is NaN in every year draws nothing but still appears in the legend, which tells the reader "
       "a story the chart cannot show. Draw a series only if it has at least one defined value.")
def chart_bank(s):
    fig, _ = figure_of(s, "GRB")
    for ax in fig.get_axes():
        for line in ax.get_lines():
            values = [float(v) for v in line.get_ydata()]
            if len(values) > 1:
                expect.true(not all(math.isnan(v) for v in values), f"The panel {chart_title(ax)!r} draws a series that is undefined in every year.")
    plt.close(fig)


@check("analysis_pack assembles every part for awkward companies", concept="se.assertions",
       feedback="The pack calls load_company, assert_articulates, ratios, peer_table, quality_flags and chart_pack, and "
       "returns their results under the six keys in the brief.")
def packs(s):
    for ticker in STORY:
        pack = s.call("analysis_pack", ticker)
        expect.true(isinstance(pack, dict) and list(pack) == ["profile", "articulation", "ratios", "peers", "flags", "figure"],
                    f"`analysis_pack({ticker!r})` should return a dict with the keys profile, articulation, ratios, peers, flags and figure; it returned {short(pack)}.")
        expect.true(pack["profile"]["ticker"] == ticker and bool(pack["articulation"]["holds"].all()), f"`analysis_pack({ticker!r})` has the wrong profile or articulation.")
        expect.true(list(pack["flags"].values()) == list(reference_flags(ticker).values()), f"`analysis_pack({ticker!r})['flags']` differs from quality_flags.")
        plt.close(pack["figure"])


@check("analysis_pack refuses broken figures and unknown tickers", category="edge", concept="se.assertions",
       feedback="Call assert_articulates before computing anything, so that statements which do not add up stop the pack "
       "with an AssertionError; an unknown ticker stops it with ValueError.")
def refuses(s):
    expect.raises(AssertionError, s.fn("analysis_pack"), "TMH", broken_delivery(), what="analysis_pack('TMH', broken_delivery)")
    expect.raises(ValueError, s.fn("analysis_pack"), "ZZZZ", ".", what="analysis_pack('ZZZZ')")
    plt.close("all")


@check("Hidden check", hidden=True, category="quality", concept="se.unit_tests",
       feedback="Your tests are run against a pack that reports an EV/EBITDA for a bank. A test that builds a bank's "
       "pack and asserts that its EV/EBITDA is undefined catches it.")
def tests_catch_bank(s):
    real = s.fn("analysis_pack")

    def faulty(ticker, folder="."):
        pack = real(ticker, folder)
        if pack["profile"]["sector"] == "Financials":
            pack["peers"].loc["ev_ebitda", "company"] = 9.5
        return pack

    outcomes = s.run_tests()
    expect.true(len(outcomes) >= 2 and all(ok for _, ok, _ in outcomes), "Write at least two test functions that pass against your pack.")
    s.expect_tests_catch("analysis_pack", faulty, "reports an EV/EBITDA for a bank")
    plt.close("all")


@check("Hidden check", hidden=True, category="quality", concept="se.unit_tests",
       feedback="Your tests are run against a pack that reports a P/E for a loss-making company. A test that builds a "
       "loss-maker's pack and asserts that its P/E is undefined catches it.")
def tests_catch_loss(s):
    real = s.fn("analysis_pack")

    def faulty(ticker, folder="."):
        pack = real(ticker, folder)
        if pack["flags"]["loss_maker"]:
            pack["peers"].loc["pe", "company"] = -21.0
        return pack

    s.expect_tests_catch("analysis_pack", faulty, "reports a negative P/E for a loss-maker")
    plt.close("all")
