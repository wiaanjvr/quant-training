from contextlib import contextmanager


@contextmanager
def shocked(prices, shocks):
    """Context manager: apply `shocks` (ticker -> return as a decimal) to `prices` in place for one block.

    Yields `prices` itself. On every way out the dict holds exactly what it held on entry.
    Raises KeyError, changing nothing, if a shocked ticker has no price.
    """
    for ticker in shocks:
        if ticker not in prices:
            raise KeyError(ticker)
    saved = dict(prices)
    try:
        for ticker, shock in shocks.items():
            prices[ticker] = prices[ticker] * (1 + shock)
        yield prices
    finally:
        prices.clear()
        prices.update(saved)        # the same dict object, with its original contents


class tolerating:
    """Context manager: record and swallow one kind of error; let every other kind through.

    Named in lower case, like `contextlib.suppress`, because it is used like a function.
    """

    def __init__(self, error_type, failures, label):
        self.error_type = error_type
        self.failures = failures
        self.label = label

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None and issubclass(exc_type, self.error_type):
            self.failures.append((self.label, exc_type.__name__))
            return True             # swallowed: execution resumes after the block
        return False                # no error, or not ours to hide


def run_stress(prices, positions, scenarios):
    """Value `positions` (ticker -> shares) under each (name, shocks) scenario.

    Returns (values, failures): values maps a scenario name to the book's value in the currency of the
    prices; failures lists (name, "KeyError") for scenarios that named a ticker without a price.
    """
    values = {}
    failures = []
    for name, shocks in scenarios:
        # tolerating is entered first, so it also sees a KeyError raised by entering shocked.
        with tolerating(KeyError, failures, name), shocked(prices, shocks) as book:
            values[name] = sum(shares * book[ticker] for ticker, shares in positions.items())
    return values, failures
