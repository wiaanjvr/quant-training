# Explore: two kinds of slow, and three ways to run the same work.
# Nothing here is graded. Run it once before changing anything and read the timings.
import multiprocessing
import os
import random
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

clients = ["OKA", "MAR", "VAL", "HAR", "SOL", "DUB", "LAU", "RAM"]
seeds = [11, 12, 13, 14]


def fetch_value(client_id):
    """I/O-bound: wait on the custodian (simulated), then return the client's market value."""
    time.sleep(0.05)
    return 250_000.0 * (clients.index(client_id) + 1)


def simulate(seed):
    """CPU-bound: the worst of 400,000 simulated daily returns, and the process that computed it."""
    rng = random.Random(seed)
    worst = 0.0
    for _ in range(400_000):
        worst = min(worst, rng.gauss(0.0, 0.01))
    return {"seed": seed, "worst_day": worst, "pid": os.getpid()}


def timed(label, work):
    """Call work(), print how long it took, and return (result, seconds)."""
    start = time.perf_counter()
    result = work()
    seconds = time.perf_counter() - start
    print(f"  {label:<24}{seconds:6.2f} s")
    return result, seconds


def on_threads(function, items, workers):
    """Run function(item) for every item on a pool of threads; results come back in the order of items."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(function, items))


print("Waiting on the custodian (I/O-bound)")
values, io_sequential = timed("one call at a time", lambda: [fetch_value(client) for client in clients])

print("Simulating (CPU-bound)")
results, cpu_sequential = timed("one seed at a time", lambda: [simulate(seed) for seed in seeds])
results, cpu_threaded = timed("four threads", lambda: on_threads(simulate, seeds, 4))
print("  process ids used:", sorted({result["pid"] for result in results}), "and this program is", os.getpid())


class Ledger:
    """A running total that is not safe to share between threads."""

    def __init__(self):
        self.total = 0

    def add(self, amount):
        current = self.total              # read
        time.sleep(0.0001)                # any wait (a log line, a file, the network) lets another thread in
        self.total = current + amount     # write, using a value that may already be out of date


ledger = Ledger()
for _ in range(200):
    ledger.add(1)
print("Ledger after 200 deposits of 1, one at a time:", ledger.total)
