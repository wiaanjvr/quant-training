def screen(companies, min_market_cap, max_pe):
    """Apply Research's screen: {"passed": [tickers], "rejected": {ticker: reason}}.

    Market caps are in millions. A company with zero, negative, None or absent
    earnings per share has no meaningful P/E.
    """
    passed = []
    rejected = {}
    for company in companies:
        ticker = company["ticker"]
        eps = company.get("eps")
        if company["market_cap"] < min_market_cap:
            rejected[ticker] = "too small"
        elif eps is None or eps <= 0:
            rejected[ticker] = "no meaningful P/E"
        elif company["price"] / eps > max_pe:
            rejected[ticker] = "too expensive"
        else:
            passed.append(ticker)
    return {"passed": passed, "rejected": rejected}


def longest_underwater(prices):
    """Length of the longest run of consecutive prices below the highest price reached before them."""
    if len(prices) == 0:
        return 0
    peak = prices[0]
    current_run = 0
    longest_run = 0
    for price in prices:
        if price < peak:
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
        else:
            peak = price
            current_run = 0
    return longest_run


def years_to_recover(drawdown, annual_return):
    """Whole years of growth at annual_return needed to regain the peak after a drawdown (None if never)."""
    value = 1 + drawdown
    if value >= 1:
        return 0
    if annual_return <= 0 or value <= 0:
        return None  # not growing, or nothing left to grow: the loop below would never end
    years = 0
    while value < 1:
        value = value * (1 + annual_return)
        years += 1
    return years
