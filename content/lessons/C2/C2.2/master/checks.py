import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["net_debt_to_ebitda", "interest_cover", "ebitda_headroom", "ebit_headroom", "breach"]
UTILITIES = ["MSG", "EMW", "FEL", "HVU", "KGN", "WRW"]
NAN = float("nan")


def load(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return {(r["ticker"], int(r["fiscal_year"])): r for r in csv.DictReader(handle)}


def reference(tickers, year, max_leverage, min_cover):
    """{ticker: {column: value}} by plain Python, one rule at a time."""
    b, i = load("balance_sheet.csv"), load("income_statement.csv")
    out = {}
    for t in tickers:
        x, y = b[(t, year)], i[(t, year)]
        net_debt = float(x["short_term_debt_m"]) + float(x["long_term_debt_m"]) - float(x["cash_m"])
        ebitda, ebit, interest = float(y["ebitda_m"]), float(y["operating_profit_m"]), float(y["interest_expense_m"])
        leverage = net_debt / ebitda if ebitda > 0 else NAN
        cover = ebit / interest
        if ebitda <= 0:
            room = NAN
        elif net_debt <= 0:
            room = 1.0
        else:
            # EBITDA after a fall h meets the ceiling: solve net_debt / (ebitda * (1 - h)) = max_leverage
            room = 1 - (net_debt / max_leverage) / ebitda
        ebit_room = 1 - (min_cover * interest) / ebit if ebit > 0 else NAN
        breach = ebitda <= 0 or leverage > max_leverage or cover < min_cover
        out[t] = {"net_debt_to_ebitda": leverage, "interest_cover": cover, "ebitda_headroom": room,
                  "ebit_headroom": ebit_room, "breach": breach}
    return out


def tables():
    return pd.read_csv("balance_sheet.csv"), pd.read_csv("income_statement.csv")


def run(s, tickers, year, max_leverage, min_cover, balance=None, income=None):
    if balance is None:
        balance, income = tables()
    what = f"covenant_test(balance, income, {tickers}, {year}, {max_leverage}, {min_cover})"
    try:
        result = s.fn("covenant_test")(balance, income, list(tickers), year, max_leverage, min_cover)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    if [str(t) for t in result.index] != list(tickers):
        raise CheckFailed(f"`{what}` should be indexed by ticker in the order given; its index is {list(result.index)}.")
    return result, what


def same(result, what, tickers, year, max_leverage, min_cover, columns=COLUMNS):
    want = reference(tickers, year, max_leverage, min_cover)
    for t in tickers:
        for column in columns:
            got, expected = result.loc[t, column], want[t][column]
            if column == "breach":
                if type(got).__name__ not in ("bool", "bool_"):
                    raise CheckFailed(f"`{what}` gives breach = {got!r} for {t}; it should be True or False.")
                if bool(got) != expected:
                    raise CheckFailed(f"`{what}` gives breach = {bool(got)} for {t}; it should be {expected}.")
                continue
            got = float(got)
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} for {t}; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {t}; it should be {expected!r}.")


@check("The six utilities in FY2025: both ratios", concept="fin.leverage_ratios",
       feedback="Net debt to EBITDA divides short-term plus long-term debt, less cash, by EBITDA; interest cover "
       "divides operating profit by interest expense, both for the year asked for.")
def ratios(s):
    result, what = run(s, UTILITIES, 2025, 6.0, 2.0)
    same(result, what, UTILITIES, 2025, 6.0, 2.0, columns=COLUMNS[:2])


@check("The six utilities in FY2025: headroom to each limit", concept="fin.leverage_ratios",
       feedback="Headroom is the fall h that brings a ratio exactly to its limit. If EBITDA falls by h, the ratio "
       "becomes net debt / (EBITDA x (1 - h)); set that equal to the ceiling and solve for h. Mersey Grid's is "
       "negative, because it is already over the ceiling.")
