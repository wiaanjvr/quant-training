import functools


def formatted(spec):
    """Return a decorator: the decorated function returns format(result, spec), or "n/a" for None."""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            if result is None:
                return "n/a"
            return format(result, spec)

        return wrapper

    return decorator
