# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.
import functools
import time


def timed(func):
    """Decorator: print how long each call of func takes."""

    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} took {time.perf_counter() - started:.6f} s")
        return result

    return wrapper


@timed
def position_value(shares, price):
    """Market value of a position, in the currency of `price`."""
    return shares * price


print(position_value(1_500, 84.20))
print("Name:", position_value.__name__, "| Docstring:", position_value.__doc__)


def paths(steps, ups):
    """How many different up/down price paths have exactly `ups` up-moves in `steps` steps."""
    if ups == 0 or ups == steps:
        return 1
    # The last move was either up or down, so count the paths that lead to each case.
    return paths(steps - 1, ups - 1) + paths(steps - 1, ups)


started = time.perf_counter()
print("paths(26, 13) =", paths(26, 13), f"in {time.perf_counter() - started:.3f} s")


feed = {"FNM": 101.50, "SLP": 48.20}     # stands in for the vendor's live price feed


def latest_price(ticker):
    """The price the feed is quoting right now."""
    return feed[ticker]


print("FNM now:", latest_price("FNM"))
