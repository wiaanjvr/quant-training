import time

from qcheck import CheckFailed, check, expect

OWN_TIME = (
    "`tottime` is the time spent in a function's own lines; `cumtime` also counts everything it called, so "
    "the outermost function always has the largest. Rank by `tottime` to find where the work is done."
)
MINIMUM = (
    "Other activity on the machine can only make a run slower, so the fastest of several runs is the best "
    "estimate of what the code costs. Keep the smallest time, not the first, the last, the mean or the total."
)


# ---- the reference: the nightly job's core, exactly as it appears in the starter -----------------------


def reference_find_price(ticker, prices):
    for listed, price in prices:
        if listed == ticker:
            return price
    raise KeyError(ticker)


def reference_slow(positions, prices):
    totals = {}
    for client, ticker, quantity in positions:
        value = quantity * reference_find_price(ticker, prices)
        totals[client] = totals.get(client, 0.0) + value
    return totals


def night(position_count, security_count):
    """A deterministic book: positions spread over 300 clients, one price row per security."""
    prices = [(f"T{number:04d}", 20.0 + (number * 7) % 90 + 0.25) for number in range(security_count)]
    positions = [
        (f"Client {(number * 13) % 300:03d}", f"T{(number * 37) % security_count:04d}", 100.0 + number % 50)
        for number in range(position_count)
    ]
    return positions, prices


