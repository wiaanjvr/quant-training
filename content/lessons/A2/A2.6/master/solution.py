import functools
import time


def metered(ledger, remember=False):
    """Return a decorator that records every call of a function in `ledger`.

    Each entry is {"function", "args", "kwargs", "source", "seconds"}, where source is "vendor"
    (the body ran), "memory" (a remembered answer was served) or "failed" (the call raised).
    With remember=True, repeats of a successful call are served from memory.
    """

    def decorator(func):
        # The memory is created here, once per decorated function, so no two functions share it.
        fetch = func
        if remember:
            fetch = functools.lru_cache(maxsize=None)(func)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            hits_before = 0
            if remember:
                hits_before = fetch.cache_info().hits
            source = "failed"
            started = time.perf_counter()
            try:
                result = fetch(*args, **kwargs)
                source = "vendor"
                if remember and fetch.cache_info().hits > hits_before:
                    source = "memory"
                return result
            finally:
                ledger.append(
                    {
                        "function": func.__name__,
                        "args": args,
                        "kwargs": kwargs,
                        "source": source,
                        "seconds": time.perf_counter() - started,
                    }
                )

        return wrapper

    return decorator


def billable(ledger):
    """Return a dict of function name -> number of ledger entries the vendor charges for."""
    counts = {}
    for entry in ledger:
        name = entry["function"]
        if name not in counts:
            counts[name] = 0
        if entry["source"] == "vendor":
            counts[name] += 1
    return counts
