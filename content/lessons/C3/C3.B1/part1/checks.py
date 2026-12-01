import copy
import json

import pandas as pd

from qcheck import check, expect, short

SEC = pd.read_csv("securities.csv")
PRICES = pd.read_csv("prices.csv")
BS = pd.read_csv("balance_sheet.csv")
INC = pd.read_csv("income_statement.csv")
CURVES = pd.read_csv("yield_curves.csv")
with open("wren_notes_fy2025.json", encoding="utf-8") as handle:
    WREN = json.load(handle)
KEYS = ["cost_of_debt", "cost_of_equity", "debt_value", "equity_value", "risk_free", "tax_rate", "wacc"]
DATE = "2026-10-30"
BASE = {"growth": [0.07, 0.065, 0.06, 0.05, 0.04], "ebitda_margin": 0.228, "da_pct": 0.05, "capex_pct": 0.055,
        "nwc_pct": 0.124, "tax_rate": 103.54 / 383.51}
REVENUE_0, NWC_0 = 2678.08, 371.45 + 252.49 - 291.25


def reference_capital(ticker, notes, date=DATE, erp=0.05):
    """The house rules, written out step by step from the raw rows."""
    sec = SEC[SEC.ticker == ticker].iloc[0]
    inc = INC[(INC.ticker == ticker) & (INC.fiscal_year == notes["fiscal_year"])].iloc[0]
    bs = BS[(BS.ticker == ticker) & (BS.fiscal_year == notes["fiscal_year"])].iloc[0]
    close = PRICES[(PRICES.ticker == ticker) & (PRICES.date == date)].close.iloc[0]
    y = CURVES[(CURVES.date == date) & (CURVES.currency == sec.currency) & (CURVES.tenor == "10Y")]["yield"].iloc[0]
    f = 1 if sec.currency == "EUR" else 2
    cover = inc.operating_profit_m / inc.interest_expense_m if inc.interest_expense_m else 99.0
    spread = 0.0135 if cover >= 6.5 else 0.0165 if cover >= 4.0 else 0.0340 if cover >= 2.0 else 0.0480
    rf = (1 + y / f) ** f - 1
    re = rf + sec.beta * erp
    rd = (1 + (y + spread) / f) ** f - 1
    tax = inc.tax_expense_m / inc.pre_tax_income_m if inc.pre_tax_income_m > 0 else 0.0
    e = close * bs.shares_year_end_m
    d = bs.short_term_debt_m + bs.long_term_debt_m + notes["lease_liabilities_m"]
    return {"risk_free": rf, "cost_of_equity": re, "cost_of_debt": rd, "tax_rate": tax, "equity_value": e,
            "debt_value": d, "wacc": (e * re + d * rd * (1 - tax)) / (e + d)}


def reference_dcf(revenue_0, nwc_0, drivers, wacc, g):
    revenue, nwc_prev, fcff = revenue_0, nwc_0, []
    for rate in drivers["growth"]:
        revenue *= 1 + rate
        ebitda, dep = revenue * drivers["ebitda_margin"], revenue * drivers["da_pct"]
        nwc = revenue * drivers["nwc_pct"]
        fcff.append((ebitda - dep) * (1 - drivers["tax_rate"]) + dep - revenue * drivers["capex_pct"] - (nwc - nwc_prev))
        nwc_prev = nwc
    n = len(fcff)
    pv = sum(cf / (1 + wacc) ** (t + 1) for t, cf in enumerate(fcff))
    tv = fcff[-1] * (1 + g) / (wacc - g)
    ev = pv + tv / (1 + wacc) ** n
    return {"fcff": [float(x) for x in fcff], "enterprise_value": float(ev),
            "terminal_share": float(tv / (1 + wacc) ** n / ev), "exit_multiple": float(tv / ebitda)}


def capital_of(s, ticker, notes, what):
    result = s.call("cost_of_capital", ticker, copy.deepcopy(notes), DATE, SEC, PRICES, BS, INC, CURVES)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == KEYS, f"`{what}` should return a dict with the keys {', '.join(sorted(KEYS))}, but its "
                f"keys are {short(sorted(result))}.")
    return result


