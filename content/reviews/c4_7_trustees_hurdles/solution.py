def hurdles(betas, risk_free, erp):
    """The CAPM required return for each ticker: the security market line at its beta."""
    return {ticker: risk_free + beta * erp for ticker, beta in betas.items()}


def excess_over_hurdle(forecasts, betas, risk_free, erp):
    """How far each forecast sits above (positive) or below (negative) the security market line."""
    required = hurdles(betas, risk_free, erp)
    return {ticker: forecasts[ticker] - required[ticker] for ticker in betas}


BETAS = {"BWS": 1.37, "FLM": 0.76, "HBR": 1.03, "TRS": 1.61, "GLDX": -0.20}
FORECASTS = {"BWS": 0.121, "FLM": 0.087, "HBR": 0.092, "TRS": 0.118, "GLDX": 0.035}
print(hurdles(BETAS, 0.041, 0.055))
print(excess_over_hurdle(FORECASTS, BETAS, 0.041, 0.055))
