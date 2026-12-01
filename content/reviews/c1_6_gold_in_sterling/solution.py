nav_start, nav_end = 33.2727, 37.7227             # KGLD NAV, USD
usd_per_gbp_start, usd_per_gbp_end = 1.261772, 1.300531


def sterling_return(dollar_return, usd_per_gbp_start, usd_per_gbp_end):
    """(total, currency): the return in pounds and the dollar's return in pounds."""
    currency = usd_per_gbp_start / usd_per_gbp_end - 1
    return (1 + dollar_return) * (1 + currency) - 1, currency


print(sterling_return(nav_end / nav_start - 1, usd_per_gbp_start, usd_per_gbp_end))