def fastest(function, *args, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


def run_reference(reference, args):
    """What the reference returns, and the faster of two timed runs of it, in seconds."""
    best = float("inf")
    result = None
    for _ in range(2):
        start = time.perf_counter()
        result = reference(*args)
        best = min(best, time.perf_counter() - start)
    return result, best


def time_player(function, args, slow, needed):
    """Best time of the player's function, in seconds. One that is nowhere near the required factor is
    timed once only, so that a slow submission gets its message and not a timeout."""
    fast = fastest(function, *args, repeat=1)
    if slow / max(fast, 1e-9) >= needed / 4:
        fast = min(fast, fastest(function, *args, repeat=4))
    return max(fast, 1e-9)


def same_totals(actual, expected, what):
    expect.is_type(actual, dict, what=what)
    expect.equal(sorted(actual), sorted(expected), what=f"sorted({what})")
    for client, total in expected.items():
        expect.close(actual[client], total, rel=1e-9, tol=1e-6, what=f'{what}["{client}"]')


# ---- workloads for the profiling checks ----------------------------------------------------------------


def scan_prices(count):
    total = 0
    for number in range(count):
        total += number % 7
    return total


def convert_currency(count):
    total = 0.0
    for number in range(count):
        total += number * 0.79
    return total


def tidy_up():
    return sorted([3, 1, 2])


def run_night():
    """Does almost nothing itself: nearly all of its cumulative time is spent in the two functions it calls."""
    for _ in range(40):
        tidy_up()
    return scan_prices(1_200_000) + convert_currency(300_000)


# ---- checks ---------------------------------------------------------------------------------------------


@check("best_of returns the fastest run, in seconds", concept="py.profiling", feedback=MINIMUM)
def best_is_minimum(s):
    delays = [0.08, 0.004, 0.004, 0.004, 0.08]
    calls = []

    def uneven():
        time.sleep(delays[len(calls) % len(delays)])
        calls.append(1)

    result = s.call("best_of", uneven)
    expect.is_type(result, float, what="best_of(function)")
    expect.true(
        0.0035 <= result < 0.03,
        "The function was given five runs: two that took about 80 ms and three that took about 4 ms. "
        f"`best_of(function)` returned {result:.4f} seconds; the fastest run was about 0.004.",
    )


@check("best_of calls the function exactly `repeat` times, with the arguments it was given", concept="py.profiling")
def best_counts_calls(s):
    seen = []

    def record(first, second):
        seen.append((first, second))

    result = s.call("best_of", record, "HLX", 104.25)
    expect.equal(len(seen), 5, what="the number of calls made by best_of(function, \"HLX\", 104.25)")
    expect.true(
        all(call == ("HLX", 104.25) for call in seen),
        f"`best_of(function, \"HLX\", 104.25)` should call `function(\"HLX\", 104.25)`, but it called it with {seen[0]!r}.",
    )
    expect.true(isinstance(result, float) and result >= 0.0, f"`best_of` should return a time in seconds, but it returned {result!r}.")
    seen.clear()
    s.call("best_of", record, "ORB", 41.5, repeat=2)
    expect.equal(len(seen), 2, what="the number of calls made by best_of(function, \"ORB\", 41.5, repeat=2)")


@check("hot_spots ranks functions by their own time, not by cumulative time", concept="py.profiling", feedback=OWN_TIME)
def hot_spots_own_time(s):
    result = s.call("hot_spots", run_night, top=2)
    expect.is_type(result, list, what="hot_spots(run_night, top=2)")
    expect.equal(len(result), 2, what="len(hot_spots(run_night, top=2))")
    for pair in result:
        expect.true(
            isinstance(pair, (tuple, list)) and len(pair) == 2 and isinstance(pair[0], str),
            f"`hot_spots` should return `(function_name, own_seconds)` pairs, but one item is {pair!r}.",
        )
    names = [pair[0] for pair in result]
    expect.true(
        names[0] != "run_night",
        "`hot_spots(run_night, top=2)` put `run_night` first. It has the largest cumulative time, because it "
        "calls everything, and almost no time of its own.",
    )
    expect.equal(names, ["scan_prices", "convert_currency"], what="the names in hot_spots(run_night, top=2)")


@check("hot_spots returns at most `top` (name, seconds) pairs, largest first", category="edge", concept="py.profiling")
def hot_spots_shape(s):
    result = s.call("hot_spots", run_night)
    expect.is_type(result, list, what="hot_spots(run_night)")
    expect.true(1 <= len(result) <= 3, f"`hot_spots(run_night)` should return at most 3 pairs by default, but it returned {len(result)}.")
    seconds = []
    for pair in result:
        expect.true(
            isinstance(pair, (tuple, list)) and len(pair) == 2 and isinstance(pair[1], (int, float)),
            f"`hot_spots` should return `(function_name, own_seconds)` pairs, but one item is {pair!r}.",
        )
        seconds.append(pair[1])
    expect.true(
        seconds == sorted(seconds, reverse=True) and seconds[0] > 0,
        f"The own times in `hot_spots(run_night)` should run from largest to smallest, but they are {seconds}.",
    )
    single = s.call("hot_spots", scan_prices, 200_000, top=1)
    expect.equal(len(single), 1, what="len(hot_spots(scan_prices, 200_000, top=1))")
    expect.equal(single[0][0], "scan_prices", what="hot_spots(scan_prices, 200_000, top=1)[0][0]")


@check("value_book: a small book worked by hand", concept="py.optimisation")
def value_small(s):
    prices = [("HLX", 104.25), ("ORB", 41.50), ("VHG", 12.00)]
    positions = [("Okafor", "HLX", 1_200.0), ("Hartwell", "VHG", 2_000.0), ("Okafor", "ORB", 800.0), ("Hartwell", "HLX", 300.0)]
    result = s.call("value_book", positions, prices)
    same_totals(result, {"Okafor": 158_300.0, "Hartwell": 55_275.0}, "value_book(positions, prices)")


@check("value_book agrees with value_book_slow on a 400-position book", category="numerical", concept="py.optimisation")
def value_matches_slow(s):
    positions, prices = night(400, 250)
    same_totals(s.call("value_book", positions, prices), reference_slow(positions, prices), "value_book(positions, prices)")


@check(
    "value_book: an empty book is an empty dict, and a ticker with no price is still a KeyError",
    category="edge",
    concept="py.dicts",
    feedback="The slow version raises `KeyError` when a position's ticker is missing from the price list. "
    "A dict lookup with square brackets does the same; `.get` with a default would value the position at "
    "nothing and tell nobody.",
)
def value_edges(s):
    expect.equal(s.call("value_book", [], [("HLX", 104.25)]), {}, what='value_book([], [("HLX", 104.25)])')
    function = s.fn("value_book")
    try:
        result = function([("Okafor", "HLX", 10.0), ("Okafor", "TMS", 5.0)], [("HLX", 104.25)])
    except KeyError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"A position in TMS, which has no price, should raise KeyError, but `value_book` raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(f"A position in TMS, which has no price, should raise KeyError, but `value_book` returned {result!r}.")


@check("value_book leaves the positions and the prices as it found them", category="quality", concept="py.optimisation")
def value_no_mutation(s):
    positions, prices = night(60, 40)
    s.expect_no_mutation("value_book", positions, prices)


@check(
    "value_book is at least 10 times faster than value_book_slow on 4,000 positions and 2,000 prices",
    category="efficiency",
    concept="py.complexity",
    feedback="Reading down a list costs time in proportion to its length, and the slow version does it once "
    "for every position. Build a dict from the price list once, before the loop; a dict finds a price "
    "without scanning. Building it inside the loop would be slower than the scan it replaces.",
)
def value_is_faster(s):
    positions, prices = night(4_000, 2_000)
    expected, slow = run_reference(reference_slow, (positions, prices))
    same_totals(s.call("value_book", positions, prices), expected, "value_book(positions, prices)")
    fast = time_player(s.fn("value_book"), (positions, prices), slow, needed=10)
    ratio = slow / fast
    expect.true(
        ratio >= 10,
        f"On 4,000 positions and 2,000 prices `value_book` took {fast * 1000:.1f} ms against {slow * 1000:.1f} ms "
        f"for `value_book_slow`, which makes it {ratio:.1f} times as fast. The specification asks for at "
        "least 10 times.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.optimisation",
    feedback="A hidden case uses a book in which one client holds the same ticker several times, quantities "
    "are fractional, and the price list is in no particular order. The totals must match the slow version "
    "exactly as a client would see them, and an unpriced ticker anywhere in the book is still an error.",
)
def awkward_book(s):
    prices = [("VHG", 12.0), ("KDR", 310.0), ("HLX", 104.25), ("ORB", 41.5)]
    positions = [
        ("Adeyemi", "KDR", 0.5),
        ("Adeyemi", "KDR", 149.5),
        ("Okafor", "ORB", 800.25),
        ("Adeyemi", "HLX", 12.0),
        ("Okafor", "ORB", 0.75),
    ]
    same_totals(s.call("value_book", positions, prices), reference_slow(positions, prices), "the totals")
    function = s.fn("value_book")
    try:
        function(positions + [("Mbeki", "TMS", 1.0)], prices)
    except KeyError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
    raise CheckFailed("an unpriced position did not raise KeyError")
