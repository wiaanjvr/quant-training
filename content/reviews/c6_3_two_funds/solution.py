from scipy import stats


def two_fund_var(values, volatilities, correlation, confidence, horizon):
    """Parametric (normal, zero-mean) VaR in money of a two-fund portfolio over `horizon` business days."""
    a = values[0] * volatilities[0] / 252 ** 0.5
    b = values[1] * volatilities[1] / 252 ** 0.5
    sd = (a * a + b * b + 2 * correlation * a * b) ** 0.5
    return float(stats.norm.ppf(confidence) * sd * horizon ** 0.5)
