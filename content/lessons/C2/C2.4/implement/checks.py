import csv
import math
import statistics

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["ticker", "fiscal_year", "net_margin", "asset_turnover", "equity_multiplier", "roa", "roe",
           "tax_rate", "nopat", "invested_capital", "roic"]


def load(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return {(r["ticker"], int(r["fiscal_year"])): r for r in csv.DictReader(handle)}


def reference():
    i_rows, b_rows = load("income_statement.csv"), load("balance_sheet.csv")
    out = {}
    for key in sorted(set(i_rows) & set(b_rows)):
        i = {k: float(v) for k, v in i_rows[key].items() if k.endswith("_m")}
        b = {k: float(v) for k, v in b_rows[key].items() if k.endswith("_m")}
        t = i["tax_expense_m"] / i["pre_tax_income_m"] if i["pre_tax_income_m"] > 0 else 0.0
        nopat = i["operating_profit_m"] * (1 - t)
        ic = b["total_equity_m"] + b["short_term_debt_m"] + b["long_term_debt_m"] - b["cash_m"]
        out[key] = {
            "net_margin": i["net_income_m"] / i["revenue_m"], "asset_turnover": i["revenue_m"] / b["total_assets_m"],
            "equity_multiplier": b["total_assets_m"] / b["total_equity_m"], "roa": i["net_income_m"] / b["total_assets_m"],
            "roe": i["net_income_m"] / b["total_equity_m"], "tax_rate": t, "nopat": nopat, "invested_capital": ic,
            "roic": nopat / ic,
        }
    return out


def tables():
    return pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv")


def reference_frame():
    """The returns table built by the checks, so that sector_medians is judged on its own."""
    rows = [{"ticker": t, "fiscal_year": y, **values} for (t, y), values in reference().items()]
    return pd.DataFrame(rows)[COLUMNS]


def run(s, income, balance, what="returns_table(income, balance)"):
    try:
        table = s.fn("returns_table")(income, balance)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(table)}.")
    if list(table.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(table.columns)}.")
    return table


def compare(table, what, columns):
    want = reference()
    keys = [(t, int(y)) for t, y in zip(table["ticker"], table["fiscal_year"])]
    expect.equal(len(keys), len(want), what=f"len({what})")
    expect.true(keys == sorted(want), f"The rows of `{what}` should be one per company-year in both statements, "
                "sorted by ticker, then fiscal_year.")
    for position, key in enumerate(keys):
        for column in columns:
            got, expected = float(table[column].iloc[position]), want[key][column]
            if math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {key[0]} in {key[1]}; it should be {expected!r}.")


@check("300 company-years with the eleven columns, sorted and numbered from 0", concept="fin.roe_dupont",
       feedback="Merge the two statements one to one on ticker, fiscal year and currency; sort by ticker and year "
       "and `reset_index(drop=True)`.")
def layout(s):
    table = run(s, *tables())
    expect.equal(list(table.index), list(range(300)), what="list(returns_table(income, balance).index)")
    compare(table, "returns_table(income, balance)", columns=[])


@check("Tamar Homeware in FY2025", concept="fin.roic",
       feedback="ROE divides net income by year-end equity. ROIC divides NOPAT, operating profit after tax at the "
       "company's own rate, by equity plus net debt.")
def tamar(s):
    table = run(s, *tables())
    row = table[(table["ticker"] == "TMH") & (table["fiscal_year"] == 2025)].iloc[0]
    expect.close(float(row["roe"]), 63.63 / 466.50, kind="closed_form", what="roe for TMH in 2025")
    expect.close(float(row["nopat"]), 96.91 * (1 - 17.63 / 81.26), kind="closed_form", what="nopat for TMH in 2025")
    expect.close(float(row["invested_capital"]), 466.50 + 85.88 + 268.66 - 215.62, kind="money", what="invested_capital for TMH in 2025")
    expect.close(float(row["roic"]), 96.91 * (1 - 17.63 / 81.26) / 605.42, rel=1e-9, what="roic for TMH in 2025")


@check("Every DuPont factor, and their product equals ROE", category="numerical", concept="fin.roe_dupont",
       feedback="Net margin, asset turnover and equity multiplier must use the same year-end assets and equity as "
       "ROE, so that revenue and assets cancel and the product is exactly net income over equity.")
