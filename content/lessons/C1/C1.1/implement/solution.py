# Pellow Instruments (PLW), GBP, four closes as printed. The shares split 2 for 1 from 15 June 2026.
closes = {
    "2026-06-11": 30.39,
    "2026-06-12": 30.21,
    "2026-06-15": 15.16,
    "2026-06-16": 14.73,
}


def split_adjusted(closes, ex_date, ratio):
    """Return a new dict of closes in today's shares: closes before ex_date divided by ratio."""
    return {day: (close / ratio if day < ex_date else close) for day, close in closes.items()}


def total_return(closes, dividends, start, end):
    """Total return from the close on start to the close on end, dividends reinvested on their ex-dates."""
    days = [day for day in sorted(closes) if start <= day <= end]
    growth = 1.0
    for yesterday, today in zip(days, days[1:]):
        growth *= (closes[today] + dividends.get(today, 0.0)) / closes[yesterday]
    return growth - 1


adjusted = split_adjusted(closes, "2026-06-15", 2)
print(adjusted)
print(total_return(adjusted, {}, "2026-06-11", "2026-06-16"))
