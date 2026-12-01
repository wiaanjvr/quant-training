import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["currency", "sector", "amount"]


def reference(year):
    with open("securities.csv", encoding="utf-8", newline="") as handle:
        sector = {row["ticker"]: row["sector"] for row in csv.DictReader(handle)}
    totals = {}
    with open("transactions.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["type"] == "DIVIDEND" and row["date"].startswith(f"{year}-"):
                key = (row["currency"], sector[row["ticker"]])
                totals[key] = totals.get(key, 0.0) + float(row["amount"])
    return sorted(totals.items(), key=lambda item: (item[0][0], -item[1]))


def run(s, year, transactions=None, securities=None):
    transactions = pd.read_csv("transactions.csv") if transactions is None else transactions
    securities = pd.read_csv("securities.csv") if securities is None else securities
    what = f"dividends_by_sector(transactions, securities, {year})"
    try:
        result = s.fn("dividends_by_sector")(transactions, securities, year)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}; they are {list(result.columns)}.")
    return result, what


@check(
    "One row per currency and sector, with the year's dividends added up",
    concept="ds.pandas_groupby",
    feedback="Keep the DIVIDEND rows of the year (two conditions joined with `&`), attach each ticker's "
    "sector, then group by both `currency` and `sector`. Grouping by sector alone adds rand to dollars.",
)
def totals(s):
    result, what = run(s, 2026)
    expected = dict(reference(2026))
    got = list(zip(result["currency"], result["sector"]))
    expect.equal(len(got), len(expected), what=f"len({what})")
    expect.equal(sorted(got), sorted(expected), what=f"the (currency, sector) pairs of {what}")
    for key, amount in zip(got, result["amount"]):
        expect.close(float(amount), expected[key], tol=0.005, what=f"the amount for {key}")


@check(
    "Sorted by currency, then by amount, largest first",
    concept="ds.pandas_sorting",
    feedback="`sort_values([\"currency\", \"amount\"], ascending=[True, False], ignore_index=True)`.",
)
def order(s):
    result, what = run(s, 2026)
    expect.equal(list(zip(result["currency"], result["sector"])), [key for key, _ in reference(2026)], what=f"the rows of {what}, in order")
    expect.equal(list(result.index), list(range(len(result))), what=f"list({what}.index)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden run asks for another year, and another uses a security master that lists one ticker "
    "twice. Only that year's dividend rows count, and a master with a repeated ticker must make the join "
    "raise (`validate=\"many_to_one\"`) rather than count those dividends twice.",
)
def other_year_and_master(s):
    result, _ = run(s, 2025)
    expected = dict(reference(2025))
    expect.equal(len(result), len(expected), what="rows")
    for key, amount in zip(zip(result["currency"], result["sector"]), result["amount"]):
        expect.close(float(amount), expected[key], tol=0.005, what="amount")
    securities = pd.read_csv("securities.csv")
    doubled = pd.concat([securities, securities.loc[securities["ticker"] == "HVU"]], ignore_index=True)
    try:
        s.fn("dividends_by_sector")(pd.read_csv("transactions.csv"), doubled, 2026)
    except ValueError:
        return
    raise CheckFailed("no error with a repeated ticker")
