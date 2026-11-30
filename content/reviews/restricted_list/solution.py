def restricted_holdings(holdings, restricted):
    """Sorted list of the tickers that are both held and restricted."""
    return sorted(set(holdings) & set(restricted))


def uncovered_holdings(holdings, coverage):
    """Sorted list of the tickers that are held but not covered by Research."""
    return sorted(set(holdings) - set(coverage))
