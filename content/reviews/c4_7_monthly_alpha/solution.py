import numpy as np


def jensen(fund, market, bills):
    """Jensen's alpha (annual) and beta from monthly excess returns, beside the raw-return intercept."""
    fund, market, bills = (np.asarray(v, dtype=float) for v in (fund, market, bills))
    beta, intercept = np.polyfit(market - bills, fund - bills, 1)
    raw_intercept = np.polyfit(market, fund, 1)[1]
    return {"alpha": 12 * intercept, "beta": beta, "raw_intercept": 12 * raw_intercept}
