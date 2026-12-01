import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["net_income_m", "non_cash_m", "change_in_working_capital_m", "cash_from_operations_m", "accruals_m"]
LINNET = ("linnet_income_statement.csv", "linnet_balance_sheet.csv", "linnet_cash_flow.csv")
UNIVERSE = ("income_statement.csv", "balance_sheet.csv", "cash_flow.csv")


def rows(name, ticker):
    with open(name, encoding="utf-8", newline="") as handle:
        return {int(r["fiscal_year"]): {k: (v if k in ("ticker", "currency") else float(v)) for k, v in r.items()}
                for r in csv.DictReader(handle) if r["ticker"] == ticker}


def reference(files, ticker):
    """{year: {column: value}} by plain Python: the bridge, one year at a time."""
    inc, bal = rows(files[0], ticker), rows(files[1], ticker)
    out = {}
    for year in sorted(inc):
        if year - 1 not in bal or year not in bal:
            continue
        wc = lambda y: bal[y]["receivables_m"] + bal[y]["inventory_m"] - bal[y]["payables_m"]  # noqa: E731
        ni = inc[year]["net_income_m"]
        non_cash = inc[year]["depreciation_amortisation_m"] + inc[year]["impairment_m"]
        change = -(wc(year) - wc(year - 1))
        cfo = ni + non_cash + change
        out[year] = dict(zip(COLUMNS, [ni, non_cash, change, cfo, ni - cfo]))
    return out


def tables(files):
    return pd.read_csv(files[0]), pd.read_csv(files[1])


def bridge(s, income, balance, ticker, what=None):
    what = what or f'operating_cash_bridge(income, balance, "{ticker}")'
    try:
        result = s.fn("operating_cash_bridge")(income, balance, ticker)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    return result, what


def same(result, what, files, ticker, columns=COLUMNS):
    want = reference(files, ticker)
    try:
        years = [int(y) for y in result.index]
    except (TypeError, ValueError):
        raise CheckFailed(f"The index of `{what}` should be the fiscal years as integers; it is {list(result.index)[:6]}.") from None
    if 2020 in years:
        raise CheckFailed(f"`{what}` has a row for 2020. FY2020 has no income statement and no earlier balance sheet, "
                          "so there is no bridge for it.")
    expect.equal(years, list(want), what=f"list({what}.index)")
    for year in want:
        for column in columns:
            got = float(result.loc[year, column])
            expected = want[year][column]
            if math.isnan(got) or abs(got - expected) > 1e-6:
                raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be {round(expected, 6)!r}.")


@check("Linnet's bridge: the years 2021 to 2025, with the five columns", concept="fin.cash_flow_statement",
       feedback="A bridge year needs that year's income statement and the balance sheets at the start and end of "
       "the year. FY2020 is an opening balance sheet only. Index by fiscal_year as integers.")
def linnet_layout(s):
    result, what = bridge(s, *tables(LINNET), "LNT")
    same(result, what, LINNET, "LNT", columns=["net_income_m", "non_cash_m"])


@check(
    "Linnet's working capital and cash from operations, as Linnet reported them",
    concept="fin.cash_flow_statement",
    feedback="The change in working capital is minus (this year's receivables + inventory - payables, less last "
    "year's). A rise in receivables is cash not yet collected, so it reduces operating cash. If your FY2025 "
    "figure is +22.42 instead of -22.42, the sign is backwards.",
)
def linnet_cfo(s):
    result, what = bridge(s, *tables(LINNET), "LNT")
    expect.close(float(result.loc[2025, "change_in_working_capital_m"]), -22.42, kind="money",
                 what=f"{what}.loc[2025, \"change_in_working_capital_m\"]")
    reported = {y: r["cash_from_operations_m"] for y, r in rows(LINNET[2], "LNT").items()}
    for year, value in reported.items():
        expect.close(float(result.loc[year, "cash_from_operations_m"]), value, kind="money",
                     what=f"{what}.loc[{year}, \"cash_from_operations_m\"] against Linnet's reported {value}")


@check("Accruals: net income less cash from operations", concept="fin.accruals",
       feedback="Accruals are net income minus cash from operations: negative when the company collected more "
       "cash than it reported as profit, positive when profit ran ahead of cash.")
def linnet_accruals(s):
    result, what = bridge(s, *tables(LINNET), "LNT")
    same(result, what, LINNET, "LNT", columns=["accruals_m"])


