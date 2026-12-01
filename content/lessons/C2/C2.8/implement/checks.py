import csv
import math

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

COLUMNS = ["accrual_ratio", "cash_conversion", "dso", "dio", "dpo"]
NAN = math.nan


# ---- an independent reference in plain Python --------------------------------------------------------


def rows(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def div(top, bottom):
    return top / bottom if bottom > 0 else NAN


def reference():
    bal = {(r["ticker"], int(r["fiscal_year"])): r for r in rows("balance_sheet.csv")}
    cfo = {(r["ticker"], int(r["fiscal_year"])): float(r["cash_from_operations_m"]) for r in rows("cash_flow.csv")}
    sector = {r["ticker"]: r["sector"] for r in rows("securities.csv")}
    out = {}
    for r in rows("income_statement.csv"):
        t, y = r["ticker"], int(r["fiscal_year"])
        b, prev = bal[(t, y)], bal.get((t, y - 1))
        ni, rev, cogs = float(r["net_income_m"]), float(r["revenue_m"]), float(r["cost_of_sales_m"])
        avg = NAN if prev is None else (float(b["total_assets_m"]) + float(prev["total_assets_m"])) / 2
        fin = sector[t] == "Financials"
        out[(t, y)] = {
            "accrual_ratio": NAN if math.isnan(avg) else div(ni - cfo[(t, y)], avg),
            "cash_conversion": div(cfo[(t, y)], ni),
            "dso": NAN if fin else div(float(b["receivables_m"]) * 365, rev),
            "dio": NAN if fin else div(float(b["inventory_m"]) * 365, cogs),
            "dpo": NAN if fin else div(float(b["payables_m"]) * 365, cogs),
        }
    return out


def load():
    return (pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv"), pd.read_csv("cash_flow.csv"),
            pd.read_csv("securities.csv"))


def table_of(s, *args, what="quality_metrics(income, balance, cash_flow, securities)"):
    table = s.call("quality_metrics", *args)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.index.names) == ["ticker", "fiscal_year"],
                f"`{what}` should be indexed by `ticker` and `fiscal_year`; its index names are {list(table.index.names)}.")
    expect.true(list(table.columns) == COLUMNS, f"`{what}` should have the columns {COLUMNS}; it has {list(table.columns)}.")
    return table


def compare(table, expected, columns, what):
    keys = sorted(expected)
    expect.true(list(table.index) == keys,
                f"`{what}` should have one row per company and year in `income`, sorted; it has {len(table)} rows starting {short(list(table.index)[:3])}.")
    got = table[columns].to_numpy(dtype=float)
    want = np.array([[expected[k][c] for c in columns] for k in keys], dtype=float)
    bad = ~((np.isnan(got) & np.isnan(want)) | np.isclose(got, want, rtol=1e-9, atol=1e-12))
    if bad.any():
        r, c = map(int, np.argwhere(bad)[0])
        raise CheckFailed(f"`{what}.loc[{keys[r]!r}, {columns[c]!r}]` should be {float(want[r, c])!r}, but it is {float(got[r, c])!r}.")


# ---- checks ------------------------------------------------------------------------------------------


@check("One row per company and year, five float columns", concept="fin.accrual_ratio",
       feedback="Start from the income statement's rows, index by `ticker` and `fiscal_year`, sort, and give the "
       "five columns in the order of the brief.")
def shape(s):
    table = table_of(s, *load())
    expect.true(len(table) == 300, f"There should be 300 rows (60 companies x 5 years); there are {len(table)}.")
    for c in COLUMNS:
        expect.true(table[c].dtype == np.float64, f"Column `{c}` should hold floats; it is {table[c].dtype}.")


@check("The accrual ratio uses average total assets, opening FY2021 with FY2020", concept="fin.accrual_ratio",
       feedback="The gap is net income minus operating cash flow. Scale it by the mean of this year's and last "
       "year's total assets; FY2021's opening balance is the FY2020 balance sheet.")
def accruals(s):
    compare(table_of(s, *load()), reference(), ["accrual_ratio"], "metrics")


