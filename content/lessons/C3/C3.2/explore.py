# Explore: change the inputs, run, and read the output. Nothing here is graded.
import numpy as np
from scipy.optimize import brentq

# A simplified Yarrow-style bond, priced on a coupon date so that there is no accrued interest:
# 10.5% a year paid in two halves, eleven coupons left, 100 repaid with the last one.
coupon_rate = 0.105
f = 2                     # coupons a year
periods = 11
price = 101.294           # per 100 of face value

flows = np.full(periods, 100 * coupon_rate / f)
flows[-1] += 100
k = np.arange(1, periods + 1)


def bond_price(y):
    """Price per 100 at a yield y quoted with f compounding periods a year."""
    return float((flows / (1 + y / f) ** k).sum())


low, high = -0.5, 1.0
print("Pricing error at the ends of the bracket:", round(bond_price(low) - price, 2), round(bond_price(high) - price, 2))
ytm = brentq(lambda y: bond_price(y) - price, low, high)
print("Yield to maturity, quoted:", round(ytm, 6))
print("Annual effective:", round((1 + ytm / f) ** f - 1, 6))
print("Repriced at that yield:", round(bond_price(ytm), 4))

# The cost of equity in rand, from the 10-year yields on 30 October 2026 (semi-annual par yields).
rf_zar = (1 + 0.09186 / 2) ** 2 - 1
rf_usd = (1 + 0.04054 / 2) ** 2 - 1
beta, erp = 0.56, 0.05
r_e = rf_zar + beta * erp
print("Yarrow's cost of equity in rand:", round(r_e, 5))