def capital_matches(s, ticker, notes, what):
    result = capital_of(s, ticker, notes, what)
    ref = reference_capital(ticker, notes)
    for key in ["risk_free", "cost_of_equity", "cost_of_debt", "tax_rate", "equity_value", "debt_value", "wacc"]:
        expect.close(result[key], float(ref[key]), rel=1e-9, what=f'{what}["{key}"]')


def dcf_matches(s, revenue_0, nwc_0, drivers, wacc, g, what):
    result = s.call("dcf", revenue_0, nwc_0, copy.deepcopy(drivers), wacc, g)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == ["enterprise_value", "exit_multiple", "fcff", "terminal_share"],
                f"`{what}` should return a dict with the keys fcff, enterprise_value, terminal_share and exit_multiple, "
                f"but its keys are {short(sorted(result))}.")
    ref = reference_dcf(revenue_0, nwc_0, drivers, wacc, g)
    expect.seq_close(list(result["fcff"]), ref["fcff"], tol=1e-6, what=f'{what}["fcff"]')
    for key in ["enterprise_value", "terminal_share", "exit_multiple"]:
        expect.close(result[key], ref[key], rel=1e-9, what=f'{what}["{key}"]')


@check("Wren's cost of capital by the house rules: a WACC of about 7.60%", concept="val.wacc",
       feedback="Risk-free: the USD 10Y quoted yield on the date, converted with semi-annual compounding. Cost of "
       "equity adds beta times 5%. Wren's cover of 5.1 takes the 1.65-point spread, added to the quoted yield "
       "before converting. Debt in the weights includes the notes' lease liabilities.")
def wren_capital(s):
    capital_matches(s, "WRH", WREN, 'cost_of_capital("WRH", notes, "2026-10-30", ...)')


@check("Wren's base-case DCF: an enterprise value of about USD 8,116m, 81% of it terminal, 11.8 times EBITDA at the exit",
       concept="val.fcff_dcf",
       feedback="Grow revenue year by year; EBITDA, D&A, capex and working capital are shares of each year's revenue; "
       "FCFF is (EBITDA - D&A) after tax, plus D&A, less capex, less the increase in working capital from the year "
       "before (year 0's for the first year). Discount each year at (1 + wacc) ** t. The terminal share is the "
       "terminal value's present value over the enterprise value; the exit multiple is the undiscounted terminal "
       "value over the final year's EBITDA.")
def wren_dcf(s):
    wacc = reference_capital("WRH", WREN)["wacc"]
    dcf_matches(s, REVENUE_0, NWC_0, BASE, wacc, 0.03, "dcf(revenue_0, nwc_0, base_case, wacc, 0.03)")


@check("A WACC not above terminal growth raises ValueError", category="edge", concept="val.terminal_sanity",
       feedback="A perpetuity growing as fast as its discount rate has no value. Check before computing anything.")
def diverges(s):
    expect.raises(ValueError, s.fn("dcf"), REVENUE_0, NWC_0, copy.deepcopy(BASE), 0.03, 0.03,
                  what="dcf(revenue_0, nwc_0, base_case, 0.03, 0.03)")


@check("Neither function changes its arguments", category="quality", concept="val.explicit_forecast",
       feedback="Read the drivers and notes without writing into them; build new arrays for the forecast.")
def no_mutation(s):
    s.expect_no_mutation("dcf", REVENUE_0, NWC_0, copy.deepcopy(BASE), 0.076, 0.03)
    s.expect_no_mutation("cost_of_capital", "WRH", copy.deepcopy(WREN), DATE, SEC.copy(), PRICES.copy(), BS.copy(), INC.copy(), CURVES.copy())


@check("Hidden check", hidden=True, concept="val.currency_consistency",
       feedback="A hidden case values a euro company. Euro government yields compound once a year, so the "
       "conversion to annual effective uses f = 1 for both the risk-free rate and the cost of debt; every rate "
       "comes from the company's own currency.")
def euro(s):
    notes = {"ticker": "FNM", "fiscal_year": 2025, "lease_liabilities_m": 64.0, "non_controlling_interests_m": 0.0,
             "associates_m": 0.0, "options": []}
    capital_matches(s, "FNM", notes, "the cost of capital")


@check("Hidden check", hidden=True, category="edge", concept="val.cost_of_debt",
       feedback="A hidden case is a loss-making company: no pre-tax profit means no tax shield (a tax rate of 0), "
       "and an interest cover below two takes the highest spread. Another uses an earlier fiscal year from its "
       "notes.")
