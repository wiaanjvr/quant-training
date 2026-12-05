def bootstrap_annual(par_yields):
    """Discount factors P(1), ..., P(n) from annual-coupon par yields for 1, ..., n years."""
    factors = []
    for coupon in par_yields:
        factors.append((1 - coupon * sum(factors)) / (1 + coupon))
    return factors


print(bootstrap_annual([0.0236, 0.0260, 0.0278]))
