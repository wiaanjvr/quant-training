import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["ticker", "fiscal_year", "working_capital", "total_debt", "net_debt", "debt_to_equity",
           "net_debt_to_ebitda", "interest_cover"]


def load(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return {(r["ticker"], int(r["fiscal_year"])): {k: v for k, v in r.items()} for r in csv.DictReader(handle)}


def reference():
    """{(ticker, year): {column: value}} from plain Python, for company-years in both files."""
    b, i = load("balance_sheet.csv"), load("income_statement.csv")
    out = {}
    for key in sorted(set(b) & set(i)):
        x, y = b[key], i[key]
        f = lambda row, col: float(row[col])  # noqa: E731
        debt = f(x, "short_term_debt_m") + f(x, "long_term_debt_m")
        net = debt - f(x, "cash_m")
        out[key] = {
            "working_capital": f(x, "receivables_m") + f(x, "inventory_m") - f(x, "payables_m"),
            "total_debt": debt,
            "net_debt": net,
            "debt_to_equity": debt / f(x, "total_equity_m"),
            "net_debt_to_ebitda": net / f(y, "ebitda_m"),
            "interest_cover": f(y, "operating_profit_m") / f(y, "interest_expense_m"),
        }
    return out


def tables():
    return pd.read_csv("balance_sheet.csv"), pd.read_csv("income_statement.csv")


def run(s, balance, income, what="leverage_table(balance, income)"):
    try:
        table = s.fn("leverage_table")(balance, income)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(table)}.")
    if list(table.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(table.columns)}.")
    return table


def compare(table, what, columns=COLUMNS[2:]):
    want = reference()
    keys = [(t, int(y)) for t, y in zip(table["ticker"], table["fiscal_year"])]
    if 2020 in {y for _, y in keys}:
        raise CheckFailed(f"`{what}` has rows for FY2020. FY2020 has a balance sheet but no income statement, so "
                          "its ratios cannot be computed: keep only company-years in both tables.")
    expect.equal(len(keys), len(want), what=f"len({what})")
    expect.true(keys == sorted(want), f"The rows of `{what}` should be sorted by ticker, then fiscal_year.")
    for position, key in enumerate(keys):
        for column in columns:
            got, expected = float(table[column].iloc[position]), want[key][column]
            if math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {key[0]} in {key[1]}; it should be {expected!r}.")


@check("300 company-years, sorted, numbered from 0, with the eight columns", concept="fin.balance_sheet",
       feedback="An inner merge on ticker, fiscal year and currency keeps exactly the company-years in both "
       "statements. Sort by ticker and year and `reset_index(drop=True)`.")
def layout(s):
    table = run(s, *tables())
    expect.equal(len(table), 300, what="len(leverage_table(balance, income))")
    expect.equal(list(table.index), list(range(300)), what="list(leverage_table(balance, income).index)")
    compare(table, "leverage_table(balance, income)", columns=[])


@check("Mersey Grid in FY2025", concept="fin.net_debt",
       feedback="Working capital is receivables plus inventory less payables: current assets less current "
       "liabilities would count cash and short-term debt, which belong in net debt. Net debt is short-term plus "
       "long-term debt, less cash. Interest cover is operating profit over interest expense.")
def msg_2025(s):
    table = run(s, *tables())
    row = table[(table["ticker"] == "MSG") & (table["fiscal_year"] == 2025)]
    expect.equal(len(row), 1, what="rows for MSG in 2025")
    row = row.iloc[0]
    expect.close(float(row["working_capital"]), 651.63, kind="money", what="working_capital for MSG in 2025")
    expect.close(float(row["total_debt"]), 43725.87, kind="money", what="total_debt for MSG in 2025")
    expect.close(float(row["net_debt"]), 42792.50, kind="money", what="net_debt for MSG in 2025")
    expect.close(float(row["debt_to_equity"]), 43725.87 / 14196.71, kind="closed_form", what="debt_to_equity for MSG in 2025")
    expect.close(float(row["net_debt_to_ebitda"]), 42792.50 / 5499.42, kind="closed_form", what="net_debt_to_ebitda for MSG in 2025")
    expect.close(float(row["interest_cover"]), 3802.03 / 2546.69, kind="closed_form", what="interest_cover for MSG in 2025")


@check("Every measure for every company and year", concept="fin.leverage_ratios",
       feedback="Each column is one line of arithmetic on whole columns of the merged table. Check which "
       "statement each input comes from: debt and cash from the balance sheet, EBITDA, operating profit and "
       "interest from the income statement.")
def all_values(s):
    compare(run(s, *tables()), "leverage_table(balance, income)")


@check("More cash than debt is negative net debt", category="edge", concept="fin.net_debt",
       feedback="Net debt is debt less cash, and it can be negative: net cash. Do not clip it at zero or take "
       "an absolute value; a cash-rich company and an indebted one must not look alike.")
def net_cash(s):
    table = run(s, *tables())
    row = table[(table["ticker"] == "QLN") & (table["fiscal_year"] == 2025)].iloc[0]
    expect.true(float(row["net_debt"]) < 0, f"QLN's FY2025 net_debt should be negative (net cash); it is {float(row['net_debt'])!r}.")
    expect.true(float(row["net_debt_to_ebitda"]) < 0, "QLN's FY2025 net_debt_to_ebitda should be negative.")


@check("A company-year that appears twice raises ValueError", category="edge", concept="ds.pandas_merge",
       feedback="A repeated key in either table makes a merge multiply rows without a word. "
       "`validate=\"one_to_one\"` makes pandas refuse instead.")
def repeated(s):
    balance, income = tables()
    doubled = pd.concat([income, income[(income["ticker"] == "FEL") & (income["fiscal_year"] == 2024)]], ignore_index=True)
    try:
        result = s.fn("leverage_table")(balance, doubled)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"With FEL's 2024 income statement listed twice, `leverage_table` should raise ValueError, "
                          f"but it raised {type(exc).__name__}: {exc}") from None
    raise CheckFailed(f"With FEL's 2024 income statement listed twice, `leverage_table` returned {short(result)} "
                      "instead of raising ValueError.")


@check("Rows in any order give the same table", category="edge", concept="ds.pandas_merge",
       feedback="A merge matches rows by their keys, not their positions; sort the result at the end.")
def shuffled(s):
    balance, income = tables()
    table = run(s, balance.sample(frac=1.0, random_state=11), income.sample(frac=1.0, random_state=12),
                "leverage_table(shuffled balance, shuffled income)")
    compare(table, "leverage_table(shuffled balance, shuffled income)")


@check("Neither table passed in is changed", category="quality", concept="ds.pandas_merge",
       feedback="Add the new columns to the merged table, which is new, not to `balance` or `income`.")
def no_mutation(s):
    balance, income = tables()
    before = balance.copy(deep=True), income.copy(deep=True)
    run(s, balance, income)
    for name, frame, copy in zip(["balance", "income"], (balance, income), before):
        expect.true(frame.equals(copy) and list(frame.columns) == list(copy.columns),
                    f"`leverage_table` changed the `{name}` table it was given.")
