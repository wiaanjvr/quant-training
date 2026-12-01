import numpy as np


def annualise_quarterly(returns):
    """Compound annual return and annualised volatility (ddof=1) from quarterly simple returns.

    Raises ValueError for a record shorter than four quarters, which the firm does not annualise.
    """
    r = np.asarray(returns, dtype=float)
    if len(r) < 4:
        raise ValueError("fewer than four quarters: a record shorter than a year is not annualised")
    annual_return = np.prod(1 + r) ** (4 / len(r)) - 1
    annual_volatility = r.std(ddof=1) * np.sqrt(4)
    return float(annual_return), float(annual_volatility)


statement = [0.021, 0.018, -0.034, 0.026, 0.012, 0.019, -0.008, 0.024, 0.015, 0.011]
print(annualise_quarterly(statement))
