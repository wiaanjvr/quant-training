import functools
import time

AUDIT_LOG = []    # one dict per call: {"function": name, "args": (...), "kwargs": {...}}
TIMINGS = []      # one tuple per call: (name, seconds)


def audited(func):
    """Decorator: record each call of func in AUDIT_LOG, then run it."""
    ...


def timed(func):
    """Decorator: run func, then record (name, elapsed seconds) in TIMINGS, even if it raised."""
    ...


# Try your decorators here. Run executes this file; Submit assesses the decorators.
def position_value(shares, price):
    """Market value of a position, in the currency of `price`."""
    return shares * price


# When both decorators return a wrapper, put @timed and @audited above position_value and uncomment:
# print(position_value(1_500, price=84.20))
# print(position_value.__name__, AUDIT_LOG, TIMINGS)
