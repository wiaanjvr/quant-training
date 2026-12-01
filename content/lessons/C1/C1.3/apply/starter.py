import csv
import math

HOLDING = 39_700  # the Nakamura Family Trust's Kestrel Capital shares
DAILY_VOL = 0.022  # Ingrid's figure for Kestrel: standard deviation of daily returns, decimal


# Paste walk_book from your Implement here.


def load_book(path):
    """(bids, asks): lists of (price, quantity), bids highest price first, asks lowest first."""
    pass


def average_daily_volume(path, ticker, end, days=20):
    """Mean daily volume of ticker over the last `days` trading days up to and including end."""
    pass


def sale_estimate(bids, asks, quantity, adv, daily_vol, coefficient=1.0, max_participation=0.2):
    """The visible book's fill, the square-root model's cost and the days needed at a participation cap."""
    pass


book = load_book("kestrel_book.csv")
adv = average_daily_volume("prices.csv", "KSC", "2026-10-30")
print(book, adv)
# Once both work:
# bids, asks = book
# print(sale_estimate(bids, asks, HOLDING, adv, DAILY_VOL))
