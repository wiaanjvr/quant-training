# Explore: change values, run, read the timing and the profile.
# Nothing here is graded.
import cProfile
import pstats
import time

SECURITIES = 1_500    # experiment 1 changes this to 3_000

# One (ticker, price) row per security, and two positions for every security.
prices = [(f"T{number:04d}", 20.0 + number % 90) for number in range(SECURITIES)]
positions = [(f"T{(number * 37) % SECURITIES:04d}", 100 + number % 50) for number in range(2 * SECURITIES)]


def find_price(ticker):
    """Read down the price list until the ticker turns up."""
    for listed, price in prices:
        if listed == ticker:
            return price
    raise KeyError(ticker)


def position_value(position):
    """Market value of one (ticker, quantity) position."""
    ticker, quantity = position
    return quantity * find_price(ticker)


def value_book():
    """Total market value of every position in the book."""
    return sum(position_value(position) for position in positions)


# A stopwatch: how long does one valuation take?
start = time.perf_counter()
slow_total = value_book()
slow_seconds = time.perf_counter() - start
print(f"{SECURITIES:,} securities, {len(positions):,} positions")
print(f"total {slow_total:,.2f} in {slow_seconds * 1000:.1f} ms")
print()

# A profiler: where did that time go? Sorted by each function's own time.
profiler = cProfile.Profile()
profiler.enable()
value_book()
profiler.disable()
pstats.Stats(profiler).sort_stats("tottime").print_stats(5)