def dupont(s):
    table = run(s, *tables())
    compare(table, "returns_table(income, balance)", ["net_margin", "asset_turnover", "equity_multiplier", "roa", "roe"])
    product = table["net_margin"] * table["asset_turnover"] * table["equity_multiplier"]
    worst = float((product - table["roe"]).abs().max())
    expect.true(worst < 1e-12, f"net_margin x asset_turnover x equity_multiplier differs from roe by up to {worst!r}.")


@check("Tax rate, NOPAT, invested capital and ROIC for every company-year", concept="fin.roic",
       feedback="Invested capital is total equity plus net debt (short-term plus long-term debt, less cash). The "
       "tax rate is tax over pre-tax income only when pre-tax income is above zero.")
def roic(s):
    compare(run(s, *tables()), "returns_table(income, balance)", ["tax_rate", "nopat", "invested_capital", "roic"])


@check("A loss year has a tax rate of 0.0", category="edge", concept="fin.roic",
       feedback="With no pre-tax profit there is no tax to save, so the rate is 0.0 and NOPAT equals the operating "
       "loss. Dividing anyway gives a negative rate the moment a loss year carries any tax charge.")
def loss_years(s):
    income, balance = tables()
    income.loc[(income["ticker"] == "HLD") & (income["fiscal_year"] == 2025), "tax_expense_m"] = 4.0
    income.loc[(income["ticker"] == "HLD") & (income["fiscal_year"] == 2025), "net_income_m"] -= 4.0
    table = run(s, income, balance, "returns_table(...) with a tax charge in a loss year")
    row = table[(table["ticker"] == "HLD") & (table["fiscal_year"] == 2025)].iloc[0]
    expect.close(float(row["tax_rate"]), 0.0, tol=1e-12, what="tax_rate for a loss year with a tax charge")
    expect.close(float(row["nopat"]), -163.39, kind="money", what="nopat for that year")


@check("Sector medians for one year", concept="ds.pandas_groupby",
       feedback="Keep the year's rows, attach each ticker's sector from `securities`, then "
       "`groupby(\"sector\")[columns].median()`. The result is indexed by sector, in alphabetical order.")
def medians(s):
    returns = reference_frame()
    securities = pd.read_csv("securities.csv")
    columns = ["roe", "equity_multiplier", "roic"]
    result = s.call("sector_medians", returns, securities, 2025, columns)
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`sector_medians(...)` should return a DataFrame, but it returned {short(result)}.")
    want = reference()
    with open("securities.csv", encoding="utf-8", newline="") as handle:
        sector = {r["ticker"]: r["sector"] for r in csv.DictReader(handle)}
    sectors = sorted(set(sector.values()))
    expect.equal([str(x) for x in result.index], sectors, what="list(sector_medians(...).index)")
    expect.equal(list(result.columns), columns, what="list(sector_medians(...).columns)")
    for name in sectors:
        for column in columns:
            values = [v[column] for (t, y), v in want.items() if y == 2025 and sector[t] == name]
            expect.close(float(result.loc[name, column]), statistics.median(values), tol=1e-12, rel=1e-9,
                         what=f'sector_medians(...).loc["{name}", "{column}"]')


@check("Another year and other columns; inputs unchanged", category="edge", concept="ds.pandas_groupby",
       feedback="Use the year and the columns you are given, in the order given, and work on copies: neither the "
       "returns table nor `securities` should change.")
def other_year(s):
    returns = reference_frame()
    securities = pd.read_csv("securities.csv").sample(frac=1.0, random_state=9)
    before = returns.copy(deep=True), securities.copy(deep=True)
    result = s.call("sector_medians", returns, securities, 2022, ["asset_turnover", "net_margin"])
    want = reference()
    sector = dict(zip(securities["ticker"], securities["sector"]))
    for name in ["Energy", "Utilities"]:
        values = [v["net_margin"] for (t, y), v in want.items() if y == 2022 and sector[t] == name]
        expect.close(float(result.loc[name, "net_margin"]), statistics.median(values), tol=1e-12, rel=1e-9,
                     what=f'sector_medians(returns, securities, 2022, ...).loc["{name}", "net_margin"]')
    expect.equal(list(result.columns), ["asset_turnover", "net_margin"], what="list(sector_medians(...).columns)")
    expect.true(returns.equals(before[0]) and securities.equals(before[1]), "`sector_medians` changed a table it was given.")
    income, balance = tables()
    keep = income.copy(deep=True), balance.copy(deep=True)
    run(s, income, balance)
    expect.true(income.equals(keep[0]) and balance.equals(keep[1]), "`returns_table` changed a table it was given.")
