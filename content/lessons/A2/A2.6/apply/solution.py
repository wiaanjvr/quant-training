import functools


def precondition(check, message):
    """Return a decorator that refuses a call unless check(*args, **kwargs) is true.

    A refused call raises ValueError naming the function and `message`; the function does not run.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not check(*args, **kwargs):
                raise ValueError(f"{func.__name__}: {message}")
            return func(*args, **kwargs)

        return wrapper

    return decorator


def postcondition(check, message):
    """Return a decorator that raises ValueError unless check(result) is true, else returns the result."""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            if not check(result):
                raise ValueError(f"{func.__name__}: {message}")
            return result

        return wrapper

    return decorator


@precondition(lambda weight, price, portfolio_value: 0 <= weight <= 1, "weight must be a decimal between 0 and 1")
@precondition(lambda weight, price, portfolio_value: price > 0, "price must be positive")
@postcondition(lambda shares: shares >= 0, "an order cannot be negative")
def target_shares(weight, price, portfolio_value):
    """Whole shares that make a position `weight` (a decimal) of the portfolio."""
    return int(weight * portfolio_value / price)


print(target_shares(0.05, 84.20, 2_400_000.0))
