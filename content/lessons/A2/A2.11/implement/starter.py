import threading
import time
from concurrent.futures import ThreadPoolExecutor


def load_positions(client_ids, fetch, max_workers=8):
    """Fetch every client's positions on a thread pool. Return (loaded, failed), two dicts."""
    ...


class ControlTotal:
    """A running total kept in a slow shared sheet, safe to add to from many threads at once."""

    def __init__(self, sheet):
        ...

    def add(self, amount):
        ...


# Scratch area: a simulated custodian and control sheet to try your code against.
def fetch_positions(client_id):
    """Pretend to wait on the custodian, which drops the call for one client."""
    time.sleep(0.05)
    if client_id == "VAL":
        raise ConnectionError("custodian dropped the call for VAL")
    return [{"ticker": "HLX", "quantity": 120}, {"ticker": "ORB", "quantity": 45}]


class Sheet:
    """Dev's control sheet on the shared drive: every read and every write takes a moment."""

    def __init__(self):
        self.value = 0.0

    def read(self):
        time.sleep(0.001)
        return self.value

    def write(self, value):
        time.sleep(0.001)
        self.value = value


started = time.perf_counter()
print(load_positions(["OKA", "MAR", "VAL", "HAR", "SOL", "DUB"], fetch_positions))
print(f"loaded in {time.perf_counter() - started:.2f} s")

# To test the control total under contention, add forty deposits from eight threads at once:
# sheet = Sheet()
# total = ControlTotal(sheet)
# with ThreadPoolExecutor(max_workers=8) as pool:
#     list(pool.map(total.add, [1_000.0] * 40))
# print(sheet.value)      # 40000.0 only if no deposit was lost
