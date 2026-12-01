import csv
import math

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

NEW = ["gross_margin", "ebitda_margin", "operating_margin", "net_margin", "revenue_growth"]
LINES = {
    "gross_margin": "gross_profit_m",
    "ebitda_margin": "ebitda_m",
    "operating_margin": "operating_profit_m",
    "net_margin": "net_income_m",
}


def rows():
    """The statement as plain dicts: an independent route to every expected value."""
    with open("income_statement.csv", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def expected():
    """{(ticker, year): {column: value}} computed without pandas."""
    found = {}
    revenue = {(r["ticker"], int(r["fiscal_year"])): float(r["revenue_m"]) for r in rows()}
    for r in rows():
        key = (r["ticker"], int(r["fiscal_year"]))
        values = {m: float(r[line]) / float(r["revenue_m"]) for m, line in LINES.items()}
        before = revenue.get((key[0], key[1] - 1))
        values["revenue_growth"] = float("nan") if before is None else revenue[key] / before - 1
        found[key] = values
    return found


def run(s, income):
    what = "add_margins(income)"
    try:
        table = s.fn("add_margins")(income)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(table)}.")
    missing = [c for c in NEW if c not in table.columns]
    if missing:
        raise CheckFailed(f"`{what}` has no column {missing[0]!r}. The five new columns are {NEW}.")
    return table


