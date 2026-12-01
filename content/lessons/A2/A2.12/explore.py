# Explore: five vendors, one event loop.
# Nothing here is graded. Run it once before changing anything and read the timings.
import asyncio
import time

DELAYS = {"prices": 0.10, "fx": 0.05, "fundamentals": 0.30, "estimates": 0.08, "news": 0.12}


async def fetch(vendor):
    """Wait for one vendor's reply (simulated: the sandbox has no network), then return what arrived."""
    await asyncio.sleep(DELAYS[vendor])
    return f"{vendor} ok"


async def one_after_another():
    """The morning pull as it runs today: each vendor is awaited before the next is asked."""
    replies = []
    for vendor in DELAYS:
        replies.append(await fetch(vendor))
    return replies


started = time.perf_counter()
replies = asyncio.run(one_after_another())
sequential_seconds = time.perf_counter() - started

print(replies)
print(f"one after another: {sequential_seconds:.2f} s   (the five delays add up to {sum(DELAYS.values()):.2f} s)")
