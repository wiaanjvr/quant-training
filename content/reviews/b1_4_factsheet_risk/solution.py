import numpy as np


def portfolio_volatility(weights, vols, corr):
    """Annual volatility of a portfolio from its weights, the funds' volatilities and their correlations."""
    w, vols, corr = np.asarray(weights, dtype=float), np.asarray(vols, dtype=float), np.asarray(corr, dtype=float)
    if not np.allclose(np.diag(corr), 1.0, rtol=0, atol=1e-9):
        raise ValueError("a correlation matrix has ones on its diagonal")
    Sigma = corr * np.outer(vols, vols)       # D C D
    return float(np.sqrt(w @ Sigma @ w))


corr = np.array([[1.0, -0.2, 0.1], [-0.2, 1.0, 0.3], [0.1, 0.3, 1.0]])
print(round(portfolio_volatility([0.5, 0.3, 0.2], [0.16, 0.07, 0.15], corr), 4))
