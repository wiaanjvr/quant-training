def risk_shares(weights, vols, corr):
    """Each holding's share of the portfolio's volatility, w_i (Sigma w)_i / sigma_p^2."""
    pass


print(risk_shares([0.5, 0.3, 0.2], [0.18, 0.07, 0.14], [[1, 0.3, -0.2], [0.3, 1, 0.1], [-0.2, 0.1, 1]]))
