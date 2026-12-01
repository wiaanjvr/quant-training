# Payoff at expiry per unit of a long position, for each kind of contract.
PAYOFFS = {}


def leg_profit(leg, spot):
    """quantity * (payoff - premium) at expiry; ValueError for an unknown kind."""
    pass


def profit_table(legs, spots):
    """[(spot, total profit of all legs)] for each spot, in order."""
    pass


# A collar on 1,000 barrels: own oil forward at 60, buy a 55 put, sell a 70 call.
collar = [
    {"kind": "forward", "strike": 60.0, "quantity": 1_000},
    {"kind": "put", "strike": 55.0, "quantity": 1_000, "premium": 2.10},
    {"kind": "call", "strike": 70.0, "quantity": -1_000, "premium": 1.90},
]
print(profit_table(collar, [45.0, 55.0, 60.0, 70.0, 80.0]))
