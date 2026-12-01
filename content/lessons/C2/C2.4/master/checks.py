import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["roic_first", "roic_last", "reinvestment_rate", "incremental_roic", "value_creating"]
UTILITIES = ["MSG", "EMW", "FEL", "HVU", "KGN", "WRW"]
NAN = float("nan")


def load(name):
    with open(name, encoding="utf-8", newline="") as handle:
        return {(r["ticker"], int(r["fiscal_year"])): r for r in csv.DictReader(handle)}


def per_year():
    """{(ticker, year): (nopat, invested capital)} by plain Python."""
    i_rows, b_rows = load("income_statement.csv"), load("balance_sheet.csv")
    out = {}
    for key in set(i_rows) & set(b_rows):
        i, b = i_rows[key], b_rows[key]
        pti, tax = float(i["pre_tax_income_m"]), float(i["tax_expense_m"])
        t = tax / pti if pti > 0 else 0.0
        nopat = float(i["operating_profit_m"]) * (1 - t)
        capital = (float(b["total_equity_m"]) + float(b["short_term_debt_m"]) + float(b["long_term_debt_m"])
                   - float(b["cash_m"]))
        out[key] = (nopat, capital)
    return out


def reference(tickers, first, last, hurdle):
    data = per_year()
    out = {}
    for t in tickers:
        n0, c0 = data[(t, first)]
        n1, c1 = data[(t, last)]
        later = sum(data[(t, y)][0] for y in range(first + 1, last + 1))
        added = c1 - c0
        incremental = (n1 - n0) / added if added > 0 else NAN
        out[t] = {"roic_first": n0 / c0, "roic_last": n1 / c1,
                  "reinvestment_rate": added / later if later > 0 else NAN,
                  "incremental_roic": incremental,
                  "value_creating": (not math.isnan(incremental)) and incremental > hurdle}
    return out


def tables(shuffle=False):
    frames = [pd.read_csv(n) for n in ("income_statement.csv", "balance_sheet.csv", "securities.csv")]
    if shuffle:
        frames = [f.sample(frac=1.0, random_state=30 + i) for i, f in enumerate(frames)]
    return frames


def run(s, tickers, first, last, hurdle, frames=None):
    frames = frames or tables()
    what = f"capital_allocation(income, balance, securities, {tickers}, {first}, {last}, {hurdle})"
    try:
        result = s.fn("capital_allocation")(*frames, list(tickers), first, last, hurdle)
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


def same(result, what, tickers, first, last, hurdle, columns=COLUMNS):
    want = reference(tickers, first, last, hurdle)
    for t in tickers:
        for column in columns:
            got, expected = result.loc[t, column], want[t][column]
            if column == "value_creating":
                if type(got).__name__ not in ("bool", "bool_"):
                    raise CheckFailed(f"`{what}` gives value_creating = {got!r} for {t}; it should be True or False.")
                if bool(got) != expected:
                    raise CheckFailed(f"`{what}` gives value_creating = {bool(got)} for {t}; it should be {expected}.")
                continue
            got = float(got)
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} for {t}; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {t}; it should be {expected!r}.")


@check("The utilities, FY2021 to FY2025: ROIC at both ends", concept="fin.roic",
       feedback="ROIC is NOPAT (operating profit after tax at the company's rate, 0 in a loss year) over invested "
       "capital (equity plus net debt), both for the same year end.")
def roics(s):
    result, what = run(s, UTILITIES, 2021, 2025, 0.08)
    same(result, what, UTILITIES, 2021, 2025, 0.08, columns=COLUMNS[:2])


@check("Reinvestment rate and incremental ROIC", concept="fin.capital_allocation",
       feedback="The reinvestment rate divides the increase in invested capital by the NOPAT of the years after the "
       "first (FY2022 to FY2025 here, not FY2021). The incremental ROIC divides the increase in NOPAT by the "
       "increase in invested capital.")
def reinvestment(s):
    result, what = run(s, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.08)
    same(result, what, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.08, columns=COLUMNS[2:4])


@check("Who cleared the hurdle", concept="fin.capital_allocation",
       feedback="`value_creating` compares the incremental ROIC with the hurdle you are given, and is a bool column.")
def hurdle(s):
    result, what = run(s, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.08)
    same(result, what, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.08, columns=["value_creating"])
    result, what = run(s, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.12)
    same(result, what, ["MSG", "EMW", "HVU", "WRW"], 2021, 2025, 0.12, columns=["value_creating"])


@check("Invested capital that shrank: no new capital to judge", category="edge", concept="fin.capital_allocation",
       feedback="When invested capital fell over the period, the change in NOPAT divided by a negative number is "
       "meaningless. The brief asks for NaN, and a NaN is not value-creating.")
def shrank(s):
    result, what = run(s, ["FEL", "KGN", "TMH"], 2021, 2025, 0.08)
    same(result, what, ["FEL", "KGN", "TMH"], 2021, 2025, 0.08, columns=["incremental_roic", "value_creating"])


@check("No table passed in is changed", category="quality", concept="fin.roic",
       feedback="Merge, pivot and compute on new tables; leave the three inputs as they were.")
def unchanged(s):
    frames = tables()
    before = [f.copy(deep=True) for f in frames]
    run(s, UTILITIES, 2021, 2025, 0.08, frames)
    for name, frame, copy in zip(["income", "balance", "securities"], frames, before):
        expect.true(frame.equals(copy), f"`capital_allocation` changed the `{name}` table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.roic",
    feedback="A hidden case asks for a bank, and another for a company missing a year of statements. ROIC is not "
    "a measure for Financials, and a gap in the period cannot be filled with a guess: both raise ValueError.",
)
def refused(s):
    for tickers, first, last in [(["TMH", "GRB"], 2021, 2025), (["TMH"], 2020, 2025), (["TMH", "ZZZ"], 2021, 2025)]:
        try:
            got = s.fn("capital_allocation")(*tables(), tickers, first, last, 0.08)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
        raise CheckFailed(f"returned {short(got)}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.capital_allocation",
    feedback="A hidden case is a set of loss-makers: their NOPAT over the period sums to a loss, so the brief asks "
    "for a NaN reinvestment rate, and an incremental ROIC that is negative is never value-creating. Remember the "
    "tax rule for loss years when you compute NOPAT.",
)
def loss_makers(s):
    tickers = ["HLD", "ELB", "HXR", "SBT", "LDR"]
    result, what = run(s, tickers, 2021, 2025, 0.08)
    same(result, what, tickers, 2021, 2025, 0.08)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.capital_allocation",
    feedback="A hidden case uses a shorter window in the middle of the data, a different hurdle, tickers from "
    "several sectors and rows shuffled. Sum NOPAT over exactly the years after first_year up to last_year, and "
    "look rows up by ticker and year.",
)
def window(s):
    tickers = ["RVD", "CSM", "BRE", "TMH", "ABE"]
    result, what = run(s, tickers, 2022, 2024, 0.10, tables(shuffle=True))
    same(result, what, tickers, 2022, 2024, 0.10)
