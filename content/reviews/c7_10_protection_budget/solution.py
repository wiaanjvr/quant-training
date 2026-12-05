def annual_cost(premium, spot, years):
    """The premium as a fraction of the spot, per year."""
    return premium / spot / years


def breakeven_fall(spot, strike, premium):
    """The fall beyond which a protective put has paid back its premium."""
    return 1 - (strike - premium) / spot


print(round(annual_cost(2.95, 66.87, 0.5), 4), round(breakeven_fall(66.87, 60.0, 2.95), 4))
