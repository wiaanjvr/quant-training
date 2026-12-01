def bid_multiples(offer_per_share, shares_m, short_term_debt_m, long_term_debt_m, cash_m, ebitda_m, net_income_m):
    """EV/EBITDA and P/E implied by a cash offer per share; NaN where the denominator is not positive."""
    equity_value = offer_per_share * shares_m
    enterprise_value = equity_value + short_term_debt_m + long_term_debt_m - cash_m
    return {
        "ev_ebitda": enterprise_value / ebitda_m if ebitda_m > 0 else float("nan"),
        "pe": equity_value / net_income_m if net_income_m > 0 else float("nan"),
    }


print(bid_multiples(6.40, 42.5, 18.0, 96.0, 41.0, 38.2, 17.9))