def headroom(s):
    result, what = run(s, UTILITIES, 2025, 6.0, 2.0)
    expect.close(float(result.loc["FEL", "ebit_headroom"]), 1 - 2.0 * 548.39 / 1155.89, kind="closed_form",
                 what=f'{what}.loc["FEL", "ebit_headroom"]')
    same(result, what, UTILITIES, 2025, 6.0, 2.0, columns=COLUMNS[2:4])


@check("Breaches: Mersey Grid and Highveld fail, the other four pass", concept="fin.leverage_ratios",
       feedback="A company breaches if its net debt to EBITDA is above the ceiling or its cover below the floor, "
       "in the year asked for. `breach` is a bool column.")
def breaches(s):
    result, what = run(s, UTILITIES, 2025, 6.0, 2.0)
    same(result, what, UTILITIES, 2025, 6.0, 2.0, columns=["breach"])


@check("Other limits and another year", category="edge", concept="fin.leverage_ratios",
       feedback="Use the limits and the year you are given. If this fails while the FY2025 checks pass, look for "
       "a number fixed in your code; if those fail too, fix them first.")
def other_limits(s):
    result, what = run(s, ["FEL", "EMW", "KGN"], 2023, 4.0, 3.0)
    same(result, what, ["FEL", "EMW", "KGN"], 2023, 4.0, 3.0)


@check("Neither table passed in is changed", category="quality", concept="ds.pandas_merge",
       feedback="Filter, merge and compute on new tables; do not add columns to `balance` or `income`.")
def no_mutation(s):
    balance, income = tables()
    before = balance.copy(deep=True), income.copy(deep=True)
    run(s, UTILITIES, 2025, 6.0, 2.0, balance, income)
    for name, frame, copy in zip(["balance", "income"], (balance, income), before):
        expect.true(frame.equals(copy) and list(frame.columns) == list(copy.columns),
                    f"`covenant_test` changed the `{name}` table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.net_debt",
    feedback="A hidden case includes companies with more cash than debt. Their net debt to EBITDA is negative, "
    "which no fall in EBITDA can push above a positive ceiling: the brief fixes their EBITDA headroom at 1.0. "
    "The formula alone would give a number above 1.",
)
def net_cash(s):
    tickers = ["QLN", "VRC", "KGN"]
    result, what = run(s, tickers, 2025, 6.0, 2.0)
    same(result, what, tickers, 2025, 6.0, 2.0)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.leverage_ratios",
    feedback="A hidden case includes loss-makers: one with negative EBITDA, one with positive EBITDA but an "
    "operating loss, one whose operating profit barely exceeds zero. Dividing by a negative EBITDA gives a "
    "negative ratio that looks like net cash; the brief asks for NaN and a breach. With an operating loss the "
    "cover is still reported, and only its headroom is NaN.",
)
def loss_makers(s):
    tickers = ["HLD", "HXR", "LDR", "SBT", "ELB"]
    result, what = run(s, tickers, 2025, 6.0, 2.0)
    same(result, what, tickers, 2025, 6.0, 2.0)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden case passes the tables with their rows shuffled, and asks for a year in which a company "
    "has a balance sheet but no income statement, and for a ticker that does not exist. Match rows by ticker "
    "and year, and raise ValueError when either statement is missing.",
)
def shuffled_and_missing(s):
    balance, income = tables()
    result, what = run(s, ["WRW", "MSG"], 2022, 6.0, 2.0, balance.sample(frac=1.0, random_state=5),
                       income.sample(frac=1.0, random_state=6))
    same(result, what, ["WRW", "MSG"], 2022, 6.0, 2.0)
    for tickers, year in [(["MSG"], 2020), (["MSG", "ZZZ"], 2025)]:
        try:
            got = s.fn("covenant_test")(*tables(), tickers, year, 6.0, 2.0)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
        raise CheckFailed(f"returned {short(got)}")
