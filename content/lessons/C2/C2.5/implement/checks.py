import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["eps_basic", "eps_year_end", "dps", "payout_ratio", "earnings_cover"]
NAN = float("nan")


def load(name, ticker):
    with open(name, encoding="utf-8", newline="") as handle:
        return {int(r["fiscal_year"]): r for r in csv.DictReader(handle) if r["ticker"] == ticker}


def reference(ticker):
    inc, bal = load("income_statement.csv", ticker), load("balance_sheet.csv", ticker)
    out = {}
    for year in sorted(inc):
        i = inc[year]
        ni, dps = float(i["net_income_m"]), float(i["dividend_per_share"])
        basic = ni / float(i["shares_weighted_m"])
        out[year] = {"eps_basic": basic, "eps_year_end": ni / float(bal[year]["shares_year_end_m"]), "dps": dps,
                     "payout_ratio": dps / basic if basic > 0 else NAN, "earnings_cover": basic / dps if dps > 0 else NAN}
    return out


def tables():
    return pd.read_csv("income_statement.csv"), pd.read_csv("balance_sheet.csv")


def run(s, ticker, frames=None, what=None):
    frames = frames or tables()
    what = what or f'per_share_table(income, balance, "{ticker}")'
    try:
        table = s.fn("per_share_table")(*frames, ticker)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(table)}.")
    if list(table.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(table.columns)}.")
    return table, what


def same(table, what, ticker, columns=COLUMNS):
    want = reference(ticker)
    expect.equal([int(y) for y in table.index], list(want), what=f"list({what}.index)")
    for year in want:
        for column in columns:
            got, expected = float(table.loc[year, column]), want[year][column]
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be {expected!r}.")


@check("Cinder Gas: basic EPS from weighted shares, as reported", concept="fin.eps",
       feedback="Basic EPS divides net income by `shares_weighted_m`, the weighted average for the year. Leave it "
       "unrounded; the file's `eps_basic` is the same figure rounded to the cent.")
def basic(s):
    table, what = run(s, "CDG")
    same(table, what, "CDG", columns=["eps_basic", "dps"])
    reported = load("income_statement.csv", "CDG")
    for year, row in reported.items():
        expect.close(float(table.loc[year, "eps_basic"]), float(row["eps_basic"]), tol=0.005,
                     what=f"{what}.loc[{year}, \"eps_basic\"] against the reported {row['eps_basic']}")


@check("Year-end EPS uses the same year's balance sheet", concept="ds.pandas_index",
       feedback="Line the balance sheet up with the income statement by fiscal year, not by position: the "
       "balance sheet has an FY2020 row that the income statement lacks, so matching by position divides each "
       "year's profit by the previous year's shares.")
def year_end(s):
    table, what = run(s, "CDG")
    expect.close(float(table.loc[2025, "eps_year_end"]), 113.21 / 10.1168, kind="closed_form", what=f"{what}.loc[2025, \"eps_year_end\"]")
    same(table, what, "CDG", columns=["eps_year_end"])


@check("Payout ratio and earnings cover", concept="fin.dividends",
       feedback="The payout ratio is DPS over basic EPS; earnings cover is its reciprocal, basic EPS over DPS.")
def cover(s):
    table, what = run(s, "CDG")
    same(table, what, "CDG", columns=["payout_ratio", "earnings_cover"])


@check("No dividend: no cover. A loss: no payout ratio", category="edge", concept="fin.dividends",
       feedback="Earnings cover divides by DPS, and a company that declared no dividend has nothing to cover: "
       "NaN, not infinity. A payout ratio on a loss is a negative number with no meaning: NaN.")
def edges(s):
    for ticker in ["ALD", "HLD", "LDR"]:
        table, what = run(s, ticker)
        same(table, what, ticker, columns=["payout_ratio", "earnings_cover"])


@check("Rows in any order; inputs unchanged; unknown tickers refused", category="edge", concept="ds.pandas_index",
       feedback="Index by fiscal year and sort, work on filtered copies, and raise ValueError when the ticker has "
       "no statements.")
def shuffled(s):
    income, balance = tables()
    income, balance = income.sample(frac=1.0, random_state=41), balance.sample(frac=1.0, random_state=42)
    before = income.copy(deep=True), balance.copy(deep=True)
    table, what = run(s, "FEL", (income, balance), 'per_share_table(shuffled income, shuffled balance, "FEL")')
    same(table, what, "FEL")
    expect.true(income.equals(before[0]) and balance.equals(before[1]), "`per_share_table` changed a table it was given.")
    try:
        got = s.fn("per_share_table")(income, balance, "ZZZ")
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f'`per_share_table(income, balance, "ZZZ")` should raise ValueError, but it raised '
                          f"{type(exc).__name__}: {exc}") from None
    raise CheckFailed(f'`per_share_table(income, balance, "ZZZ")` should raise ValueError, but it returned {short(got)}.')


@check("Diluted EPS with options in the money", concept="fin.eps",
       feedback="Under the treasury stock method only the net new shares count: options x (1 - strike / average "
       "price), because the exercise money buys shares back at the average price.")
def diluted(s):
    s.expect_call("diluted_eps", 90.0, 30.0, 3.0, 40.0, 60.0, returns=90.0 / 31.0, tol=1e-12, rel=1e-9)
    s.expect_call("diluted_eps", 113.21, 10.4397, 0.5, 70.0, 80.0, returns=113.21 / (10.4397 + 0.5 * (1 - 70.0 / 80.0)),
                  tol=1e-12, rel=1e-9)


@check("Options under water, and a loss, add no shares", category="edge", concept="fin.eps",
       feedback="Options whose strike is at or above the average price would not be exercised, so they add nothing. "
       "For a loss, adding shares would make the loss per share look smaller, so diluted EPS stays at basic.")
def no_dilution(s):
    s.expect_call("diluted_eps", 90.0, 30.0, 3.0, 60.0, 60.0, returns=3.0, tol=1e-12, rel=1e-9)
    s.expect_call("diluted_eps", 90.0, 30.0, 3.0, 75.0, 60.0, returns=3.0, tol=1e-12, rel=1e-9)
    s.expect_call("diluted_eps", -45.0, 30.0, 3.0, 40.0, 60.0, returns=-1.5, tol=1e-12, rel=1e-9)
