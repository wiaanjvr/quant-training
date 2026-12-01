import pandas as pd

from qcheck import CheckFailed, check, expect

COLUMNS = ["revenue", "ebitda", "d_and_a", "ebit", "nopat", "capex", "change_nwc", "fcff"]
KEYS = ["enterprise_value", "forecast", "pv_explicit", "pv_terminal", "terminal_value"]
EV_BASE = {"growth": [0.09, 0.08, 0.07, 0.06, 0.05], "ebitda_margin": 0.175, "da_pct": 0.0467, "capex_pct": 0.063,
           "nwc_pct": 0.12, "tax_rate": 0.265, "wacc": 0.144, "terminal_growth": 0.05}
_T = {}


def tables():
    if not _T:
        _T["inc"] = pd.read_csv("income_statement.csv")
        _T["bs"] = pd.read_csv("balance_sheet.csv")
    return _T["inc"].copy(), _T["bs"].copy()


def reference(ticker, base_year, a):
    """Independent route: a year-by-year loop and an explicit long tail instead of the Gordon formula."""
    inc, bs = tables()
    i = inc[(inc.ticker == ticker) & (inc.fiscal_year == base_year)].iloc[0]
    b = bs[(bs.ticker == ticker) & (bs.fiscal_year == base_year)].iloc[0]
    revenue, nwc = i.revenue_m, b.receivables_m + b.inventory_m - b.payables_m
    rows, pv = {}, 0.0
    for k, g in enumerate(a["growth"], start=1):
        revenue *= 1 + g
        ebitda, da = a["ebitda_margin"] * revenue, a["da_pct"] * revenue
        ebit = ebitda - da
        nopat, capex = ebit * (1 - a["tax_rate"]), a["capex_pct"] * revenue
        change = a["nwc_pct"] * revenue - nwc
        nwc = a["nwc_pct"] * revenue
        fcff = nopat + da - capex - change
        rows[base_year + k] = [revenue, ebitda, da, ebit, nopat, capex, change, fcff]
        pv += fcff / (1 + a["wacc"]) ** k
    n = len(a["growth"])
    last = rows[base_year + n][-1]
    w, g = a["wacc"], a["terminal_growth"]
    tail, term = 0.0, last / (1 + w) ** n
    for _ in range(6000):                       # every year after the forecast, one at a time
        term *= (1 + g) / (1 + w)
        tail += term
    tv = last * (1 + g) / (w - g)
    table = pd.DataFrame.from_dict(rows, orient="index", columns=COLUMNS)
    return {"forecast": table, "pv_explicit": pv, "terminal_value": tv, "pv_terminal": tail, "enterprise_value": pv + tail}


def result(s, ticker, base_year, a, what):
    inc, bs = tables()
    out = s.call("dcf_valuation", inc, bs, ticker, base_year, a)
    if not isinstance(out, dict):
        raise CheckFailed(f"`{what}` should return a dict, but it returned {type(out).__name__}.")
    if sorted(out) != KEYS:
        raise CheckFailed(f"`{what}` should have exactly the keys {KEYS}; it has {sorted(out)}.")
    return out


def compare_numbers(out, ref, what, keys=("pv_explicit", "terminal_value", "pv_terminal", "enterprise_value")):
    for key in keys:
        expect.close(float(out[key]), float(ref[key]), rel=1e-8, what=f'{what}["{key}"]')


def copy_of(a):
    return {**a, "growth": list(a["growth"])}


@check(
    "BKL: Eleanor's base case",
    concept="val.fcff_dcf",
    feedback="Read FY2025's revenue and NWC from the statements, forecast five years of FCFF, discount each at the "
    "WACC, and add the terminal value discounted from the end of FY2030.",
)
def bkl(s):
    what = 'dcf_valuation(income, balance_sheet, "BKL", 2025, base_case)'
    out = result(s, "BKL", 2025, copy_of(EV_BASE), what)
    compare_numbers(out, reference("BKL", 2025, EV_BASE), what, keys=("enterprise_value",))


@check(
    "The forecast table",
    concept="val.explicit_forecast",
    feedback="The forecast must have the eight columns in order, one row per growth rate, indexed by fiscal year, "
    "with the change in NWC measured from the base year's balance sheet.",
)
def forecast(s):
    what = 'dcf_valuation(..., "BKL", 2025, base_case)["forecast"]'
    out = result(s, "BKL", 2025, copy_of(EV_BASE), what)["forecast"]
    ref = reference("BKL", 2025, EV_BASE)["forecast"]
    if not isinstance(out, pd.DataFrame) or list(out.columns) != COLUMNS:
        raise CheckFailed(f"`{what}` should be a DataFrame with the columns {COLUMNS}.")
    expect.equal([int(y) for y in out.index], list(ref.index), what=f"list({what}.index)")
    for column in COLUMNS:
        for year in ref.index:
            expect.close(float(out.loc[year, column]), float(ref.loc[year, column]), rel=1e-9, tol=1e-9,
                         what=f'{what}.loc[{year}, "{column}"]')


