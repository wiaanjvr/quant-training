import pandas as pd

from qcheck import CheckFailed, check, expect

COLUMNS = ["currency", "beta", "risk_free", "cost_of_equity", "cost_of_debt", "tax_rate", "debt_weight", "wacc"]
_T = {}


def tables():
    if not _T:
        for name, file in [("securities", "securities.csv"), ("prices", "prices.csv"), ("balance_sheet", "balance_sheet.csv"),
                           ("income", "income_statement.csv"), ("curves", "yield_curves.csv")]:
            _T[name] = pd.read_csv(file)
    return [_T[n].copy() for n in ("securities", "prices", "balance_sheet", "income", "curves")]


def reference(date, erp=0.05, given=None):
    """Independent route: plain dictionaries and a loop, company by company."""
    securities, prices, balance_sheet, income, curves = given or tables()
    d = pd.Timestamp(date)
    fy = d.year - 1 if (d.month, d.day) >= (3, 1) else d.year - 2
    close = {r.ticker: r.close for r in prices[prices.date == date].itertuples()}
    bs = {r.ticker: r for r in balance_sheet[balance_sheet.fiscal_year == fy].itertuples()}
    inc = {r.ticker: r for r in income[income.fiscal_year == fy].itertuples()}
    on_day = curves[(curves.date == date) & (curves.tenor == "10Y")]
    tens = dict(zip(on_day["currency"], on_day["yield"]))
    rows = {}
    for r in securities.itertuples():
        if r.sector == "Financials":
            continue
        f = 1 if r.currency == "EUR" else 2
        y = tens[r.currency]
        i, b = inc[r.ticker], bs[r.ticker]
        if i.interest_expense_m == 0:
            spread = 0.0135
        else:
            cover = i.operating_profit_m / i.interest_expense_m
            spread = 0.0135 if cover >= 6.5 else 0.0165 if cover >= 4.0 else 0.0340 if cover >= 2.0 else 0.0480
        rf = (1 + y / f) ** f - 1
        re = rf + r.beta * erp
        rd = (1 + (y + spread) / f) ** f - 1
        tax = i.tax_expense_m / i.pre_tax_income_m if i.pre_tax_income_m > 0 else 0.0
        debt = b.short_term_debt_m + b.long_term_debt_m
        equity = close[r.ticker] * b.shares_year_end_m
        wd = debt / (debt + equity)
        rows[r.ticker] = dict(currency=r.currency, beta=r.beta, risk_free=rf, cost_of_equity=re, cost_of_debt=rd,
                              tax_rate=tax, debt_weight=wd, wacc=(1 - wd) * re + wd * rd * (1 - tax))
    out = pd.DataFrame.from_dict(rows, orient="index")[COLUMNS].sort_index()
    out.index.name = "ticker"
    return out


