from qcheck import CheckFailed, check, expect, short

ACCOUNTS = {"net_income": 8.40, "shares_open": 21.0, "shares_close": 21.0, "dps": 0.22,
            "free_cash_flow": 3.93, "dividends_paid": 4.62}


def result(s, accounts):
    got = s.call("payout_check", dict(accounts))
    if not isinstance(got, dict) or set(got) != {"eps_basic", "payout_ratio", "fcf_cover"}:
        raise CheckFailed(f"`payout_check(accounts)` should return a dict with eps_basic, payout_ratio and fcf_cover; "
                          f"it returned {short(got)}.")
    return got


@check("Last year's EPS and payout ratio", concept="fin.eps",
       feedback="Basic EPS divides net income by the average share count; the payout ratio divides the dividend per "
       "share by it.")
def profit_side(s):
    got = result(s, ACCOUNTS)
    expect.close(got["eps_basic"], 0.40, tol=1e-12, what='payout_check(accounts)["eps_basic"]')
    expect.close(got["payout_ratio"], 0.55, tol=1e-12, what='payout_check(accounts)["payout_ratio"]')


@check("Cover by free cash flow", concept="fin.dividends",
       feedback="Free cash flow over the dividends paid in the year: a cover below 1 means the dividend took more "
       "cash than the business freed up.")
def cash_side(s):
    expect.close(result(s, ACCOUNTS)["fcf_cover"], 3.93 / 4.62, tol=1e-12, what='payout_check(accounts)["fcf_cover"]')


@check("A year in which the share count fell", category="edge", concept="fin.eps",
       feedback="When shares were bought back during the year, the average count is below the opening and above the "
       "closing one. Use the average.")
def buy_back_year(s):
    got = result(s, {"net_income": 9.10, "shares_open": 21.0, "shares_close": 19.0, "dps": 0.25,
                     "free_cash_flow": 6.30, "dividends_paid": 4.62})
    expect.close(got["eps_basic"], 9.10 / 20.0, tol=1e-12, what='payout_check(...)["eps_basic"]')
    expect.close(got["payout_ratio"], 0.25 / (9.10 / 20.0), tol=1e-12, what='payout_check(...)["payout_ratio"]')