@check(
    "The explicit years and the terminal value, separately",
    concept="val.present_value",
    feedback="The terminal value is the last year's FCFF grown once at terminal growth, over WACC minus growth. It "
    "stands at the end of the last forecast year, so its present value divides by (1 + wacc) to the number of "
    "forecast years.",
)
def parts(s):
    what = 'dcf_valuation(..., "BKL", 2025, base_case)'
    compare_numbers(result(s, "BKL", 2025, copy_of(EV_BASE), what), reference("BKL", 2025, EV_BASE), what)


@check(
    "Another company, another base year",
    concept="val.explicit_forecast",
    feedback="The base year's revenue and NWC must come from the statements for the ticker and year you are given.",
)
def dvr(s):
    a = {"growth": [0.04, 0.04, 0.035], "ebitda_margin": 0.145, "da_pct": 0.0426, "capex_pct": 0.05,
         "nwc_pct": 0.147, "tax_rate": 0.2145, "wacc": 0.1395, "terminal_growth": 0.045}
    what = 'dcf_valuation(income, balance_sheet, "DVR", 2024, ...)'
    compare_numbers(result(s, "DVR", 2024, copy_of(a), what), reference("DVR", 2024, a), what)


@check(
    "Impossible inputs raise ValueError",
    category="edge",
    concept="val.gordon_growth",
    feedback="A WACC at or below terminal growth gives no finite terminal value, and a ticker or year with no "
    "statement row cannot be valued. Raise ValueError in both cases rather than return a number.",
)
def impossible(s):
    inc, bs = tables()
    fn = s.fn("dcf_valuation")
    expect.raises(ValueError, fn, inc, bs, "BKL", 2025, {**copy_of(EV_BASE), "wacc": 0.05}, what="dcf_valuation with wacc equal to terminal growth")
    expect.raises(ValueError, fn, inc, bs, "BKL", 2031, copy_of(EV_BASE), what='dcf_valuation(..., "BKL", 2031, ...)')


@check(
    "ASSUMPTIONS holds Eleanor's base case",
    category="quality",
    concept="val.explicit_forecast",
    feedback="Put the base case at the top level of your file as a dict called `ASSUMPTIONS`, with the eight keys "
    "and Eleanor's values, so that every assumption is visible in one place.",
)
def assumptions(s):
    a = s.var("ASSUMPTIONS")
    expect.true(isinstance(a, dict) and sorted(a) == sorted(EV_BASE), "`ASSUMPTIONS` should be a dict with the eight keys")
    expect.seq_close(list(a["growth"]), EV_BASE["growth"], tol=1e-12, what='ASSUMPTIONS["growth"]')
    for key in EV_BASE:
        if key != "growth":
            expect.close(a[key], EV_BASE[key], tol=1e-12, what=f'ASSUMPTIONS["{key}"]')


@check("Neither the tables nor the assumptions are changed", category="quality", concept="val.fcff_dcf")
def no_mutation(s):
    inc, bs = tables()
    s.expect_no_mutation("dcf_valuation", inc, bs, "BKL", 2025, copy_of(EV_BASE))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.fcff_dcf",
    feedback="A hidden case values a company over seven years with a different WACC and terminal growth. Nothing "
    "about BKL, five years, 14.4% or 5% may be fixed inside the function: read everything from the arguments.",
)
def hidden_long(s):
    a = {"growth": [0.12, 0.10, 0.09, 0.08, 0.07, 0.06, 0.05], "ebitda_margin": 0.21, "da_pct": 0.05,
         "capex_pct": 0.07, "nwc_pct": 0.09, "tax_rate": 0.25, "wacc": 0.11, "terminal_growth": 0.04}
    compare_numbers(result(s, "CFA", 2025, copy_of(a), "dcf_valuation on a hidden case"), reference("CFA", 2025, a),
                    "dcf_valuation on a hidden case")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="val.present_value",
    feedback="A hidden case forecasts a single year. The terminal value then stands at the end of year 1 and is "
    "discounted once; an off-by-one in the discounting shows up immediately here.",
)
def hidden_one_year(s):
    a = {**copy_of(EV_BASE), "growth": [0.06]}
    compare_numbers(result(s, "BKL", 2025, a, "dcf_valuation on a hidden case"), reference("BKL", 2025, a),
                    "dcf_valuation on a hidden case")
