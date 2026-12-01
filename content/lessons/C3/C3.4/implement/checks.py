import pandas as pd

from qcheck import CheckFailed, check, expect

_T = {}


def tables():
    if not _T:
        _T["inc"] = pd.read_csv("income_statement.csv")
        _T["cf"] = pd.read_csv("cash_flow.csv")
    return _T["inc"].copy(), _T["cf"].copy()


def reference(ticker):
    """Independent route: operating cash flow plus after-tax interest plus investment in fixed assets."""
    inc, cf = tables()
    out = {}
    for year in sorted(inc.loc[inc.ticker == ticker, "fiscal_year"]):
        i = inc[(inc.ticker == ticker) & (inc.fiscal_year == year)].iloc[0]
        c = cf[(cf.ticker == ticker) & (cf.fiscal_year == year)].iloc[0]
        t = i.tax_expense_m / i.pre_tax_income_m if i.pre_tax_income_m > 0 else 0.0
        out[year] = c.cash_from_operations_m + i.interest_expense_m * (1 - t) + c.capital_expenditure_m + c.capitalised_development_m
    return out


def series_of(s, ticker):
    inc, cf = tables()
    what = f'historical_fcff(income, cash_flow, "{ticker}")'
    out = s.call("historical_fcff", inc, cf, ticker)
    if not isinstance(out, pd.Series):
        raise CheckFailed(f"`{what}` should return a pandas Series, but it returned {type(out).__name__}.")
    return out, what


def compare(s, ticker, years=None):
    out, what = series_of(s, ticker)
    ref = reference(ticker)
    expect.equal([int(y) for y in out.index], sorted(ref), what=f"list({what}.index)")
    for year in years or sorted(ref):
        expect.close(float(out.loc[year]), float(ref[year]), tol=1e-6, what=f"{what}[{year}]")


@check(
    "BKL's FCFF, FY2021 to FY2025",
    concept="val.fcff_dcf",
    feedback="Tax operating profit at each year's own rate, add back the non-cash items, and add the three investment "
    "lines exactly as the cash flow statement signs them: they are already negative when they are outflows.",
)
def bkl(s):
    compare(s, "BKL")


@check(
    "Indexed by fiscal year, in ascending order",
    concept="val.fcff_dcf",
    feedback="Set `fiscal_year` as the index of each filtered table before combining them, and sort it.",
)
def index(s):
    out, what = series_of(s, "BKL")
    expect.equal([int(y) for y in out.index], [2021, 2022, 2023, 2024, 2025], what=f"list({what}.index)")


@check(
    "Impairments are added back",
    category="edge",
    concept="fin.free_cash_flow",
    feedback="An impairment reduces operating profit but costs no cash in the year it is booked. Add it back, like "
    "depreciation, or a year with a large write-down shows a collapse in cash that never happened.",
)
def impairment(s):
    compare(s, "SBT", years=[2025])


@check(
    "Capitalised development and other non-cash items count",
    category="edge",
    concept="fin.free_cash_flow",
    feedback="Development spending recorded as an intangible asset is still cash spent, and `other_non_cash_m` "
    "removes gains whose cash arrives elsewhere. Both lines belong in the formula with their statement signs.",
)
def development(s):
    compare(s, "BWS", years=[2024, 2025])


@check(
    "A loss year is taxed at zero",
    category="edge",
    concept="val.fcff_dcf",
    feedback="In a year with a pre-tax loss the company pays no tax, so NOPAT is the operating result itself. "
    "Dividing a zero tax charge by a loss is not a tax rate.",
)
def loss_years(s):
    compare(s, "HLD")


@check(
    "Two routes to FCFF agree",
    category="numerical",
    concept="fin.free_cash_flow",
    feedback="FCFF is also operating cash flow plus after-tax interest plus capex and capitalised development. If "
    "your figure differs, a sign or a line is missing.",
)
def routes(s):
    compare(s, "DVR")


@check("The input tables are not changed", category="quality", concept="ds.pandas_filtering")
def no_mutation(s):
    inc, cf = tables()
    s.expect_no_mutation("historical_fcff", inc, cf, "BKL")


@check(
    "fcfe_from_fcff: BKL in FY2025",
    concept="val.fcfe",
    feedback="Lenders are paid interest, which costs shareholders only interest x (1 - t), and new net borrowing "
    "reaches shareholders: FCFF - interest x (1 - t) + net borrowing.",
)
def fcfe(s):
    t = 36.83 / 139.01
    s.expect_call("fcfe_from_fcff", 71.02183, 22.30, t, 10.30, returns=71.02183 - 22.30 * (1 - t) + 10.30, rel=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.fcfe",
    feedback="A hidden case passes Series for every argument, including a year in which the company repaid debt. "
    "Plain arithmetic operators work element by element on Series; a negative net borrowing reduces FCFE.",
)
def fcfe_series(s):
    idx = [2023, 2024, 2025]
    fcff = pd.Series([86.5, 80.4, 71.0], index=idx)
    interest = pd.Series([20.17, 21.78, 22.30], index=idx)
    tax = pd.Series([0.265, 0.265, 0.265], index=idx)
    borrowing = pd.Series([-68.29, 31.82, 10.30], index=idx)
    out = s.call("fcfe_from_fcff", fcff, interest, tax, borrowing)
    expected = [f - i * (1 - t) + b for f, i, t, b in zip(fcff, interest, tax, borrowing)]
    expect.seq_close(list(out), expected, tol=1e-9, what="fcfe_from_fcff on Series")
