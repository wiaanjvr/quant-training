import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["free_cash_flow_m", "dividends_paid_m", "buy_backs_m", "fcf_dividend_cover", "fcf_after_payouts_m",
           "net_borrowing_m", "verdict"]
NAN = float("nan")


def reference(ticker):
    with open("cash_flow.csv", encoding="utf-8", newline="") as handle:
        rows = {int(r["fiscal_year"]): r for r in csv.DictReader(handle) if r["ticker"] == ticker}
    out = {}
    for year in sorted(rows):
        r = rows[year]
        fcf = float(r["free_cash_flow_m"])
        dividends = -float(r["dividends_paid_m"])
        issued = float(r["shares_issued_repurchased_m"])
        buy_backs = -issued if issued < 0 else 0.0
        after = fcf - dividends - buy_backs
        if dividends == 0 and buy_backs == 0:
            verdict = "no payouts"
        elif after >= 0:
            verdict = "covered"
        elif fcf >= dividends:
            verdict = "dividend covered, buy-backs not"
        else:
            verdict = "dividend not covered"
        out[year] = {"free_cash_flow_m": fcf, "dividends_paid_m": dividends, "buy_backs_m": buy_backs,
                     "fcf_dividend_cover": fcf / dividends if dividends > 0 else NAN, "fcf_after_payouts_m": after,
                     "net_borrowing_m": float(r["net_borrowing_m"]), "verdict": verdict}
    return out


def run(s, ticker, flows=None, what=None):
    flows = pd.read_csv("cash_flow.csv") if flows is None else flows
    what = what or f'dividend_funding(cash_flow, "{ticker}")'
    try:
        table = s.fn("dividend_funding")(flows, ticker)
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
            got, expected = table.loc[year, column], want[year][column]
            if column == "verdict":
                expect.equal(str(got), expected, what=f"{what}.loc[{year}, \"verdict\"]")
                continue
            got = float(got)
            if math.isnan(expected):
                if not math.isnan(got):
                    raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be NaN.")
            elif math.isnan(got) or abs(got - expected) > 1e-6:
                raise CheckFailed(f"`{what}` gives {column} = {got!r} in {year}; it should be {round(expected, 6)!r}.")


@check("Cinder Gas: free cash flow against dividends and buy-backs", concept="fin.dividends",
       feedback="Dividends and buy-backs are outflows, negative as filed; the brief wants them as positive amounts. "
       "Buy-backs are the negative values of `shares_issued_repurchased_m`; issues are not payouts.")
def cinder_numbers(s):
    table, what = run(s, "CDG")
    expect.close(float(table.loc[2025, "fcf_after_payouts_m"]), -12.96, kind="money", what=f"{what}.loc[2025, \"fcf_after_payouts_m\"]")
    same(table, what, "CDG", columns=COLUMNS[:6])


@check("Cinder Gas: the verdict for each year", concept="fin.buybacks",
       feedback="Test in the brief's order: no payouts; free cash flow at least dividends plus buy-backs; free cash "
       "flow at least the dividend; otherwise the dividend was not covered.")
def cinder_verdicts(s):
    table, what = run(s, "CDG")
    same(table, what, "CDG", columns=["verdict"])


@check("Fenland Electric: share issues are not buy-backs", category="edge", concept="fin.buybacks",
       feedback="In a year of net share issues `shares_issued_repurchased_m` is positive: money came in. The "
       "buy-backs that year are 0.0.")
def fenland(s):
    table, what = run(s, "FEL")
    same(table, what, "FEL")


@check("Companies that pay no dividend", category="edge", concept="fin.dividends",
       feedback="With no dividend there is nothing to cover: NaN, not infinity or zero. A company that neither paid "
       "a dividend nor bought back shares gets the verdict \"no payouts\", even when its free cash flow is negative.")
def non_payers(s):
    flows = pd.read_csv("cash_flow.csv").sample(frac=1.0, random_state=51)
    before = flows.copy(deep=True)
    for ticker in ["ALD", "HLD"]:
        table, what = run(s, ticker, flows, f'dividend_funding(shuffled cash_flow, "{ticker}")')
        same(table, what, ticker)
    expect.true(flows.equals(before), "`dividend_funding` changed the table it was given.")


@check("Dividends and buy-backs together: Kimber Paper and Dunmore Pharma", concept="fin.buybacks",
       feedback="Add both payouts before comparing with free cash flow. A company can cover its dividend easily and "
       "still spend more than its free cash flow once its buy-backs are counted.")
def both_payouts(s):
    for ticker in ["KMP", "DNP"]:
        table, what = run(s, ticker)
        same(table, what, ticker)


@check("FINDINGS has the five keys, of the right kinds", category="quality", concept="fin.dividends",
       feedback="FINDINGS is a dict with exactly dividend_yield, fcf_cover_fy2025, shortfall_years (numbers), "
       "dividend_covered_fy2025 (True or False) and note (two or three sentences).")
def findings_shape(s):
    s.findings({"dividend_yield": "number", "fcf_cover_fy2025": "number", "shortfall_years": "number",
                "dividend_covered_fy2025": "bool", "note": "text"})


@check("FINDINGS: Camille's figures for Cinder Gas", concept="fin.dividends",
       feedback="The yield is FY2025's declared dividend per share over 85.58. The cover is FY2025's free cash flow "
       "over the dividends paid that year. Count every year, FY2021 to FY2025, in which dividends and buy-backs "
       "together exceeded free cash flow.")
def findings_values(s):
    found = s.findings({"dividend_yield": "number", "fcf_cover_fy2025": "number", "shortfall_years": "number",
                        "dividend_covered_fy2025": "bool", "note": "text"})
    expect.close(found["dividend_yield"], 6.1190 / 85.58, tol=1e-6, what='FINDINGS["dividend_yield"]')
    expect.close(found["fcf_cover_fy2025"], 100.89 / 65.86, tol=1e-6, what='FINDINGS["fcf_cover_fy2025"]')
    expect.equal(int(found["shortfall_years"]), 3, what='FINDINGS["shortfall_years"]')
    expect.true(bool(found["dividend_covered_fy2025"]) is True,
                'FINDINGS["dividend_covered_fy2025"] should be True: FY2025 free cash flow of 100.89m paid for dividends of 65.86m.')
