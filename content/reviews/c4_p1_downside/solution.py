import math
import statistics


def sharpe_and_sortino(excess, periods_per_year):
    """The firm's Sharpe and Sortino ratios from a list of excess returns."""
    average = sum(excess) / len(excess)
    downside = math.sqrt(sum(min(e, 0.0) ** 2 for e in excess) / len(excess))
    scale = math.sqrt(periods_per_year)
    return {"sharpe": average / statistics.stdev(excess) * scale, "sortino": average / downside * scale}
