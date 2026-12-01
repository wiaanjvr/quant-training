from qcheck import CheckFailed, check, expect, short

ACCOUNTS = {"cash": 2.40, "overdraft": 1.80, "term_loan": 11.50, "asset_finance": 4.20,
            "ebitda": 6.20, "operating_profit": 3.10, "interest": 0.92}


def ratios(s, accounts):
    result = s.call("loan_ratios", dict(accounts))
    if not isinstance(result, dict) or set(result) != {"net_debt", "net_debt_to_ebitda", "interest_cover"}:
        raise CheckFailed(f"`loan_ratios(accounts)` should return a dict with net_debt, net_debt_to_ebitda and "
                          f"interest_cover; it returned {short(result)}.")
    return result


@check("Net debt counts every borrowing, less cash", concept="fin.net_debt",
       feedback="The overdraft, the term loan and the asset finance are all borrowings.")
def net_debt(s):
    expect.close(ratios(s, ACCOUNTS)["net_debt"], 1.80 + 11.50 + 4.20 - 2.40, tol=1e-9, what='loan_ratios(accounts)["net_debt"]')


@check("Net debt to EBITDA and interest cover", concept="fin.leverage_ratios",
       feedback="Interest cover is operating profit over interest; EBITDA belongs to the leverage ratio.")
def two_ratios(s):
    result = ratios(s, ACCOUNTS)
    expect.close(result["net_debt_to_ebitda"], 15.10 / 6.20, tol=1e-9, what='loan_ratios(accounts)["net_debt_to_ebitda"]')
    expect.close(result["interest_cover"], 3.10 / 0.92, tol=1e-9, what='loan_ratios(accounts)["interest_cover"]')


@check("A year with no EBITDA has no leverage ratio", category="edge", concept="fin.leverage_ratios",
       feedback="Dividing net debt by a negative EBITDA gives a negative number that reads like net cash. Return "
       "None when EBITDA is zero or below.")
def no_ebitda(s):
    bad_year = dict(ACCOUNTS, ebitda=-0.80, operating_profit=-3.90)
    result = ratios(s, bad_year)
    expect.true(result["net_debt_to_ebitda"] is None,
                f'With EBITDA of -0.80, net_debt_to_ebitda should be None; it is {short(result["net_debt_to_ebitda"])}.')
