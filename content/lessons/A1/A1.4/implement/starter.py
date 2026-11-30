def size_bucket(market_cap):
    """Size bucket for a market capitalisation in millions: "large", "mid" or "small"."""
    # Replace the line below with your rule.
    return "small"


def price_to_earnings(price, earnings_per_share):
    """Price-to-earnings ratio, or None when earnings per share are zero or negative."""
    return 0.0


def count_passing(pe_ratios, max_pe):
    """How many ratios in the list are meaningful (not None) and at most max_pe."""
    count = 0
    # Loop over pe_ratios here.
    return count


# Try your functions here. Run executes this file; Submit assesses the functions.
print(size_bucket(6_500), price_to_earnings(84.0, 7.0), count_passing([12.0, None, 31.5], 20.0))
