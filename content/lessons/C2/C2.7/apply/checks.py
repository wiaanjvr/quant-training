import csv
import math
import statistics

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

MEASURES = ["gross_margin", "operating_margin", "net_margin", "roic"]
MOVER_COLUMNS = ["sector", "latest", "baseline", "own_change", "sector_change", "relative_change"]
NAN = math.nan


# ---- an independent reference in plain Python --------------------------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def div(top, bottom):
    return top / bottom if bottom > 0 else NAN


def reference_measures():
    bal = {(r["ticker"], int(r["fiscal_year"])): r for r in rows("balance_sheet.csv")}
    out = {}
    for r in rows("income_statement.csv"):
        key = (r["ticker"], int(r["fiscal_year"]))
        b = bal[key]
        revenue = float(r["revenue_m"])
        invested = float(b["total_equity_m"]) + float(b["short_term_debt_m"]) + float(b["long_term_debt_m"]) - float(b["cash_m"])
        pre_tax = float(r["pre_tax_income_m"])
        t = float(r["tax_expense_m"]) / pre_tax if pre_tax > 0 else 0.0
        out[key] = {
            "gross_margin": div(float(r["gross_profit_m"]), revenue),
            "operating_margin": div(float(r["operating_profit_m"]), revenue),
            "net_margin": div(float(r["net_income_m"]), revenue),
            "roic": div(float(r["operating_profit_m"]) * (1 - t), invested),
        }
    return out


def reference_movers(values, sectors, fiscal_year):
    """values: {(ticker, year): number}; sectors: {ticker: sector}. Returns (ordered tickers, rows)."""
    table = {}
    for t, sector in sectors.items():
        latest = values.get((t, fiscal_year), NAN)
        earlier = [v for (tt, y), v in values.items() if tt == t and y < fiscal_year and not math.isnan(v)]
        baseline = sum(earlier) / len(earlier) if earlier else NAN
        table[t] = {"sector": sector, "latest": latest, "baseline": baseline, "own_change": latest - baseline}
    for t, row in table.items():
        peers = [r["own_change"] for r in table.values() if r["sector"] == row["sector"] and not math.isnan(r["own_change"])]
        row["sector_change"] = statistics.median(peers) if peers else NAN
        row["relative_change"] = row["own_change"] - row["sector_change"]
    defined = sorted((t for t in table if not math.isnan(table[t]["relative_change"])), key=lambda t: (-abs(table[t]["relative_change"]), t))
    undefined = sorted(t for t in table if math.isnan(table[t]["relative_change"]))
    return defined + undefined, table


def coverage():
    return {r["ticker"]: r["sector"] for r in rows("securities.csv") if r["sector"] not in ("Financials", "Real Estate", "Utilities")}


# ---- helpers -----------------------------------------------------------------------------------------


def measures_of(s):
    table = s.call("profitability", pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"))
    expect.true(isinstance(table, pd.DataFrame),
                f"`profitability(income, balance)` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.index.names) == ["ticker", "fiscal_year"],
                f"`profitability(income, balance)` should be indexed by `ticker` and `fiscal_year`; its index names are {list(table.index.names)}.")
    expect.true(list(table.columns) == MEASURES, f"The columns should be {MEASURES}; they are {list(table.columns)}.")
    return table


def movers_of(s, measures, securities, measure, what, **kwargs):
    table = s.call("movers", measures, securities, measure, **kwargs)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == MOVER_COLUMNS, f"`{what}` should have the columns {MOVER_COLUMNS}; it has {list(table.columns)}.")
    return table


def compare_movers(table, order, expected, what):
    got = [str(t) for t in table.index]
    expect.true(sorted(got) == sorted(order), f"`{what}` should have one row per company given; it has {len(got)} rows.")
    for t in order:
        for c in MOVER_COLUMNS[1:]:
            want, value = expected[t][c], float(table.loc[t, c])
            label = f"{what}.loc[{t!r}, {c!r}]"
            if math.isnan(want):
                expect.true(math.isnan(value), f"`{label}` should be NaN; it is {value!r}.")
            else:
                expect.close(value, want, tol=1e-12, rel=1e-9, what=label)
    expect.true(got == order, f"`{what}` should be ordered by the size of the relative change, largest first: "
                f"the first five should be {order[:5]}, but they are {got[:5]}.")


def reference_frame():
    ref = reference_measures()
    frame = pd.DataFrame.from_dict(ref, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=["ticker", "fiscal_year"])
    return ref, frame.sort_index()[MEASURES]


# ---- checks ------------------------------------------------------------------------------------------


@check("profitability: four measures for every company and year", concept="fin.margins",
       feedback="Margins divide by the same row's revenue. ROIC is operating profit after tax at the effective rate "
       "over the same year's equity plus net debt, from the balance sheet: join the two statements on ticker and year.")
def measures(s):
    table = measures_of(s)
    ref, _ = reference_frame()
    keys = sorted(ref)
    expect.true(list(table.index) == keys, f"There should be one row per company and year in `income`, sorted; there are {len(table)} rows.")
    got = table.to_numpy(dtype=float)
    want = np.array([[ref[k][c] for c in MEASURES] for k in keys])
    bad = ~((np.isnan(got) & np.isnan(want)) | np.isclose(got, want, rtol=1e-9, atol=1e-12))
    if bad.any():
        r, c = map(int, np.argwhere(bad)[0])
        raise CheckFailed(f"`measures.loc[{keys[r]!r}, {MEASURES[c]!r}]` should be {float(want[r, c])!r}, but it is {float(got[r, c])!r}.")


@check("profitability: undefined where a denominator is not positive", category="edge", concept="fin.roic",
       feedback="A margin needs positive revenue and ROIC needs positive invested capital. Otherwise the measure is "
       "NaN, never infinite and never a misleading negative.")
