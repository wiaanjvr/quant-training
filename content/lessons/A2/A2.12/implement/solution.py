import asyncio
import time
from contextlib import contextmanager


@contextmanager
def stopwatch(timings, name):
    """Store the seconds the with-block took in timings[name]. Records even if the block raises."""
    started = time.perf_counter()
    try:
        yield
    finally:
        timings[name] = time.perf_counter() - started


async def pull_all(sources):
    """Ask every source at once.

    Returns (data, errors, timings): what each vendor returned, the exception each failed vendor raised,
    and the seconds each vendor took. All three are dicts in the order of `sources`.
    """
    names = list(sources)
    taken = {}

    async def ask(name):
        # The stopwatch runs across the await: it measures this vendor's wait, not the whole pull.
        with stopwatch(taken, name):
            return await sources[name]()

    results = await asyncio.gather(*(ask(name) for name in names), return_exceptions=True)

    data = {}
    errors = {}
    for name, result in zip(names, results):
        if isinstance(result, Exception):
            errors[name] = result
        else:
            data[name] = result
    # `taken` filled up in the order the vendors finished. Report in the order they were asked.
    timings = {name: taken[name] for name in names}
    return data, errors, timings


def morning_pull(sources):
    """Run pull_all from ordinary, non-async code and return what it returns."""
    return asyncio.run(pull_all(sources))