def table_of(s, date, erp=None, what=None, given=None):
    what = what or f'wacc_table(securities, prices, balance_sheet, income, curves, "{date}")'
    args = (given or tables()) + [date] + ([erp] if erp is not None else [])
    out = s.call("wacc_table", *args)
    if not isinstance(out, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {type(out).__name__}.")
    return out


def frame_close(actual, expected, what, columns=None):
    """Compare column by column and report the first company and column that differ."""
    columns = columns or COLUMNS
    missing = [c for c in columns if c not in actual.columns]
    if missing:
        raise CheckFailed(f"`{what}`: the table has no column {missing[0]!r}.")
    if list(actual.index) != list(expected.index):
        raise CheckFailed(f"`{what}`: the rows should be the {len(expected)} non-financial tickers in ascending order.")
    for column in columns:
        for ticker in expected.index:
            want, got = expected.loc[ticker, column], actual.loc[ticker, column]
            if isinstance(want, str):
                ok = got == want
            else:
                try:
                    ok = abs(float(got) - float(want)) <= max(1e-12, 1e-9 * abs(float(want)))
                except (TypeError, ValueError):
                    ok = False
            if not ok:
                shown_want = want if isinstance(want, str) else round(float(want), 10)
                try:
                    shown_got = got if isinstance(got, str) else round(float(got), 10)
                except (TypeError, ValueError):
                    shown_got = got
                raise CheckFailed(f"`{what}`: table.loc[{ticker!r}, {column!r}] should be {shown_want!r}, but it is {shown_got!r}.")


@check(
    "One row per non-financial company, the eight columns, a sorted ticker index",
    concept="val.wacc_pitfalls",
    feedback="Leave out the Financials sector: a bank's deposits are its raw material, not its capital. Index by "
    "`ticker` in ascending order, and return exactly the eight columns in the order the brief lists.",
)
def shape(s):
    out = table_of(s, "2026-10-30")
    ref = reference("2026-10-30")
    expect.equal(list(out.columns), COLUMNS, what="list(table.columns)")
    expect.equal(list(out.index), list(ref.index), what="list(table.index)")


@check(
    "Risk-free rates and costs of equity in each company's own currency",
    concept="val.cost_of_equity",
    feedback="Take each company's own currency's 10-year yield on the date and convert it to annual effective: once "
    "a year for EUR, twice for the others. The cost of equity adds beta times the premium.",
)
def equity_side(s):
    out = table_of(s, "2026-10-30")
    frame_close(out, reference("2026-10-30"), "the risk_free and cost_of_equity columns", ["risk_free", "cost_of_equity"])


@check(
    "Costs of debt from the house spread, converted after adding it",
    concept="val.cost_of_debt",
    feedback="Rate each company by its interest cover, add that band's spread to the quoted 10-year yield, and only "
    "then convert to annual effective. A loss gives a negative cover: the lowest band.",
)
def debt_side(s):
    out = table_of(s, "2026-10-30")
    frame_close(out, reference("2026-10-30"), "the cost_of_debt column", ["cost_of_debt"])


@check(
    "Tax rates, with no shield for a loss",
    category="edge",
    concept="val.cost_of_debt",
    feedback="A company with a pre-tax loss pays no tax this year, so interest saves it nothing: its tax rate in the "
    "WACC is 0.0, not the negative or meaningless ratio that dividing by a loss produces.",
)
def tax_side(s):
    given = tables()
    income = given[3]
    in_2025 = income["fiscal_year"] == 2025
    income.loc[in_2025 & (income["ticker"] == "ELB"), "tax_expense_m"] = -4.0       # a tax credit on a loss
    income.loc[in_2025 & (income["ticker"] == "LDR"), "pre_tax_income_m"] = 0.0     # break-even
    out = table_of(s, "2026-10-30", given=given, what="wacc_table(...) with a tax credit and a break-even year")
    frame_close(out, reference("2026-10-30", given=[g.copy() for g in given]),
                "wacc_table(...) with a tax credit and a break-even year", ["tax_rate"])


@check(
    "Market-value debt weights",
    concept="fin.net_debt",
    feedback="Debt is short-term plus long-term borrowings; equity is the close on the date times the year-end "
    "shares. Book equity, net debt or total liabilities would each give a different weight.",
)
def weights(s):
    out = table_of(s, "2026-10-30")
    frame_close(out, reference("2026-10-30"), "the debt_weight column", ["debt_weight"])


@check(
    "Blackwater Logistics' WACC on 30 October 2026",
    concept="val.wacc",
    feedback="Weight the cost of equity by one minus the debt weight, and the after-tax cost of debt by the debt "
    "weight.",
)
def bkl(s):
    out = table_of(s, "2026-10-30")
    if "BKL" not in out.index or "wacc" not in out.columns:
        raise CheckFailed("The table should have a row for BKL and a `wacc` column.")
    expect.close(float(out.loc["BKL", "wacc"]), float(reference("2026-10-30").loc["BKL", "wacc"]), kind="closed_form",
                 what='table.loc["BKL", "wacc"]')


@check("The whole table matches", category="numerical", concept="val.wacc")
def whole(s):
    frame_close(table_of(s, "2026-10-30"), reference("2026-10-30"), "the table for 2026-10-30")


@check("The input tables are not changed", category="quality", concept="val.wacc")
def no_mutation(s):
    s.expect_no_mutation("wacc_table", *tables(), "2026-10-30")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.wacc",
    feedback="A hidden case uses a date in February, before the latest year's accounts were published, and a "
    "different equity risk premium. Choose the fiscal year from the date by the 1 March rule, and use the premium "
    "you are given rather than a fixed 5%.",
)
def earlier_date(s):
    out = table_of(s, "2026-02-27", 0.06, what="wacc_table on a hidden date")
    frame_close(out, reference("2026-02-27", 0.06), "wacc_table on a hidden date")
