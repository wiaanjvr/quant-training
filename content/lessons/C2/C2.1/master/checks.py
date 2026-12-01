import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["revenue_cagr", "ebitda_cagr", "operating_profit_cagr", "net_income_cagr",
           "ebitda_margin_change", "operating_margin_change"]
CAGR_LINES = {"revenue_cagr": "revenue_m", "ebitda_cagr": "ebitda_m",
              "operating_profit_cagr": "operating_profit_m", "net_income_cagr": "net_income_m"}
MARGIN_LINES = {"ebitda_margin_change": "ebitda_m", "operating_margin_change": "operating_profit_m"}


def statements():
    with open("income_statement.csv", encoding="utf-8", newline="") as handle:
        return {(r["ticker"], int(r["fiscal_year"])): {k: v for k, v in r.items()} for r in csv.DictReader(handle)}


def reference(tickers, first_year, last_year):
    """{ticker: {column: value}} computed with plain Python."""
    rows = statements()
    out = {}
    for ticker in tickers:
        a, b = rows[(ticker, first_year)], rows[(ticker, last_year)]
        values = {}
        for column, line in CAGR_LINES.items():
            x, y = float(a[line]), float(b[line])
            values[column] = math.exp(math.log(y / x) / (last_year - first_year)) - 1 if x > 0 and y > 0 else float("nan")
        for column, line in MARGIN_LINES.items():
            values[column] = float(b[line]) / float(b["revenue_m"]) - float(a[line]) / float(a["revenue_m"])
        out[ticker] = values
    return out


def ladder(s, table, tickers, first_year, last_year):
    what = f"growth_ladder(income, {tickers}, {first_year}, {last_year})"
    try:
        result = s.fn("growth_ladder")(table, list(tickers), first_year, last_year)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}, in that order; they are {list(result.columns)}.")
    if [str(t) for t in result.index] != list(tickers):
        raise CheckFailed(f"`{what}` should have one row per ticker, indexed by ticker in the order given ({tickers}); "
                          f"its index is {list(result.index)}.")
    return result, what


def same(result, what, tickers, first_year, last_year, columns=COLUMNS):
    want = reference(tickers, first_year, last_year)
    for ticker in tickers:
        for column in columns:
            got, expected = float(result.loc[ticker, column]), want[ticker][column]
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} for {ticker}; there is no such growth rate, so it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {column} = {got!r} for {ticker}; it should be {expected!r}.")


def income():
    return pd.read_csv("income_statement.csv")


@check("Four profitable companies, FY2021 to FY2025: every CAGR", concept="fin.growth_rates",
       feedback="FY2021 to FY2025 is four years of growth. A CAGR is (last / first) ** (1 / years) - 1, for "
       "each of the four lines.")
def profitable_cagrs(s):
    tickers = ["TMH", "MSG", "CDG", "NGB"]
    result, what = ladder(s, income(), tickers, 2021, 2025)
    expect.close(float(result.loc["TMH", "revenue_cagr"]), (1203.22 / 909.15) ** 0.25 - 1, kind="closed_form",
                 what=f'{what}.loc["TMH", "revenue_cagr"]')
    same(result, what, tickers, 2021, 2025, columns=COLUMNS[:4])


@check("Margin changes are last year's margin minus first year's", concept="fin.margins",
       feedback="A margin is the line over the same year's revenue. Compute it in each of the two years and "
       "subtract; the change in the line itself is not the change in its margin.")
def margin_changes(s):
    tickers = ["TMH", "MSG", "CDG", "NGB"]
    result, what = ladder(s, income(), tickers, 2021, 2025)
    expect.close(float(result.loc["TMH", "operating_margin_change"]), 96.91 / 1203.22 - 73.38 / 909.15,
                 kind="closed_form", what=f'{what}.loc["TMH", "operating_margin_change"]')
    same(result, what, tickers, 2021, 2025, columns=COLUMNS[4:])


@check("A profit that turned into a loss has no growth rate", category="edge", concept="fin.growth_rates",
       feedback="Lindisfarne Retail's net income went from 201.16m to a loss. There is no compound rate between "
       "a profit and a loss, so the cell should be NaN, not a number.")
def turned_to_loss(s):
    result, what = ladder(s, income(), ["LDR", "TMH"], 2021, 2025)
    same(result, what, ["LDR", "TMH"], 2021, 2025, columns=COLUMNS[:4])


@check("A one-year window is the ordinary growth rate", category="edge", concept="fin.compounding",
       feedback="The exponent is one over the number of years between first_year and last_year; for "
       "consecutive years that is one, and the CAGR is simply last / first - 1.")
def one_year(s):
    result, what = ladder(s, income(), ["TMH"], 2024, 2025)
    expect.close(float(result.loc["TMH", "revenue_cagr"]), 1203.22 / 1053.57 - 1, kind="closed_form",
                 what=f'{what}.loc["TMH", "revenue_cagr"]')
    same(result, what, ["TMH"], 2024, 2025, columns=COLUMNS[:4])


@check("The table passed in is unchanged", category="quality", concept="ds.pandas_dataframe",
       feedback="Index or filter a copy, or build new tables; do not add columns to `income` or sort it in place.")
def no_mutation(s):
    table = income()
    before = table.copy(deep=True)
    ladder(s, table, ["TMH", "MSG"], 2021, 2025)
    expect.true(table.equals(before) and list(table.columns) == list(before.columns),
                "`growth_ladder` changed the `income` table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.ebitda",
    feedback="A hidden case is a company whose EBITDA rose in a year when an impairment turned its operating "
    "profit and net income into losses. EBITDA's growth is a number; the two rates below it do not exist. "
    "Each line needs its own test of both values.",
)
def impairment_year(s):
    tickers = ["SBT", "HXR", "TMH"]
    result, what = ladder(s, income(), tickers, 2024, 2025)
    same(result, what, tickers, 2024, 2025)


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="fin.growth_rates",
    feedback="A hidden case is a company with negative EBITDA in both years. The ratio of two negative numbers "
    "is positive, so the arithmetic produces a rate, and it can say the loss grew when it shrank or shrank "
    "when it grew. A compound rate needs both values above zero.",
)
def negative_both_ends(s):
    tickers = ["HLD", "ELB", "ALD"]
    result, what = ladder(s, income(), tickers, 2021, 2025)
    same(result, what, tickers, 2021, 2025)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.growth_rates",
    feedback="A hidden case passes the rows shuffled, the tickers in an unusual order and a window that starts "
    "and ends in the middle of the data. Look rows up by ticker and year rather than by position, and count "
    "the years between first_year and last_year rather than assuming four.",
)
def shuffled_window(s):
    table = income().sample(frac=1.0, random_state=20261203).reset_index(drop=True)
    tickers = ["WRW", "ABE", "KMP", "TRS"]
    result, what = ladder(s, table, tickers, 2022, 2024)
    same(result, what, tickers, 2022, 2024)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.income_statement",
    feedback="A hidden case asks for a company that is not in the table, and another for a year with no "
    "statements. Both must raise ValueError rather than return a row of NaN that looks like a real result.",
)
def missing(s):
    for tickers, first_year, last_year in [(["TMH", "ZZZ"], 2021, 2025), (["TMH"], 2020, 2025)]:
        try:
            result = s.fn("growth_ladder")(income(), tickers, first_year, last_year)
        except ValueError:
            continue
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
        raise CheckFailed(f"returned {short(result)}")
