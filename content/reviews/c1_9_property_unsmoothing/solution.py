import statistics

reported = [0.011, 0.012, 0.008, 0.004, 0.006, 0.010, 0.014, 0.013]


def unsmooth(reported, alpha, previous):
    """(true, vol_reported, vol_true): unsmoothed returns and both annualised volatilities."""
    pairs = zip(reported, [previous] + reported[:-1])
    true = [(r - (1 - alpha) * p) / alpha for r, p in pairs]
    return true, statistics.stdev(reported) * 2, statistics.stdev(true) * 2


print(unsmooth(reported, 0.3, 0.010))
