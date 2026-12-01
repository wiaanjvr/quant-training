from datetime import date, timedelta

buys = [("Farrington Family", "2026-05-06"), ("Ashworth Family", "2026-05-07"), ("Whitcombe Family", "2026-05-08")]


def on_register(trade_date, record_date, cycle):
    """True if a purchase agreed on trade_date settles on or before record_date."""
    current = date.fromisoformat(trade_date)
    counted = 0
    while counted < cycle:
        current += timedelta(days=1)
        if current.weekday() < 5:
            counted += 1
    return current.isoformat() <= record_date


def entitled(buys, record_date, cycle):
    """The clients in buys whose purchases are on the register at the record date."""
    return [client for client, trade_date in buys if on_register(trade_date, record_date, cycle)]


print(entitled(buys, "2026-05-08", 1))
