import asyncio
import time
from contextlib import contextmanager


def stopwatch(timings, name):
    """Context manager: store the seconds the with-block took in timings[name], even if it raises."""
    ...


async def pull_all(sources):
    """Ask every source at once. Return (data, errors, timings), three dicts in the order of sources."""
    ...


def morning_pull(sources):
    """Run pull_all from ordinary, non-async code and return what it returns."""
    ...


# Scratch area: five simulated vendors. The sandbox has no network, so their latency is asyncio.sleep.
def vendor(name, delay, broken=False):
    """Build an async function that behaves like one vendor's service."""

    async def ask():
        await asyncio.sleep(delay)
        if broken:
            raise ConnectionError(f"{name} is not answering")
        return f"{name}: 250 rows"

    return ask


sources = {
    "prices": vendor("prices", 0.10),
    "fx": vendor("fx", 0.05, broken=True),
    "fundamentals": vendor("fundamentals", 0.30),
    "estimates": vendor("estimates", 0.08),
    "news": vendor("news", 0.12),
}

started = time.perf_counter()
print(morning_pull(sources))
print(f"pulled in {time.perf_counter() - started:.2f} s")
