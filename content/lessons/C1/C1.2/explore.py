from datetime import date, timedelta

# Trade dates are ISO text in the firm's systems. A date object knows its weekday and can do arithmetic.
trade_date = "2026-11-19"
day = date.fromisoformat(trade_date)
print(trade_date, "is weekday", day.weekday(), "(Monday is 0, Sunday is 6)")
print("one calendar day later:", (day + timedelta(days=1)).isoformat())

# Elmstead Biosciences (ELB), USD: the quote at the open of each business day, as (bid, ask).
quotes = {
    "2026-11-16": (55.60, 55.70),
    "2026-11-17": (55.10, 55.20),
    "2026-11-18": (54.20, 54.30),
    "2026-11-19": (53.95, 54.05),
    "2026-11-20": (54.40, 54.50),
    "2026-11-23": (47.80, 47.95),
    "2026-11-24": (48.60, 48.75),
    "2026-11-25": (49.10, 49.25),
    "2026-11-26": (50.30, 50.45),
    "2026-11-27": (50.90, 51.05),
}

# A sell stop is triggered when the bid falls to the stop price or below, and then sells at that bid.
stop_price = 46.00
fill = None
for day_text in sorted(quotes):
    bid, ask = quotes[day_text]
    if fill is None and bid <= stop_price:
        fill = (day_text, bid)
print("sell stop at", stop_price, "->", fill)
