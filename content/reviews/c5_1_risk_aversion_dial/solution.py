def two_fund_split(mu, vol, corr, delta):
    """Weight in the first fund that maximises mu'w - delta/2 w'Sigma w, long-only and fully invested."""
    if delta <= 0:
        raise ValueError("risk aversion must be positive")
    (m1, m2), (s1, s2) = mu, vol
    s12 = corr * s1 * s2
    w = ((m1 - m2) / delta + s2 ** 2 - s12) / (s1 ** 2 + s2 ** 2 - 2 * s12)
    return min(max(w, 0.0), 1.0)


print(two_fund_split((0.07, 0.035), (0.15, 0.05), 0.1, 3.0))
