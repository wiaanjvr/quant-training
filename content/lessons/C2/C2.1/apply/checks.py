import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

ROWS = ["revenue_m", "revenue_growth", "gross_margin", "ebitda_margin", "operating_margin", "net_margin"]
LINES = {"gross_margin": "gross_profit_m", "ebitda_margin": "ebitda_m", "operating_margin": "operating_profit_m",
         "net_margin": "net_income_m"}


def reference(ticker):
    """{year: {row: value}} for one company, from the CSV without pandas."""
    with open("income_statement.csv", encoding="utf-8", newline="") as handle:
        found = {int(r["fiscal_year"]): r for r in csv.DictReader(handle) if r["ticker"] == ticker}
    out = {}
    for year in sorted(found):
        r = found[year]
        revenue = float(r["revenue_m"])
        values = {"revenue_m": revenue}
        values["revenue_growth"] = revenue / float(found[year - 1]["revenue_m"]) - 1 if year - 1 in found else float("nan")
        for row, line in LINES.items():
            values[row] = float(r[line]) / revenue
        out[year] = values
    return out


def income():
    return pd.read_csv("income_statement.csv")


def view_of(s, table, ticker, what=None):
    what = what or f'statement_view(income, "{ticker}")'
    try:
        view = s.fn("statement_view")(table, ticker)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(view, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(view)}.")
    return view


def same_view(view, ticker, what):
    want = reference(ticker)
    years = list(want)
    if set(map(str, view.index)) & {str(y) for y in years}:
        raise CheckFailed(f"`{what}` has the years down the side. Turn the table so that the years are the columns.")
    try:
        columns = [int(c) for c in view.columns]
    except (TypeError, ValueError):
        raise CheckFailed(f"The columns of `{what}` should be fiscal years as integers; they are {list(view.columns)}.") from None
    if columns != years:
        raise CheckFailed(f"The columns of `{what}` should be {years}, oldest first; they are {list(view.columns)}.")
    if [str(i) for i in view.index] != ROWS:
        raise CheckFailed(f"The rows of `{what}` should be {ROWS}, in that order; they are {list(view.index)}.")
    for i, row in enumerate(ROWS):
        for j, year in enumerate(years):
            got, expected = float(view.iloc[i, j]), want[year][row]
            if math.isnan(expected):
                expect.true(math.isnan(got), f"`{what}` gives {row} = {got!r} in {year}, the first year; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-9 * max(1.0, abs(expected)):
                raise CheckFailed(f"`{what}` gives {row} = {got!r} in {year}; it should be {expected!r}.")


def raises_naming(s, table, ticker, column, year, what):
    try:
        result = s.fn("statement_view")(table, ticker)
    except ValueError as exc:
        message = str(exc)
        expect.true(column in message and str(year) in message,
                    f"`{what}` raised ValueError, but its message ({message!r}) should name the column {column} and the year {year}.")
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    raise CheckFailed(f"`{what}` should raise ValueError, because a subtotal does not add up, but it returned {short(result)}.")


def with_typo(ticker, year, column, amount):
    table = income()
    table.loc[(table["ticker"] == ticker) & (table["fiscal_year"] == year), column] += amount
    return table


@check("Tamar Homeware's page: six rows in order, years 2021 to 2025 across", concept="fin.income_statement",
       feedback="Index the measures by fiscal year, one column per measure, then transpose with `.T` so that "
       "years run across and measures down the side.")
def tmh_layout(s):
    view = view_of(s, income(), "TMH")
    same_view(view, "TMH", 'statement_view(income, "TMH")')


@check("The same page for Mersey Grid", concept="fin.margins",
       feedback="Nothing in the function should be specific to Tamar Homeware: filter on the ticker you were given.")
def msg_page(s):
    same_view(view_of(s, income(), "MSG"), "MSG", 'statement_view(income, "MSG")')


@check(
    "A subtotal that does not add up raises ValueError naming the column and the year",
    concept="fin.income_statement",
    feedback="Compute each subtotal from its lines and compare with the reported figure for every year. "
    "Raise ValueError, and put the column name and the year in the message so that someone can find the error.",
)
def broken_ebitda(s):
    table = with_typo("TMH", 2023, "ebitda_m", 10.0)
    raises_naming(s, table, "TMH", "ebitda_m", 2023, 'statement_view(income, "TMH") with EBITDA mistyped in 2023')


@check("An unknown ticker raises ValueError", category="edge", concept="fin.income_statement",
       feedback="An empty filter result is not a company with no profits. Check for it and raise ValueError.")
def unknown(s):
    try:
        result = s.fn("statement_view")(income(), "ZZZ")
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f'`statement_view(income, "ZZZ")` should raise ValueError, but it raised {type(exc).__name__}: {exc}') from None
    raise CheckFailed(f'`statement_view(income, "ZZZ")` should raise ValueError, but it returned {short(result)}.')


