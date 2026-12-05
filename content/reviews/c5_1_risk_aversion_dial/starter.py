def two_fund_split(mu, vol, corr, delta):
    """Weight in the first fund that maximises mu'w - delta/2 w'Sigma w, long-only and fully invested."""
    pass


print(two_fund_split((0.07, 0.035), (0.15, 0.05), 0.1, 3.0))
