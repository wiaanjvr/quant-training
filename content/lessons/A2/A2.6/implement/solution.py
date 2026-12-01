import functools
import time

AUDIT_LOG = []    # one dict per call: {"function": name, "args": (...), "kwargs": {...}}
TIMINGS = []      # one tuple per call: (name, seconds)


def audited(func):
    """Decorator: record each call of func in AUDIT_LOG, then run it."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        AUDIT_LOG.append({"function": func.__name__, "args": args, "kwargs": kwargs})
        return func(*args, **kwargs)

    return wrapper


def timed(func):
    """Decorator: run func, then record (name, elapsed seconds) in TIMINGS, even if it raised."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            TIMINGS.append((func.__name__, time.perf_counter() - started))

    return wrapper


@timed
@audited
def position_value(shares, price):
    """Market value of a position, in the currency of `price`."""
    return shares * price


print(position_value(1_500, price=84.20))
print(position_value.__name__, AUDIT_LOG, TIMINGS)