@check("Verdicts: Tamar Homeware about the same, Lindisfarne Retail less profitable", concept="fin.margins",
       feedback="Subtract the first year's operating margin from the last year's and compare the change with "
       "0.005 in each direction.")
def verdicts(s):
    for ticker, want in [("TMH", "about the same"), ("LDR", "less profitable")]:
        view = view_of(s, income(), ticker)
        expect.equal(s.call("profitability_verdict", view), want, what=f'profitability_verdict(statement_view(income, "{ticker}"))')


@check(
    "Rows in any order, and the table passed in is unchanged",
    category="quality",
    concept="ds.pandas_reshape",
    feedback="Sort the company's rows by fiscal year before computing growth, and work on a filtered copy "
    "rather than adding columns to `income`.",
)
def shuffled_unchanged(s):
    table = income().sample(frac=1.0, random_state=20261202)
    before = table.copy(deep=True)
    same_view(view_of(s, table, "CDG", 'statement_view(shuffled income, "CDG")'), "CDG", 'statement_view(shuffled income, "CDG")')
    expect.true(table.equals(before) and list(table.columns) == list(before.columns),
                "`statement_view` changed the table it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.income_statement",
    feedback="A hidden case mistypes a subtotal further down the statement, by a small amount, in a company's "
    "last year; another mistypes a different company's row. Check all five subtotals for every year of the "
    "requested company, with the tolerance the brief gives, and only that company.",
)
def other_breaks(s):
    raises_naming(s, with_typo("TMH", 2025, "net_income_m", 0.10), "TMH", "net_income_m", 2025, "statement_view(...)")
    raises_naming(s, with_typo("TMH", 2021, "pre_tax_income_m", -1.0), "TMH", "pre_tax_income_m", 2021, "statement_view(...)")
    same_view(view_of(s, with_typo("ALD", 2024, "gross_profit_m", 25.0), "TMH", "statement_view(...)"), "TMH", "statement_view(...)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.income_statement",
    feedback="A hidden case is a company that sold a business at a gain, so `other_operating_income_m` is not "
    "zero. The gain is part of EBITDA by the file's definition; an identity that leaves the line out reports "
    "an error in a statement that is correct.",
)
def disposal_gain(s):
    table = income()
    rows = (table["ticker"] == "TMH") & (table["fiscal_year"] == 2024)
    for column in ["other_operating_income_m", "ebitda_m", "operating_profit_m", "pre_tax_income_m"]:
        table.loc[rows, column] += 12.5
    table.loc[rows, "tax_expense_m"] += 2.5
    table.loc[rows, "net_income_m"] += 10.0
    view = view_of(s, table, "TMH", "statement_view(...)")
    got = float(view.loc["ebitda_margin", 2024]) if 2024 in view.columns else float("nan")
    expect.close(got, (136.48 + 12.5) / 1053.57, kind="closed_form", what="the EBITDA margin in the year of the gain")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.margins",
    feedback="A hidden case gives the verdict a view covering other years, and margins that changed by a "
    "little less and a little more than half a point. Use the first and last columns of the view you are "
    "given, not particular years, and compare the change with 0.005 in each direction.",
)
def verdict_edges(s):
    years = [2023, 2024, 2025]
    for change, want in [(0.004, "about the same"), (0.0062, "more profitable"), (-0.0051, "less profitable"),
                         (-0.0049, "about the same")]:
        margins = [0.10, 0.12, 0.10 + change]
        view = pd.DataFrame([[100.0] * 3, [math.nan, 0.0, 0.0], [0.4] * 3, [0.2] * 3, margins, [0.05] * 3],
                            index=ROWS, columns=years)
        expect.equal(s.call("profitability_verdict", view), want, what="profitability_verdict(view)")