def loss_maker(s):
    capital_matches(s, "ELB", {"ticker": "ELB", "fiscal_year": 2025, "lease_liabilities_m": 0.0, "options": []}, "the cost of capital")
    capital_matches(s, "LKD", {"ticker": "LKD", "fiscal_year": 2024, "lease_liabilities_m": 25.0, "options": []}, "the cost of capital")


@check("Hidden check", hidden=True, category="edge", concept="val.explicit_forecast",
       feedback="A hidden case uses a forecast of another length, other drivers and a company with falling revenue "
       "in one year. Nothing about five years or about Wren belongs in `dcf`.")
def other_forecast(s):
    drivers = {"growth": [0.12, -0.03, 0.05], "ebitda_margin": 0.31, "da_pct": 0.08, "capex_pct": 0.09,
               "nwc_pct": 0.05, "tax_rate": 0.27}
    dcf_matches(s, 640.0, 30.0, drivers, 0.095, 0.025, "the DCF")


@check("Hidden check", hidden=True, category="edge", concept="val.wacc",
       feedback="Notes for one company passed with another company's ticker must raise ValueError before anything "
       "is computed: a WACC built on the wrong company's leases looks exactly like a right one.")
def wrong_notes(s):
    expect.raises(ValueError, s.fn("cost_of_capital"), "LKD", copy.deepcopy(WREN), DATE, SEC, PRICES, BS, INC, CURVES,
                  what="cost_of_capital with another company's notes")


def reference_api(revenue_0, nwc_0, drivers, wacc, terminal_growth):
    """A correct dcf with the specified interface, for running the player's tests."""
    if wacc <= terminal_growth:
        raise ValueError("the WACC must be above terminal growth")
    return reference_dcf(revenue_0, nwc_0, drivers, wacc, terminal_growth)


def far_terminal(revenue_0, nwc_0, drivers, wacc, terminal_growth):
    """Broken: the terminal value is discounted one year too far."""
    result = dict(reference_api(revenue_0, nwc_0, drivers, wacc, terminal_growth))
    n = len(drivers["growth"])
    pv_terminal = result["terminal_share"] * result["enterprise_value"]
    result["enterprise_value"] -= pv_terminal - pv_terminal / (1 + wacc)
    result["terminal_share"] = pv_terminal / (1 + wacc) / result["enterprise_value"]
    return result


def no_opening_capital(revenue_0, nwc_0, drivers, wacc, terminal_growth):
    """Broken: year 0's working capital is ignored, as if the business started with none."""
    return reference_api(revenue_0, 0.0, drivers, wacc, terminal_growth)


def sound_tests(s):
    outcomes = s.run_tests(replace={"dcf": reference_api})
    expect.true(len(outcomes) >= 2, f"Tobias asked for at least two `test_` functions; there are {len(outcomes)}.")
    failing = [(name, message) for name, ok, message in outcomes if not ok]
    if failing:
        name, message = failing[0]
        expect.true(False, f"`{name}` fails against a correct `dcf` ({message}). A test that fails on correct code "
                    "asserts something that is not true: check the figure you worked out by hand.")
    return {name for name, ok, _ in outcomes if ok}


def catches(s, faulty, fault):
    sound = sound_tests(s)
    caught = [name for name, ok, _ in s.run_tests(replace={"dcf": faulty}) if name in sound and not ok]
    expect.true(bool(caught), f"Your tests all pass against a `dcf` that {fault}. No test notices.")


@check("Your tests pass on a correct dcf and catch a terminal value discounted a year too far", category="quality",
       concept="se.unit_tests",
       feedback="Each test should call `dcf` on a case small enough to work out on paper and assert that figure within "
       "a tolerance. Assert on the enterprise value itself: a test that only checks the type of the result, or that "
       "the value is positive, catches nothing.")
def tests_catch_terminal(s):
    catches(s, far_terminal, "discounts the terminal value one year too far")


@check("Hidden check", hidden=True, category="quality", concept="se.unit_tests",
       feedback="A hidden check runs your tests against a `dcf` that ignores year 0's working capital in the first "
       "year's change. A test on a case with working capital at the start, asserting the first year's FCFF, "
       "would notice.")
def tests_catch_capital(s):
    catches(s, no_opening_capital, "ignores year 0's working capital")
