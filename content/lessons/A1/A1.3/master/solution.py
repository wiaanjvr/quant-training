def uncovered(holdings, coverage):
    """Alphabetical list of the tickers that are held but not on the coverage list."""
    return sorted(set(holdings) - set(coverage))


def coverage_share(holdings, coverage):
    """Share of the book's positions, by count, that are on the coverage list, as a decimal."""
    return len(set(holdings) & set(coverage)) / len(holdings)


def top_two(holdings):
    """Tickers of the two largest positions by market value, largest first, as a tuple."""
    ranked = sorted(holdings, key=holdings.get, reverse=True)
    return tuple(ranked[:2])


def breaches_limit(holdings, limit):
    """True if the weight of the largest position is strictly above the limit."""
    return max(holdings.values()) / sum(holdings.values()) > limit
