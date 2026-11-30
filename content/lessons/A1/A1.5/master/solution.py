def rank_by(holdings, measure, descending=True):
    """Return a new list of the holdings whose measure is meaningful, ordered by it (highest first by default).

    measure is a function of one holding that returns a number, or None when it is not meaningful.
    """
    meaningful = [holding for holding in holdings if measure(holding) is not None]
    return sorted(meaningful, key=measure, reverse=descending)


def max_drawdown_of(holding):
    """Return the maximum drawdown of holding["prices"] as a negative decimal (None with fewer than two prices)."""
    prices = holding["prices"]
    if len(prices) < 2:
        return None
    peak = prices[0]
    worst = 0.0
    for price in prices:
        if price > peak:
            peak = price
        drawdown = price / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


def ranking_lines(holdings, measure, top=5, descending=True):
    """Return report lines such as "1. ORB 31.0%" for the first `top` holdings ranked by measure."""
    ranked = rank_by(holdings, measure, descending)[:top]
    return [
        f"{position}. {holding['ticker']} {measure(holding):.1%}"
        for position, holding in enumerate(ranked, start=1)
    ]
