import csv
import tracemalloc
from itertools import islice

from qcheck import CheckFailed, check, expect

SAMPLE = "ticks_sample.csv"
HEADER = "timestamp,ticker,price,size\n"

LAZY = (
    "A generator function hands over one value at each `yield` and then waits. Code that calls `list`, "
    "`readlines` or `sorted`, or that builds a list before returning it, does all of the work, and holds "
    "all of the data, before the caller has seen the first record."
)


def run(s, what, name, *args):
    """Call the player's function without copying its arguments: a stream cannot be copied."""
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def take(result, count, what):
    """The first `count` items of what the player's function gave back."""
    if result is None:
        raise CheckFailed(
            f"`{what}` gave None. A generator function needs a `yield`; an ordinary function needs a `return`."
        )
    try:
        iterator = iter(result)
    except TypeError:
        raise CheckFailed(f"`{what}` should give something a `for` loop can read, but it gave {result!r}.") from None
    try:
        return list(islice(iterator, count))
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Reading from `{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def must_be_lazy(result, what):
    if result is None:
        raise CheckFailed(
            f"`{what}` gave None. A generator function needs a `yield`; an ordinary function needs a `return`."
        )
    if isinstance(result, (list, tuple, dict, set)):
        raise CheckFailed(
            f"`{what}` gave back a {type(result).__name__} holding every record at once. It should give an "
            "iterator that produces each record when it is asked for."
        )
    try:
        single_pass = iter(result) is result
    except TypeError:
        single_pass = False
    expect.true(single_pass, f"`{what}` should give an iterator, such as a generator, but it gave {result!r}.")


class Feed:
    """A feed of ticks that never ends, and that counts how many have been taken from it."""

    TICKERS = ("ORB", "HLX", "VHG")

    def __init__(self, limit=3_000):
        self.taken = 0
        self.limit = limit

    def __iter__(self):
        return self

    def __next__(self):
        if self.taken >= self.limit:
            raise CheckFailed(
                f"Your code took {self.limit:,} ticks from a feed that never ends and was still asking for "
                "more. It is trying to read the whole stream before handing anything back."
            )
        self.taken += 1
        number = self.taken
        return {
            "timestamp": f"2015-01-02T09:{30 + number // 60 % 30:02d}:{number % 60:02d}",
            "ticker": self.TICKERS[number % 3],
            "price": 80.0 + number % 7,
            "size": 100,
        }


def tick(ticker, price, size, second=0):
    return {"timestamp": f"2015-01-02T09:30:{second:02d}", "ticker": ticker, "price": price, "size": size}


def write_file(name, rows):
    with open(name, "w", newline="") as handle:
        handle.write(HEADER)
        for row in rows:
            handle.write(row + "\n")
    return name


def peak_kb(task):
    """Peak memory allocated while task() runs, in kilobytes."""
    already = tracemalloc.is_tracing()
    if not already:
        tracemalloc.start()
    tracemalloc.reset_peak()
    before = tracemalloc.get_traced_memory()[0]
    try:
        task()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        if not already:
            tracemalloc.stop()
    return (peak - before) / 1024


@check("read_ticks yields one parsed dict per trade", concept="py.generators")
def parses(s):
    what = 'read_ticks("ticks_sample.csv")'
    first = take(run(s, what, "read_ticks", SAMPLE), 2, what)
    expect.equal(len(first), 2, what=f"the number of ticks taken from {what}")
    expect.equal(
        first[0],
        {"timestamp": "2015-01-02T09:30:06", "ticker": "VHG", "price": 23.12, "size": 50},
        what=f"the first tick of {what}",
    )
    expect.is_type(first[0]["price"], float, what="the price of a tick")
    expect.is_type(first[0]["size"], int, what="the size of a tick")
    expect.equal(first[1]["timestamp"], "2015-01-02T09:30:29", what="the timestamp of the second tick")
    everything = take(run(s, what, "read_ticks", SAMPLE), 10_000, what)
    expect.equal(len(everything), 4500, what=f"the number of ticks in {what}")


@check(
    "read_ticks reads only as far as it has been asked",
    category="edge",
    concept="py.generators",
    feedback="The file in this check has a damaged line well below the first three trades. Asking for three "
    "ticks must not touch it. " + LAZY,
)
def reads_on_demand(s):
    rows = [
        "2015-01-02T09:30:01,HLX,84.00,100",
        "2015-01-02T09:30:02,ORB,51.00,200",
        "2015-01-02T09:30:03,HLX,84.10,300",
        "2015-01-02T09:30:04,VHG,n/a,100",
        "2015-01-02T09:30:05,HLX,84.20,100",
    ]
    path = write_file("damaged_later.csv", rows)
    what = 'read_ticks("damaged_later.csv")'
    result = run(s, what, "read_ticks", path)
    must_be_lazy(result, what)
    first = take(result, 3, what)
    expect.equal(
        [item["timestamp"][-2:] for item in first], ["01", "02", "03"], what=f"the seconds of the first three ticks of {what}"
    )


@check("only_ticker keeps one company's ticks, in order", concept="py.generators")
def filters(s):
    ticks = [
        tick("HLX", 84.0, 100, 1),
        tick("ORB", 51.0, 200, 2),
        tick("HLX", 84.1, 300, 3),
        tick("VHG", 23.1, 50, 4),
        tick("HLX", 83.9, 100, 5),
    ]
    what = 'only_ticker(ticks, "HLX")'
    kept = take(run(s, what, "only_ticker", list(ticks), "HLX"), 100, what)
    expect.equal(kept, [ticks[0], ticks[2], ticks[4]], what=f"the ticks from {what}")


@check(
    "only_ticker does no work until asked, and copes with a feed that never ends",
    category="edge",
    concept="py.lazy_pipelines",
    feedback=LAZY,
)
def filter_is_lazy(s):
    feed = Feed()
    what = 'only_ticker(endless_feed, "HLX")'
    result = run(s, what, "only_ticker", feed, "HLX")
    expect.true(
        feed.taken == 0,
        f"`{what}` took {feed.taken:,} ticks from the feed before anybody asked for one. Calling it should "
        "only set the filter up.",
    )
    must_be_lazy(result, what)
    kept = take(result, 3, what)
    expect.equal([item["ticker"] for item in kept], ["HLX", "HLX", "HLX"], what=f"the tickers from {what}")
    expect.true(
        feed.taken <= 12,
        f"Three HLX ticks were available within the first nine ticks of the feed, but `{what}` took "
        f"{feed.taken:,} to produce them.",
    )


@check(
    "first_ticks returns a list and takes no more than it was asked for",
    concept="py.iterators",
    feedback="A stream has one reading position, shared by everyone who holds it. A tick taken and not "
    "returned is lost to whoever reads next. `itertools.islice` stops asking the moment it has enough.",
)
def peeks(s):
    feed = Feed()
    what = "first_ticks(endless_feed, 5)"
    top = run(s, what, "first_ticks", feed, 5)
    expect.true(top is not None, f"`{what}` gave None. A function with no `return` statement returns None.")
    expect.true(
        isinstance(top, list),
        f"`{what}` should give a list, but it gave {type(top).__name__}. A lazy object has taken nothing from "
        "the feed yet. Dev wants the ticks themselves, so collect them with `list(...)`.",
    )
    expect.equal(len(top), 5, what=f"len({what})")
    expect.true(
        feed.taken == 5,
        f"`{what}` took {feed.taken} ticks from the feed in order to return 5. The rest of the feed has now "
        "lost what was taken and not returned.",
    )
    short = [tick("HLX", 84.0, 100, 1), tick("HLX", 84.1, 100, 2), tick("HLX", 84.2, 100, 3)]
    what = "first_ticks(a_stream_of_three_ticks, 10)"
    top = run(s, what, "first_ticks", iter(short), 10)
    expect.equal(top, short, what=what)


@check(
    "vwap weights each price by its size",
    category="numerical",
    concept="py.accumulators",
    feedback="100 shares at 10.00 and 300 shares at 20.00 is 7,000.00 paid for 400 shares: 17.50 a share. "
    "The plain average of the two prices, 15.00, ignores how many shares traded at each.",
)
def weighted(s):
    ticks = [tick("HLX", 10.0, 100, 1), tick("HLX", 20.0, 300, 2)]
    what = "vwap([100 shares at 10.0, 300 shares at 20.0])"
    expect.close(run(s, what, "vwap", ticks), 17.5, what=what)


@check("vwap of no trades is None", category="edge", concept="py.accumulators")
def nothing_traded(s):
    result = run(s, "vwap([])", "vwap", [])
    expect.true(result is None, f"`vwap([])` should give None, because no shares traded, but it gave {result!r}.")


@check(
    "vwap reads a stream once, so the three functions connect into one pipeline",
    concept="py.lazy_pipelines",
    feedback="The pipeline is `vwap(only_ticker(read_ticks(path), ticker))`. Each stage reads the stage "
    "before it, once, and nothing in it can go back for a second look.",
)
def pipeline(s):
    ticks = [tick("HLX", 10.0, 100, 1), tick("HLX", 20.0, 300, 2)]
    from_list = run(s, "vwap(a_list_of_two_ticks)", "vwap", list(ticks))
    try:
        from_stream = s.fn("vwap")(item for item in ticks)
    except Exception as exc:  # noqa: BLE001
        from_stream = exc
    if from_list == 17.5 and from_stream != 17.5:
        outcome = (
            f"raised {type(from_stream).__name__}" if isinstance(from_stream, Exception) else f"gave {from_stream!r}"
        )
        raise CheckFailed(
            f"`vwap` gives 17.5 for a list of two ticks, but for a generator of the same two ticks it {outcome}. "
            "A generator can be read once: a second loop over it finds nothing. Carry both totals through "
            "a single loop."
        )
    if isinstance(from_stream, Exception):
        raise CheckFailed(f"`vwap(a_generator_of_two_ticks)` raised {type(from_stream).__name__}: {from_stream}")
    expect.close(from_stream, 17.5, what="vwap(a_generator_of_two_ticks)")

    traded_value, shares = 0.0, 0
    with open(SAMPLE, newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] == "HLX":
                traded_value += float(row["price"]) * int(row["size"])
                shares += int(row["size"])
    what = 'vwap(only_ticker(read_ticks("ticks_sample.csv"), "HLX"))'
    stream = run(s, what, "only_ticker", run(s, what, "read_ticks", SAMPLE), "HLX")
    expect.close(run(s, what, "vwap", stream), traded_value / shares, tol=1e-9, what=what)


@check(
    "A file nine times the size of the sample needs no more memory",
    category="efficiency",
    concept="py.lazy_pipelines",
)
def flat_memory(s):
    rows = (
        f"2015-01-{2 + number // 4000:02d}T{9 + number % 4000 // 600:02d}:{number % 600 // 10:02d}:{number % 10:02d},"
        f"{('HLX', 'ORB', 'VHG')[number % 3]},{80 + number % 11 + 0.25:.2f},{100 + number % 5 * 50}"
        for number in range(40_000)
    )
    path = write_file("ticks_long.csv", rows)
    answer = []

    def task():
        stream = s.fn("only_ticker")(s.fn("read_ticks")(path), "HLX")
        answer.append(s.fn("vwap")(stream))

    try:
        peak = peak_kb(task)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"The pipeline raised {type(exc).__name__} on the long file: {exc}", raised=type(exc).__name__
        ) from None
    expect.true(answer and answer[0] is not None, "The pipeline gave no answer on the long file.")
    expect.true(
        peak < 400,
        f"`tracemalloc` measured a peak of {peak:,.0f} KB while the pipeline ran over a 40,000-line file. "
        "Reading one record at a time needs under 50 KB whatever the length of the file. Something is "
        "holding the whole file, or every record, in memory. " + LAZY,
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.iterators",
    feedback="A hidden case uses a file with a header and no trades, a ticker that never appears, a stream "
    "in which every trade has size zero, and streams that are generators instead of lists. An empty stream "
    "is still a stream: looping over it does nothing, and nothing should assume there is a first item.",
)
def empty_and_absent(s):
    path = write_file("header_only.csv", [])
    expect.equal(take(run(s, "read_ticks(...)", "read_ticks", path), 5, "read_ticks(...)"), [], what="the ticks")
    expect.true(run(s, "vwap(...)", "vwap", run(s, "read_ticks(...)", "read_ticks", path)) is None, "not None")
    ticks = [tick("HLX", 84.0, 100, 1), tick("ORB", 51.0, 200, 2)]
    absent = run(s, "only_ticker(...)", "only_ticker", (item for item in ticks), "KDR")
    expect.equal(take(absent, 5, "only_ticker(...)"), [], what="the ticks")
    expect.true(run(s, "vwap(...)", "vwap", run(s, "only_ticker(...)", "only_ticker", iter(ticks), "KDR")) is None, "not None")
    zero = [tick("HLX", 84.0, 0, 1), tick("HLX", 85.0, 0, 2)]
    expect.true(run(s, "vwap(...)", "vwap", iter(zero)) is None, "not None")
    expect.equal(run(s, "first_ticks(...)", "first_ticks", iter(ticks), 0), [], what="the list")
    mixed = [tick("HLX", 50.0, 1500, 1), tick("ORB", 999.0, 5000, 2), tick("HLX", 60.0, 500, 3)]
    stream = run(s, "only_ticker(...)", "only_ticker", iter(mixed), "HLX")
    expect.close(run(s, "vwap(...)", "vwap", stream), 52.5, what="the average price")
