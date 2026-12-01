# Six closes (GBP, as printed) for four GBP-listed companies. Pellow (PLW) split 2 for 1 from 15 June.
closes = {
    "PLW": {"2026-06-10": 30.63, "2026-06-11": 30.39, "2026-06-12": 30.21, "2026-06-15": 15.16, "2026-06-16": 14.73, "2026-06-17": 14.69},
    "BWS": {"2026-06-10": 10.40, "2026-06-11": 10.47, "2026-06-12": 10.52, "2026-06-15": 10.31, "2026-06-16": 10.44, "2026-06-17": 10.58},
    "TRS": {"2026-06-10": 9.12, "2026-06-11": 9.05, "2026-06-12": 8.97, "2026-06-15": 8.90, "2026-06-16": 8.81, "2026-06-17": 8.86},
    "STC": {"2026-06-10": 10.95, "2026-06-11": 10.99, "2026-06-12": 10.90, "2026-06-15": 10.86, "2026-06-16": 10.93, "2026-06-17": 10.97},
}
# Shares in issue (millions) on the first date.
shares = {"PLW": 18.4, "BWS": 189.7923, "TRS": 165.1755, "STC": 312.4492}
# Splits inside the window: ticker -> (ex_date, new shares per old share).
splits = {"PLW": ("2026-06-15", 2)}


def cap_weights(prices, shares):
    """Weights by market capitalisation, from one date's prices and shares in issue."""
    caps = {ticker: prices[ticker] * shares[ticker] for ticker in prices}
    total = sum(caps.values())
    return {ticker: cap / total for ticker, cap in caps.items()}


def trading_days(closes):
    """The dates of the history, in order (every ticker has the same dates)."""
    first = next(iter(closes))
    return sorted(closes[first])


def price_weighted_index(closes, splits, base=100.0):
    """Price-weighted index level on each date, continuous across splits."""
    days = trading_days(closes)
    divisor = sum(closes[t][days[0]] for t in closes) / base
    levels = {days[0]: base}
    for yesterday, today in zip(days, days[1:]):
        splitting = {t: ratio for t, (ex_date, ratio) in splits.items() if ex_date == today}
        if splitting:
            before = sum(closes[t][yesterday] for t in closes)
            after = sum(closes[t][yesterday] / splitting.get(t, 1) for t in closes)
            divisor *= after / before
        levels[today] = sum(closes[t][today] for t in closes) / divisor
    return levels


def cap_weighted_index(closes, shares, splits, base=100.0):
    """Capitalisation-weighted index level on each date."""
    days = trading_days(closes)

    def shares_on(ticker, day):
        ex_date, ratio = splits.get(ticker, (None, 1))
        if ex_date is not None and days[0] < ex_date <= day:
            return shares[ticker] * ratio
        return shares[ticker]

    def total_cap(day):
        return sum(closes[t][day] * shares_on(t, day) for t in closes)

    start = total_cap(days[0])
    return {day: base * total_cap(day) / start for day in days}


print(price_weighted_index(closes, splits))
print(cap_weighted_index(closes, shares, splits))
