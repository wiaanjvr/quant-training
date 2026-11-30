def size_bucket(market_cap):
    """Size bucket for a market capitalisation in millions: "large", "mid" or "small"."""
    if market_cap >= 10_000:
        return "large"
    elif market_cap >= 2_000:
        return "mid"
    else:
        return "small"


def price_to_earnings(price, earnings_per_share):
    """Price-to-earnings ratio, or None when earnings per share are zero or negative."""
    if earnings_per_share <= 0:
        return None
    return price / earnings_per_share


def count_passing(pe_ratios, max_pe):
    """How many ratios in the list are meaningful (not None) and at most max_pe."""
    count = 0
    for pe in pe_ratios:
        if pe is None:
            continue
        if pe <= max_pe:
            count += 1
    return count
