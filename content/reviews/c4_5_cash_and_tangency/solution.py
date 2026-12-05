def cml_mix(target_vol, risky_return, risky_vol, rf):
    """Shares of the risky portfolio and cash with volatility target_vol, and the mix's expected return."""
    share = target_vol / risky_vol
    if share > 1:
        raise ValueError("the target needs borrowing, which the firm does not do for clients")
    return {"risky_share": share, "cash_share": 1 - share, "expected_return": rf + share * (risky_return - rf)}


print(cml_mix(0.06, 0.089, 0.099, 0.0453))