def undefined_measures(s):
    income = pd.DataFrame({"ticker": ["AAA", "BBB"], "fiscal_year": [2025, 2025], "revenue_m": [0.0, 50.0],
                           "gross_profit_m": [0.0, 20.0], "operating_profit_m": [-3.0, 10.0],
                           "pre_tax_income_m": [-4.0, 8.0], "tax_expense_m": [0.0, 2.0], "net_income_m": [-4.0, 6.0]})
    balance = pd.DataFrame({"ticker": ["AAA", "BBB"], "fiscal_year": [2025, 2025], "total_equity_m": [10.0, 5.0],
                            "short_term_debt_m": [0.0, 1.0], "long_term_debt_m": [0.0, 2.0], "cash_m": [2.0, 30.0]})
    table = s.call("profitability", income, balance)
    expect.true(isinstance(table, pd.DataFrame), f"`profitability(...)` should return a DataFrame; it returned {short(table)}.")
    values = table.to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "No measure may be infinite.")
    expect.true(bool(table.loc[("AAA", 2025), ["gross_margin", "operating_margin", "net_margin"]].isna().all()),
                "AAA has zero revenue, so its three margins are undefined.")
    expect.close(float(table.loc[("AAA", 2025), "roic"]), -3.0 / 8.0, tol=1e-12, what="measures.loc[('AAA', 2025), 'roic']")
    expect.true(math.isnan(float(table.loc[("BBB", 2025), "roic"])), "BBB holds more cash than its equity and debt, so its invested capital is negative and its ROIC undefined.")


@check("movers: own history and sector on FY2025 operating margin", concept="fin.peer_comparison",
       feedback="`baseline` is the company's mean over its earlier years; `own_change` is the latest year minus it; "
       "`sector_change` is the median own change in the sector; `relative_change` is the difference.")
def operating_margin(s):
    ref, frame = reference_frame()
    cov = coverage()
    sec = pd.read_csv("securities.csv")
    table = movers_of(s, frame, sec[sec["ticker"].isin(cov)], "operating_margin", "movers(measures, coverage, 'operating_margin')")
    order, expected = reference_movers({k: v["operating_margin"] for k, v in ref.items()}, cov, 2025)
    compare_movers(table, order, expected, "movers")


@check("The top three on operating margin: Helix, Sable and Halcyon", concept="fin.peer_comparison",
       feedback="Order by the size of the relative change, whichever its sign: a collapse and a recovery are both "
       "changes worth reading.")
def top_three(s):
    _, frame = reference_frame()
    sec = pd.read_csv("securities.csv")
    table = movers_of(s, frame, sec[sec["ticker"].isin(coverage())], "operating_margin", "movers(...)")
    got = [str(t) for t in table.index[:3]]
    expect.true(got == ["HXR", "SBT", "HLD"], f"The first three rows should be ['HXR', 'SBT', 'HLD']; they are {got}.")


@check("Another measure and another year: ROIC in FY2024", concept="fin.roic",
       feedback="`fiscal_year` is the latest year; the baseline averages only the years before it, so FY2025 must "
       "play no part in a FY2024 monitor.")
def roic_2024(s):
    ref, frame = reference_frame()
    cov = coverage()
    sec = pd.read_csv("securities.csv")
    table = movers_of(s, frame, sec[sec["ticker"].isin(cov)], "roic", "movers(measures, coverage, 'roic', fiscal_year=2024)", fiscal_year=2024)
    order, expected = reference_movers({k: v["roic"] for k, v in ref.items()}, cov, 2024)
    compare_movers(table, order, expected, "movers_2024")


@check("Peers are the companies given, undefined values last, ties by ticker", category="edge", concept="ds.pandas_sorting",
       feedback="The sector median uses only the companies in `securities`, not every company in `measures`. Order "
       "by the absolute relative change, then by ticker, with undefined values at the end in ticker order.")
def peers_and_order(s):
    values = {("AAA", 2023): 0.25, ("AAA", 2024): 0.25, ("AAA", 2025): 0.125,
              ("BBB", 2023): 0.5, ("BBB", 2024): 0.5, ("BBB", 2025): 0.625,
              ("CCC", 2023): 0.25, ("CCC", 2024): 0.25, ("CCC", 2025): 0.25,
              ("DDD", 2024): 0.5, ("DDD", 2025): NAN,
              ("EEE", 2023): 0.375, ("EEE", 2024): NAN, ("EEE", 2025): 0.5,
              ("ZZZ", 2023): 0.0, ("ZZZ", 2024): 0.0, ("ZZZ", 2025): 0.875}
    frame = pd.DataFrame({"operating_margin": list(values.values())},
                         index=pd.MultiIndex.from_tuples(list(values), names=["ticker", "fiscal_year"])).sort_index()
    sectors = {"EEE": "Energy", "DDD": "Energy", "CCC": "Energy", "BBB": "Energy", "AAA": "Energy"}
    securities = pd.DataFrame({"ticker": list(sectors), "sector": list(sectors.values())})
    table = movers_of(s, frame, securities, "operating_margin", "movers(small, five_companies, 'operating_margin')")
    order, expected = reference_movers(values, sectors, 2025)
    compare_movers(table, order, expected, "movers")


@check("The inputs are not changed", category="quality", concept="fin.peer_comparison",
       feedback="Build new tables; do not add columns to the measures or the securities you were given.")
def no_mutation(s):
    _, frame = reference_frame()
    sec = pd.read_csv("securities.csv")
    s.expect_no_mutation("movers", frame, sec[sec["ticker"].isin(coverage())], "operating_margin")
    s.expect_no_mutation("profitability", pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"))
