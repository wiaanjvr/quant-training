def desk_units(vega, theta, rho):
    """Vega per volatility point, theta per day, rho per basis point."""
    return vega / 100, theta / 365, rho / 10_000


def move_estimate(vega, theta, rho, vol_points, days, bp):
    """First-order change in value for a volatility move in points, days passing and a rate move in basis points."""
    return vega * vol_points / 100 + theta * days / 365 + rho * bp / 10_000


print(desk_units(182_400, -61_320, -95_000), round(move_estimate(182_400, -61_320, -95_000, 2, 3, 10), 2))
