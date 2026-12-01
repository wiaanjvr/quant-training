import cProfile
import pstats
import time


def find_price(ticker, prices):
    """Price of a ticker, found by reading down the vendor's price list."""
    for listed, price in prices:
        if listed == ticker:
            return price
    raise KeyError(ticker)


def value_book_slow(positions, prices):
    """Total market value per client, as the nightly job computes it today. Leave this as it is."""
    totals = {}
    for client, ticker, quantity in positions:
        value = quantity * find_price(ticker, prices)
        totals[client] = totals.get(client, 0.0) + value
    return totals


def best_of(function, *args, repeat=5):
    """Shortest wall-clock time, in seconds, of `repeat` calls to function(*args)."""
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        function(*args)
        elapsed = time.perf_counter() - start
        if elapsed < best:
            best = elapsed
    return best


def hot_spots(function, *args, top=3):
    """The `top` functions by own time when function(*args) runs under cProfile: [(name, seconds), ...]."""
    profiler = cProfile.Profile()
    profiler.enable()
    try:
        function(*args)
    finally:
        profiler.disable()
    profiles = pstats.Stats(profiler).get_stats_profile().func_profiles
    ranked = sorted(profiles.items(), key=lambda item: item[1].tottime, reverse=True)
    return [(name, profile.tottime) for name, profile in ranked[:top]]


def value_book(positions, prices):
    """The same totals as value_book_slow, without reading down the price list for every position."""
    price_of = dict(prices)    # one pass, then every lookup costs the same
    totals = {}
    for client, ticker, quantity in positions:
        totals[client] = totals.get(client, 0.0) + quantity * price_of[ticker]
    return totals


# Scratch area: a small night to measure with.
prices = [(f"T{number:04d}", 20.0 + number % 90) for number in range(1_500)]
positions = [
    (f"Client {number % 300:03d}", f"T{(number * 37) % 1_500:04d}", 100.0 + number % 50) for number in range(3_000)
]

print("before:", hot_spots(value_book_slow, positions, prices))
print("after: ", hot_spots(value_book, positions, prices))
print("same totals:", value_book(positions, prices) == value_book_slow(positions, prices))
slow_seconds = best_of(value_book_slow, positions, prices, repeat=3)
fast_seconds = best_of(value_book, positions, prices)
print(f"{slow_seconds * 1000:.1f} ms -> {fast_seconds * 1000:.2f} ms: {slow_seconds / fast_seconds:.0f} times faster on this book")