@check("Cash conversion is undefined for a loss", concept="fin.accruals",
       feedback="CFO divided by a negative net income gives a negative number that sorts as 'poor conversion' when "
       "it means nothing at all. Keep the ratio only where net income is positive.")
def conversion(s):
    table = table_of(s, *load())
    compare(table, reference(), ["cash_conversion"], "metrics")
    expect.true(math.isnan(float(table.loc[("HXR", 2025), "cash_conversion"])), "Helix Renewables made a loss in FY2025: its cash conversion should be NaN.")


@check("Working-capital days on year-end balances and a 365-day year", concept="fin.working_capital",
       feedback="DSO is receivables over revenue, DIO inventory over cost of sales, DPO payables over cost of sales, "
       "each times 365, all from the same year.")
def days(s):
    table = table_of(s, *load())
    compare(table, reference(), ["dso", "dio", "dpo"], "metrics")
    expect.true(abs(float(table.loc[("TMH", 2025), "dio"]) - 103.0) < 0.5, "Tamar Homeware's FY2025 DIO should be about 103 days.")


@check("Financials have no working-capital days", category="edge", concept="fin.red_flags",
       feedback="The firm's template gives banks and insurers no receivables, inventory, payables or cost of sales. "
       "A DSO of zero would claim they collect instantly; the honest answer is undefined.")
def financials(s):
    table = table_of(s, *load())
    for t in ["GRB", "IRA", "PNF"]:
        values = table.loc[t, ["dso", "dio", "dpo"]].to_numpy(dtype=float)
        expect.true(np.isnan(values).all(), f"{t} is in Financials: its dso, dio and dpo should all be NaN.")


@check("Missing last year, zero cost of sales: undefined, never infinite", category="edge", concept="fin.accrual_ratio",
       feedback="Without last year's balance sheet the average assets are unknown, so the accrual ratio is NaN. A "
       "zero denominator makes a measure undefined, not infinite.")
def awkward(s):
    income = pd.DataFrame({"ticker": ["NEW", "NEW", "SVC"], "fiscal_year": [2024, 2025, 2025], "revenue_m": [50.0, 60.0, 30.0],
                           "cost_of_sales_m": [20.0, 24.0, 0.0], "net_income_m": [5.0, 6.0, 3.0]})
    balance = pd.DataFrame({"ticker": ["NEW", "NEW", "SVC", "SVC"], "fiscal_year": [2024, 2025, 2024, 2025],
                            "total_assets_m": [100.0, 140.0, 40.0, 60.0], "receivables_m": [10.0, 12.0, 3.0, 6.0],
                            "inventory_m": [4.0, 6.0, 0.0, 0.0], "payables_m": [2.0, 3.0, 1.0, 1.0]})
    cash_flow = pd.DataFrame({"ticker": ["NEW", "NEW", "SVC"], "fiscal_year": [2024, 2025, 2025],
                              "cash_from_operations_m": [4.0, 3.0, 5.0]})
    securities = pd.DataFrame({"ticker": ["NEW", "SVC"], "sector": ["Industrials", "Technology"]})
    table = table_of(s, income, balance, cash_flow, securities, what="quality_metrics(...) on two invented companies")
    values = table.to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "No value may be infinite.")
    expect.true(math.isnan(float(table.loc[("NEW", 2024), "accrual_ratio"])), "NEW has no FY2023 balance sheet, so its FY2024 accrual ratio is NaN.")
    expect.close(float(table.loc[("NEW", 2025), "accrual_ratio"]), (6.0 - 3.0) / 120.0, tol=1e-12, what="metrics.loc[('NEW', 2025), 'accrual_ratio']")
    expect.close(float(table.loc[("SVC", 2025), "dso"]), 6.0 / 30.0 * 365, tol=1e-9, what="metrics.loc[('SVC', 2025), 'dso']")
    expect.true(math.isnan(float(table.loc[("SVC", 2025), "dio"])) and math.isnan(float(table.loc[("SVC", 2025), "dpo"])),
                "SVC has no cost of sales, so its DIO and DPO are undefined.")


@check("The inputs are not changed", category="quality", concept="fin.accrual_ratio",
       feedback="Merge into new tables. Adding a shifted year column to `balance` itself changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("quality_metrics", *load())
