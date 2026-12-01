import csv
import math

HOLDING = 39_700  # the Nakamura Family Trust's Kestrel Capital shares
DAILY_VOL = 0.022  # Ingrid's figure for Kestrel: standard deviation of daily returns, decimal


def walk_book(levels, quantity):
    """(filled, volume-weighted average price) of a market order walking levels, best first."""
    filled = 0
    value = 0.0
    for price, available in levels:
        if filled == quantity:
            break
        take = min(available, quantity - filled)
        filled += take
        value += take * price
    if filled == 0:
        return 0, None
    return filled, value / filled


def load_book(path):
    """(bids, asks): lists of (price, quantity), bids highest price first, asks lowest first."""
    bids, asks = [], []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            level = (float(row["price"]), int(row["quantity"]))
            if row["side"] == "BID":
                bids.append(level)
            else:
                asks.append(level)
    by_price = lambda level: level[0]
    return sorted(bids, key=by_price, reverse=True), sorted(asks, key=by_price)


def average_daily_volume(path, ticker, end, days=20):
    """Mean daily volume of ticker over the last `days` trading days up to and including end."""
    with open(path, newline="", encoding="utf-8") as handle:
        volumes = [int(row["volume"]) for row in csv.DictReader(handle)
                   if row["ticker"] == ticker and row["date"] <= end]
    window = volumes[-days:]
    return sum(window) / len(window)


def sale_estimate(bids, asks, quantity, adv, daily_vol, coefficient=1.0, max_participation=0.2):
    """The visible book's fill, the square-root model's cost and the days needed at a participation cap."""
    mid = (bids[0][0] + asks[0][0]) / 2
    filled, average = walk_book(bids, quantity)
    participation = quantity / adv
    model_cost_bps = coefficient * daily_vol * math.sqrt(participation) * 10_000
    return {
        "mid": mid,
        "book_filled": filled,
        "book_average": average,
        "book_shortfall_bps": (mid - average) / mid * 10_000,
        "participation": participation,
        "model_cost_bps": model_cost_bps,
        "model_proceeds": quantity * mid * (1 - model_cost_bps / 10_000),
        "days_needed": math.ceil(quantity / (max_participation * adv)),
    }


bids, asks = load_book("kestrel_book.csv")
adv = average_daily_volume("prices.csv", "KSC", "2026-10-30")
estimate = sale_estimate(bids, asks, HOLDING, adv, DAILY_VOL)
for key, value in estimate.items():
    print(f"{key:>20}: {value:,.2f}")
