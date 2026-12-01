# Payoff at expiry per unit of a long position, for each kind of contract.
PAYOFFS = {
    "forward": lambda spot, strike: spot - strike,
    "call": lambda spot, strike: max(spot - strike, 0.0),
    "put": lambda spot, strike: max(strike - spot, 0.0),
}


def leg_profit(leg, spot):
    """quantity * (payoff - premium) at expiry; ValueError for an unknown kind."""
    kind = leg["kind"]
    if kind not in PAYOFFS:
        raise ValueError(f"unknown kind of contract: {kind!r}")
    payoff = PAYOFFS[kind](spot, leg["strike"])
    return leg["quantity"] * (payoff - leg.get("premium", 0.0))


def profit_table(legs, spots):
    """[(spot, total profit of all legs)] for each spot, in order."""
    return [(spot, sum(leg_profit(leg, spot) for leg in legs)) for spot in spots]


# A collar on 1,000 barrels: own oil forward at 60, buy a 55 put, sell a 70 call.
collar = [
    {"kind": "forward", "strike": 60.0, "quantity": 1_000},
    {"kind": "put", "strike": 55.0, "quantity": 1_000, "premium": 2.10},
    {"kind": "call", "strike": 70.0, "quantity": -1_000, "premium": 1.90},
]
print(profit_table(collar, [45.0, 55.0, 60.0, 70.0, 80.0]))
