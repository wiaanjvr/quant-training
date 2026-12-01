# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.
import sys
import tracemalloc
from array import array

# --- 1. Names and objects ---------------------------------------------------------------
balanced = {"model": "Balanced", "holdings": ["HLX", "ORB", "VHG"]}
okafor = balanced            # a second name for the same dict
hartwell = dict(balanced)    # a new dict, but its "holdings" is still the same list

okafor["holdings"].append("KDR")    # Naledi adds KDR for the Okafors only

print("balanced:", balanced["holdings"])
print("hartwell:", hartwell["holdings"])
print("okafor is balanced:  ", okafor is balanced)
print("hartwell is balanced:", hartwell is balanced, "| same holdings list:", hartwell["holdings"] is balanced["holdings"])


# --- 2. When an object is freed ---------------------------------------------------------
class Snapshot:
    """A month-end snapshot that says so at the moment Python frees it."""

    def __init__(self, label):
        self.label = label

    def __del__(self):
        print("   freed:", self.label)


snapshot = Snapshot("month-end book")
backup = snapshot    # two references to one object
del snapshot         # removes a name; the object is still referred to by `backup`
print("after del snapshot, still reachable:", backup.label)


# --- 3. What objects cost ---------------------------------------------------------------
class Bar:
    """One one-minute price bar."""

    def __init__(self, ticker, minute, close):
        self.ticker = ticker
        self.minute = minute
        self.close = close


def peak_bytes(build):
    """Peak bytes Python allocated while build() ran, measured with tracemalloc."""
    tracemalloc.start()
    build()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak


COUNT = 50_000
closes = [100.0 + minute * 0.01 for minute in range(COUNT)]
with_floats = sys.getsizeof(closes) + sum(sys.getsizeof(close) for close in closes)
bars_peak = peak_bytes(lambda: [Bar("HLX", minute, 100.0 + minute * 0.01) for minute in range(COUNT)])

print()
print(f"{COUNT:,} closing prices")
print(f"  sys.getsizeof(the list):    {sys.getsizeof(closes):>10,} bytes")
print(f"  the list plus its floats:   {with_floats:>10,} bytes")
print(f"  the same in array('d'):     {sys.getsizeof(array('d', closes)):>10,} bytes")
print(f"{COUNT:,} Bar objects in a list: {bars_peak:>10,} bytes, about {bars_peak / COUNT:.0f} per bar")