def compare(table, income, what, columns=NEW):
    """New values against the independent reference, row by row, matched on ticker and year."""
    reference = expected()
    if len(table) != len(income):
        raise CheckFailed(f"`{what}` has {len(table)} rows; it should keep all {len(income)} rows of `income`.")
    for position in range(len(table)):
        row = table.iloc[position]
        key = (row["ticker"], int(row["fiscal_year"]))
        for column in columns:
            got, want = float(row[column]), reference[key][column]
            if math.isnan(want):
                if not math.isnan(got):
                    raise CheckFailed(
                        f"`{what}` gives {column} = {got!r} for {key[0]} in {key[1]}, its first year in the file. "
                        "There is no earlier year of that company to compare with, so it should be NaN."
                    )
                continue
            if math.isnan(got) or abs(got - want) > 1e-9 * max(1.0, abs(want)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {key[0]} in {key[1]}; it should be {want!r}.")


@check(
    "Every row and column of the statement is kept, in order, with five new columns",
    concept="fin.income_statement",
    feedback="Start from a copy of `income` and add columns to it. Selecting a few columns, dropping rows, or "
    "returning a summary loses the statement the margins were computed from.",
)
def shape(s):
    income = pd.read_csv("income_statement.csv")
    table = run(s, income)
    expect.equal(list(table.columns[: len(income.columns)]), list(income.columns), what="the first columns of add_margins(income)")
    expect.equal(len(table), 300, what="len(add_margins(income))")
    expect.equal(list(table["ticker"]), list(income["ticker"]), what="the tickers of add_margins(income), in order")
    expect.equal(list(table["fiscal_year"]), list(income["fiscal_year"]), what="the years of add_margins(income), in order")


@check("Tamar Homeware's FY2025 margins", concept="fin.margins",
       feedback="Each margin is a profit line divided by revenue_m in the same row, as a decimal (0.08, not 8).")
def tmh_2025(s):
    table = run(s, pd.read_csv("income_statement.csv"))
    row = table[(table["ticker"] == "TMH") & (table["fiscal_year"] == 2025)]
    expect.equal(len(row), 1, what="rows for TMH in 2025")
    row = row.iloc[0]
    for column, line in LINES.items():
        expect.close(float(row[column]), float(row[line]) / 1203.22, kind="closed_form", what=f"{column} for TMH in 2025")
    expect.close(float(row["operating_margin"]), 96.91 / 1203.22, kind="closed_form", what="operating_margin for TMH in 2025")


@check("Every margin for every company and year", concept="fin.margins",
       feedback="Divide whole columns: `table[\"net_income_m\"] / table[\"revenue_m\"]` gives every row's net margin at once.")
def all_margins(s):
    income = pd.read_csv("income_statement.csv")
    compare(run(s, income), income, "add_margins(income)", columns=list(LINES))


@check(
    "Tamar Homeware's revenue growth, year by year",
    concept="fin.growth_rates",
    feedback="Growth is this year's revenue over last year's, minus one: `pct_change`. FY2021 is the first "
    "year in the file, so its growth is NaN.",
)
def tmh_growth(s):
    table = run(s, pd.read_csv("income_statement.csv"))
    tmh = table[table["ticker"] == "TMH"].sort_values("fiscal_year")
    growth = [float(g) for g in tmh["revenue_growth"]]
    expect.true(math.isnan(growth[0]), f"TMH's FY2021 revenue_growth should be NaN (no FY2020 income statement); it is {growth[0]!r}.")
    revenue = [909.15, 974.08, 996.53, 1053.57, 1203.22]
    expect.seq_close(growth[1:], [b / a - 1 for a, b in zip(revenue, revenue[1:])], tol=1e-9,
                     what="TMH's revenue_growth for FY2022 to FY2025")


@check(
    "Growth never compares one company with another",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="`pct_change` on the whole column compares each row with the row above, which at every company "
    "boundary is a different company. Group by ticker first, so each company is compared only with itself.",
)
def boundaries(s):
    table = run(s, pd.read_csv("income_statement.csv"))
    first_years = table[table["fiscal_year"] == 2021]
    bad = first_years[first_years["revenue_growth"].notna()]
    if len(bad):
        row = bad.iloc[0]
        raise CheckFailed(
            f"{row['ticker']}'s revenue_growth in 2021 is {float(row['revenue_growth'])!r}. 2021 is its first year, "
            "so this number compares it with a different company."
        )


@check(
    "Rows in any order give the same answers on the same rows",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="Order each company's years before computing growth, and keep the result attached to its row: "
    "assigning a Series aligns on the index, so sort a copy, compute, and let the index put values back.",
)
def shuffled(s):
    income = pd.read_csv("income_statement.csv").sample(frac=1.0, random_state=20261201)
    table = run(s, income)
    expect.true(
        list(table.index) == list(income.index),
        "Given rows in a shuffled order, `add_margins` returned them in a different order, or renumbered them. "
        "It should return the rows in the order it received them, with their original index labels.",
    )
    compare(table, income, "add_margins(shuffled income)")


@check(
    "The table passed in is left unchanged",
    category="quality",
    concept="ds.pandas_dataframe",
    feedback="Adding a column to `income` itself changes the caller's table. Work on `income.copy()`.",
)
def no_mutation(s):
    income = pd.read_csv("income_statement.csv")
    before = income.copy(deep=True)
    run(s, income)
    expect.true(income.equals(before) and list(income.columns) == list(before.columns),
                "After `add_margins(income)` ran, `income` had changed. Return a new table instead.")


@check("cagr: four years of growth from 100.00 to 146.41 is 0.10 a year", concept="fin.growth_rates",
       feedback="CAGR = (last / first) ** (1 / years) - 1. `years` already counts the gaps between the two values.")
def cagr_values(s):
    s.expect_call("cagr", 100.0, 146.41, 4, returns=0.1, tol=1e-12, rel=1e-9)
    s.expect_call("cagr", 909.15, 1203.22, 4, returns=(1203.22 / 909.15) ** 0.25 - 1, tol=1e-12, rel=1e-9)
    s.expect_call("cagr", 200.0, 100.0, 2, returns=0.5 ** 0.5 - 1, tol=1e-12, rel=1e-9)


@check(
    "cagr: no rate from or to a loss",
    category="edge",
    concept="fin.growth_rates",
    feedback="When either value is zero or negative there is no compound rate: (-255.11 / -248.18) is "
    "positive and would report a deepening loss as growth. Test the two values first and return "
    "`float(\"nan\")`.",
)
def cagr_undefined(s):
    for args in [(-248.18, -255.11, 1), (201.16, -59.58, 4), (-145.36, 30.0, 2), (0.0, 50.0, 3)]:
        value = s.call("cagr", *args)
        try:
            missing = value is not None and np.isnan(float(value))
        except (TypeError, ValueError):
            missing = False
        expect.true(missing, f"`cagr{args}` should be NaN, but it gave {short(value)}.")
