from scipy import stats


def p_at_least(k, rate):
    """P(k or more failures in a week), Poisson with mean `rate`."""
    return float(stats.poisson(rate).sf(k - 1))


def plan_for(rate, risk):
    """Smallest k with P(more than k failures) at most `risk`: the (1 - risk) quantile."""
    k = 0
    while stats.poisson(rate).sf(k) > risk:
        k += 1
    return k


print(f"{p_at_least(4, 1.8):.3f}; plan for {plan_for(1.8, 0.05)}")
