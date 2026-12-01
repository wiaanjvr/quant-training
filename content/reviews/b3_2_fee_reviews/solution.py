RATES = {"HNW": 0.15, "UHNW": 0.40}
MIX = {"HNW": 0.7, "UHNW": 0.3}


def overall_rate(rates, mix):
    """Share of all clients who ask: the law of total probability over the segments."""
    if abs(sum(mix.values()) - 1) > 1e-9:
        raise ValueError("the segment shares must add up to 1")
    return sum(rates[s] * mix[s] for s in mix)


def share_of_requests(rates, mix, segment):
    """Of the clients who ask, the share in `segment`: P(segment and ask) / P(ask)."""
    return rates[segment] * mix[segment] / overall_rate(rates, mix)


print(f"Overall: {overall_rate(RATES, MIX):.3f}; from UHNW: {share_of_requests(RATES, MIX, 'UHNW'):.3f}")
