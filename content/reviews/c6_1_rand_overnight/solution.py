def ewma_update(annual_vol, daily_return, lam=0.94):
    """Today's annualised EWMA volatility from yesterday's and today's daily return."""
    daily = annual_vol ** 2 / 252
    daily = lam * daily + (1 - lam) * daily_return ** 2
    return (252 * daily) ** 0.5


def ewma_path(annual_vol, daily_returns, lam=0.94):
    """The annualised EWMA volatility after each return in turn."""
    path = []
    for r in daily_returns:
        annual_vol = ewma_update(annual_vol, r, lam)
        path.append(annual_vol)
    return path
