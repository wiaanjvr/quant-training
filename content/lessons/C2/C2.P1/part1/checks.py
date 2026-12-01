import csv
import math
import shutil
from pathlib import Path

import pandas as pd
from qcheck import CheckFailed, check, expect, short

IDENTITIES = ["gross_profit", "ebitda", "operating_profit", "net_income", "balance_sheet", "equity",
              "operating_cash_flow", "net_income_tie", "cash_roll", "cash_tie", "opening_cash"]
FILES = ["securities.csv", "income_statement.csv", "balance_sheet.csv", "cash_flow.csv"]
NAN = math.nan


# ---- an independent reference from the raw rows -------------------------------------------------------


def rows(folder, name):
    with open(Path(folder) / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def reference(ticker, folder="."):
    """[(identity, year, difference)] in the specified order, computed with plain Python."""
    def by_year(name):
        return {int(r["fiscal_year"]): {k: float(v) for k, v in r.items() if k not in ("ticker", "currency", "fiscal_year")}
                for r in rows(folder, name) if r["ticker"] == ticker}
    inc, bal, cf = by_year("income_statement.csv"), by_year("balance_sheet.csv"), by_year("cash_flow.csv")
    out = []
    for identity in IDENTITIES:
        for y in sorted(inc):
            i, b, c, p = inc[y], bal.get(y), cf.get(y), bal.get(y - 1)
            def f():
                if identity == "gross_profit": return i["gross_profit_m"] - (i["revenue_m"] - i["cost_of_sales_m"])
                if identity == "ebitda": return i["ebitda_m"] - (i["gross_profit_m"] - i["operating_expenses_m"] + i["other_operating_income_m"])
                if identity == "operating_profit": return i["operating_profit_m"] - (i["ebitda_m"] - i["depreciation_amortisation_m"] - i["impairment_m"])
                if identity == "net_income": return i["net_income_m"] - (i["operating_profit_m"] - i["interest_expense_m"] - i["tax_expense_m"])
                if identity == "balance_sheet": return b["total_assets_m"] - (b["total_liabilities_m"] + b["total_equity_m"])
                if identity == "equity": return b["total_equity_m"] - (b["share_capital_m"] + b["retained_earnings_m"])
                if identity == "operating_cash_flow": return c["cash_from_operations_m"] - (c["net_income_m"] + c["depreciation_amortisation_m"] + c["impairment_m"] + c["other_non_cash_m"] + c["change_in_working_capital_m"])
                if identity == "net_income_tie": return c["net_income_m"] - i["net_income_m"]
                if identity == "cash_roll": return c["cash_end_m"] - (c["cash_start_m"] + c["cash_from_operations_m"] + c["cash_from_investing_m"] + c["cash_from_financing_m"])
                if identity == "cash_tie": return c["cash_end_m"] - b["cash_m"]
                return c["cash_start_m"] - p["cash_m"]
            try:
                out.append((identity, y, f()))
            except TypeError:  # a statement missing for this year
                out.append((identity, y, NAN))
    return out


def delivery(name, edits=(), drop=()):
    """Copy the real files into a folder of their own, change some cells and drop some rows."""
    folder = Path("deliveries") / name
    folder.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        shutil.copy(f, folder / f)
    for file, ticker, year, column, value in edits:
        table = pd.read_csv(folder / file)
        mask = (table["ticker"] == ticker) & (table["fiscal_year"] == year)
        table.loc[mask, column] = value
        table.to_csv(folder / file, index=False)
    for file, ticker, year in drop:
        table = pd.read_csv(folder / file)
        table = table[~((table["ticker"] == ticker) & (table["fiscal_year"] == year))]
        table.to_csv(folder / file, index=False)
    return str(folder)


def value(folder, file, ticker, year, column):
    table = pd.read_csv(Path(folder) / file)
    return float(table[(table["ticker"] == ticker) & (table["fiscal_year"] == year)][column].iloc[0])


def company_of(s, ticker, folder=".", what=None):
    what = what or f"load_company({ticker!r})"
    company = s.call("load_company", ticker, folder)
    expect.true(isinstance(company, dict) and {"profile", "income", "balance", "cash_flow"} <= set(company),
                f"`{what}` should return a dict with 'profile', 'income', 'balance' and 'cash_flow'; it returned {short(company)}.")
    return company


def articulation_of(s, company, what):
    table = s.call("articulation", company)
    expect.true(isinstance(table, pd.DataFrame), f"`{what}` should return a DataFrame; it returned {short(table)}.")
    expect.true(list(table.columns) == ["identity", "fiscal_year", "difference", "holds"],
                f"`{what}` should have the columns ['identity', 'fiscal_year', 'difference', 'holds']; it has {list(table.columns)}.")
    return table


def compare(table, expected, what):
    got = [(str(r.identity), int(r.fiscal_year)) for r in table.itertuples()]
    want = [(i, y) for i, y, _ in expected]
    expect.true(got == want, f"`{what}` should have {len(want)} rows, one per identity and year, ordered by identity "
                f"as specified and then by year; its first rows are {got[:3]} and it has {len(got)}.")
    for row, (identity, year, diff) in zip(table.itertuples(), expected):
        label = f"the {identity} row for FY{year}"
        if math.isnan(diff):
            expect.true(math.isnan(float(row.difference)) and not bool(row.holds), f"In `{what}`, {label} should have a NaN difference and not hold.")
        else:
            expect.close(float(row.difference), diff, tol=1e-9, what=f"the difference in {label}")
            expect.true(bool(row.holds) == (abs(diff) <= 0.005), f"In `{what}`, {label} should have holds = {abs(diff) <= 0.005}.")


# ---- checks ------------------------------------------------------------------------------------------


@check("load_company: the profile and three statements indexed by fiscal year", concept="ds.pandas_merge",
       feedback="Filter each statement to the ticker, drop `ticker` and `currency`, and index by `fiscal_year`, sorted. "
       "The profile comes from `securities.csv`.")
def loads(s):
    company = company_of(s, "TMH")
    expect.true(company["profile"] == {"ticker": "TMH", "name": "Tamar Homeware", "sector": "Consumer Discretionary", "currency": "USD"},
                f"`load_company('TMH')['profile']` should be the ticker, name, sector and currency from securities.csv; it is {company['profile']}.")
    for key, years in [("income", list(range(2021, 2026))), ("balance", list(range(2020, 2026))), ("cash_flow", list(range(2021, 2026)))]:
        table = company[key]
        expect.true(isinstance(table, pd.DataFrame) and table.index.name == "fiscal_year" and list(table.index) == years,
                    f"`load_company('TMH')[{key!r}]` should be indexed by fiscal_year {years}.")
        expect.true("ticker" not in table.columns and "currency" not in table.columns,
                    f"`load_company('TMH')[{key!r}]` should not keep the ticker and currency columns.")
    expect.close(float(company["balance"].loc[2025, "inventory_m"]), value(".", "balance_sheet.csv", "TMH", 2025, "inventory_m"),
                 tol=1e-9, what="load_company('TMH')['balance'].loc[2025, 'inventory_m']")


@check("An unknown ticker raises ValueError", category="edge", concept="se.assertions",
       feedback="Look the ticker up in securities.csv first, and raise ValueError if it is not there, rather than "
       "returning empty statements that every later step would misread.")
def unknown(s):
    expect.raises(ValueError, s.fn("load_company"), "ZZZZ", ".", what="load_company('ZZZZ')")


@check("articulation: eleven identities for each year, in order", concept="se.assertions",
       feedback="One row per identity per income-statement year: identities in the specified order, years ascending. "
       "The difference is the left side minus the right side.")
def tmh_identities(s):
    compare(articulation_of(s, company_of(s, "TMH"), "articulation(load_company('TMH'))"), reference("TMH"), "articulation")


@check("Every company articulates, the banks included", concept="se.assertions",
       feedback="The firm's statements hold every identity to the cent. If some company fails, one of your identities "
       "uses the wrong line, the wrong statement or the wrong year.")
def all_companies(s):
    for ticker in pd.read_csv("securities.csv")["ticker"]:
        table = articulation_of(s, company_of(s, ticker), f"articulation(load_company({ticker!r}))")
        bad = table[~table["holds"].astype(bool)]
        if len(bad):
            first = bad.iloc[0]
            raise CheckFailed(f"{ticker}: the {first['identity']} identity does not hold in FY{first['fiscal_year']} "
                              f"(difference {first['difference']!r}), but the firm's statements articulate.")


@check("A broken figure fails exactly the identities it touches", concept="se.assertions",
       feedback="Change one figure and only the identities that use it should fail. Each identity must read its lines "
       "from the right statement and the right year.")
def broken_ebitda(s):
    folder = delivery("ebitda", edits=[("income_statement.csv", "GRB", 2023, "ebitda_m", value(".", "income_statement.csv", "GRB", 2023, "ebitda_m") + 4.0)])
    company = company_of(s, "GRB", folder, "load_company('GRB', broken_delivery)")
    compare(articulation_of(s, company, "articulation(...) on a broken delivery"), reference("GRB", folder), "articulation")


@check("assert_articulates names the first break, and passes good figures", concept="se.assertions",
       feedback="Raise AssertionError with the ticker, the identity and the year (written FY2024) of the first failing "
       "row in the specified order; return None when every identity holds.")
def asserts(s):
    expect.true(s.call("assert_articulates", company_of(s, "ELB")) is None, "`assert_articulates(load_company('ELB'))` should return None: ELB articulates.")
    folder = delivery("cash", edits=[("cash_flow.csv", "ELB", 2024, "cash_end_m", value(".", "cash_flow.csv", "ELB", 2024, "cash_end_m") - 2.5)])
    company = company_of(s, "ELB", folder, "load_company('ELB', broken_delivery)")
    error = expect.raises(AssertionError, s.fn("assert_articulates"), company, what="assert_articulates(...) on a broken delivery")
    message = str(error)
    for part in ["ELB", "cash_roll", "FY2024"]:
        expect.true(part in message, f"The AssertionError should name {part!r}; its message is {message!r}.")


@check("The inputs are not changed", category="quality", concept="se.assertions",
       feedback="Compute the identities on reindexed copies; never add columns to the statements in the dict you were given.")
def no_mutation(s):
    s.expect_no_mutation("articulation", company_of(s, "SBT"))


@check("Hidden check", hidden=True, category="edge", concept="ds.pandas_merge",
       feedback="A hidden delivery has a year missing from one statement. Every identity that needs that year must have "
       "a NaN difference and must not hold, without an error; the other years are unaffected.")
def missing_year(s):
    folder = delivery("missing", drop=[("cash_flow.csv", "HXR", 2023), ("balance_sheet.csv", "HXR", 2021)])
    company = company_of(s, "HXR", folder, "load_company('HXR', hidden_delivery)")
    compare(articulation_of(s, company, "articulation(...) on a hidden delivery"), reference("HXR", folder), "articulation")


@check("Hidden check", hidden=True, category="correctness", concept="se.assertions",
       feedback="Hidden deliveries break a balance sheet total, an opening cash balance and a net income carried into the "
       "cash flow statement. Each identity must read the right statement and, for opening cash, the year before.")
def other_breaks(s):
    folder = delivery("others", edits=[
        ("balance_sheet.csv", "PNF", 2022, "total_liabilities_m", value(".", "balance_sheet.csv", "PNF", 2022, "total_liabilities_m") - 0.01),
        ("balance_sheet.csv", "PNF", 2023, "cash_m", value(".", "balance_sheet.csv", "PNF", 2023, "cash_m") + 0.75),
        ("cash_flow.csv", "PNF", 2025, "net_income_m", value(".", "cash_flow.csv", "PNF", 2025, "net_income_m") + 9.0),
    ])
    company = company_of(s, "PNF", folder, "load_company('PNF', hidden_delivery)")
    compare(articulation_of(s, company, "articulation(...) on a hidden delivery"), reference("PNF", folder), "articulation")