@check(
    "The same bridge rebuilds Tamar Homeware's reported operating cash flow",
    concept="fin.working_capital",
    feedback="The bridge must work for any company: filter each table to the ticker you are given, so that each "
    "company's working-capital change compares its own balance sheets. If the Linnet checks fail too, the "
    "column named above has the same problem there; fix it first.",
)
def tamar(s):
    income, balance = tables(UNIVERSE)
    result, what = bridge(s, income, balance, "TMH")
    same(result, what, UNIVERSE, "TMH")
    reported = {y: r["cash_from_operations_m"] for y, r in rows("cash_flow.csv", "TMH").items()}
    for year, value in reported.items():
        expect.close(float(result.loc[year, "cash_from_operations_m"]), value, kind="money",
                     what=f"{what}.loc[{year}, \"cash_from_operations_m\"]")


@check("An impairment is added back: Sable Therapeutics' loss becomes positive operating cash",
       category="edge", concept="fin.accruals",
       feedback="Impairments, like depreciation, reduce profit without cash leaving the company. Both belong in "
       "`non_cash_m`. If another column is named above, the Linnet checks show the same problem.")
def sable(s):
    income, balance = tables(UNIVERSE)
    result, what = bridge(s, income, balance, "SBT")
    same(result, what, UNIVERSE, "SBT", columns=["non_cash_m"])
    same(result, what, UNIVERSE, "SBT")


@check("Rows in any order give the same bridge; inputs unchanged; unknown tickers refused", category="edge",
       concept="ds.pandas_filtering",
       feedback="Sort each company's rows by fiscal year before taking differences, work on filtered copies, and "
       "raise ValueError when the filter finds nothing.")
def shuffled(s):
    income, balance = tables(UNIVERSE)
    income, balance = income.sample(frac=1.0, random_state=1), balance.sample(frac=1.0, random_state=2)
    before = income.copy(deep=True), balance.copy(deep=True)
    result, what = bridge(s, income, balance, "CDG", 'operating_cash_bridge(shuffled income, shuffled balance, "CDG")')
    same(result, what, UNIVERSE, "CDG")
    expect.true(income.equals(before[0]) and balance.equals(before[1]), "`operating_cash_bridge` changed a table it was given.")
    try:
        got = s.fn("operating_cash_bridge")(income, balance, "ZZZ")
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f'`operating_cash_bridge(income, balance, "ZZZ")` should raise ValueError, but it raised '
                          f"{type(exc).__name__}: {exc}") from None
    raise CheckFailed(f'`operating_cash_bridge(income, balance, "ZZZ")` should raise ValueError, but it returned {short(got)}.')


@check(
    "Free cash flow adds the negative investment lines",
    concept="fin.free_cash_flow",
    feedback="Capital expenditure and capitalised development are negative in the file. Free cash flow is cash "
    "from operations plus both of them. Subtracting them adds the spending back.",
)
def fcf(s):
    flows = pd.read_csv(LINNET[2])
    result = s.call("free_cash_flow", flows, "LNT")
    if not isinstance(result, pd.Series):
        raise CheckFailed(f'`free_cash_flow(cash_flow, "LNT")` should return a Series, but it returned {short(result)}.')
    expect.equal([int(y) for y in result.index], [2021, 2022, 2023, 2024, 2025], what='list(free_cash_flow(cash_flow, "LNT").index)')
    expect.seq_close([float(v) for v in result], [12.60, 9.35, -3.80, -18.86, -27.24], tol=0.005,
                     what='free_cash_flow(cash_flow, "LNT")')


@check(
    "Free cash flow includes capitalised development",
    category="edge",
    concept="fin.free_cash_flow",
    feedback="The firm's definition includes capitalised development: development spending recorded as an "
    "asset is investment, and leaving it out flatters a software company's free cash flow. The Series is "
    "indexed by fiscal year, oldest first, whatever order the rows arrive in.",
)
def fcf_development(s):
    flows = pd.read_csv(LINNET[2])
    flows["capitalised_development_m"] = [-1.10, -2.40, -3.80, -5.20, -6.90]   # had Linnet capitalised its coding
    flows = flows.iloc[[4, 2, 0, 3, 1]]
    result = s.call("free_cash_flow", flows, "LNT")
    expected = [21.00 - 8.40 - 1.10, 21.95 - 12.60 - 2.40, 22.50 - 26.30 - 3.80, 22.94 - 41.80 - 5.20, 22.96 - 50.20 - 6.90]
    expect.equal([int(y) for y in result.index], [2021, 2022, 2023, 2024, 2025], what="the years of free_cash_flow(...)")
    expect.seq_close([float(v) for v in result], expected, tol=0.005,
                     what="free_cash_flow(...) for a company that capitalises development")
