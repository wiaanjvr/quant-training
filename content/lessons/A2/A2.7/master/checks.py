import csv
import tracemalloc
from itertools import islice

from qcheck import CheckFailed, check, expect

PRIMARY = "closes_primary.csv"
BACKUP = "closes_backup.csv"

LAZY = (
    "The monitor will be attached to a feed with no end. A stage that sorts, or that fills a list or a "
    "dict with the whole stream before yielding, has to see the last record first, and there is none."
)


def run(s, what, name, *args):
    """Call the player's function without copying its arguments: a stream cannot be copied."""
    if name == "CloseHistory" and not s.has(name):
        raise CheckFailed(
            "I could not find a class called `CloseHistory`. Check the spelling and that it is defined with "
            "`class` at the top level of your file."
        )
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def take(result, count, what):
    """The first `count` items of what the player's code gave back, as (date, value) tuples."""
    if result is None:
        raise CheckFailed(
            f"`{what}` gave None. A generator function needs a `yield`; an ordinary function needs a `return`."
        )
    try:
        iterator = iter(result)
    except TypeError:
        raise CheckFailed(f"`{what}` should give something a `for` loop can read, but it gave {result!r}.") from None
    try:
        items = list(islice(iterator, count))
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        advice = ""
        if isinstance(exc, RuntimeError) and "StopIteration" in str(exc):
            advice = (
                " Inside a generator, `next(feed)` on a feed that has run out raises StopIteration, and Python "
                "turns a StopIteration that escapes a generator into this RuntimeError. Ask with "
                "`next(feed, None)` and test for None."
            )
        raise CheckFailed(
            f"Reading from `{what}` raised {type(exc).__name__}: {exc}.{advice}", raised=type(exc).__name__
        ) from None
    pairs = []
    for item in items:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2,
            f"`{what}` should yield `(date, value)` pairs, but it yielded {item!r}.",
        )
        pairs.append((item[0], item[1]))
    return pairs


def must_be_iterator(result, what):
    if result is None:
        raise CheckFailed(
            f"`{what}` gave None. A generator function needs a `yield`; an ordinary function needs a `return`."
        )
    if isinstance(result, (list, tuple, dict, set)):
        raise CheckFailed(
            f"`{what}` gave back a {type(result).__name__} holding every result at once. It should give an "
            "iterator that produces each result when it is asked for."
        )
    try:
        single_pass = iter(result) is result
    except TypeError:
        single_pass = False
    expect.true(single_pass, f"`{what}` should give an iterator, such as a generator, but it gave {result!r}.")


def day(number):
    """An ISO date for day `number` of an invented calendar with 28-day months."""
    return f"{2000 + number // 336}-{1 + number // 28 % 12:02d}-{1 + number % 28:02d}"


class Feed:
    """An endless feed of (date, close) pairs that counts how many have been taken from it."""

    def __init__(self, close_for, step=1, limit=600):
        self.close_for = close_for
        self.step = step
        self.taken = 0
        self.limit = limit

    def __iter__(self):
        return self

    def __next__(self):
        if self.taken >= self.limit:
            raise CheckFailed(
                f"Your code took {self.limit} closes from a feed that never ends and was still asking for more "
                "before handing anything back. " + LAZY
            )
        number = self.taken * self.step
        self.taken += 1
        return day(number), self.close_for(number)


def read_pairs(path):
    with open(path, newline="") as handle:
        return [(row["date"], float(row["close"])) for row in csv.DictReader(handle)]


def reference_merge(primary, backup):
    merged = dict(backup)
    merged.update(dict(primary))
    return sorted(merged.items())


def reference_drawdowns(pairs):
    peak = None
    result = []
    for date, close in pairs:
        if peak is None or close > peak:
            peak = close
        result.append((date, close / peak - 1))
    return result


def expect_pairs(actual, expected, what, tol=1e-12):
    expect.equal([date for date, _ in actual], [date for date, _ in expected], what=f"the dates from {what}")
    for (date, value), (_, wanted) in zip(actual, expected):
        expect.close(value, wanted, tol=tol, what=f"the value for {date} from {what}")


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


SERIES = [
    ("2020-03-02", 100.0),
    ("2020-03-03", 120.0),
    ("2020-03-04", 90.0),
    ("2020-03-05", 108.0),
    ("2020-03-06", 150.0),
    ("2020-03-09", 75.0),
]


@check("CloseHistory yields (date, close) pairs from the file", concept="py.iterators")
def history_reads(s):
    what = 'CloseHistory("closes_primary.csv")'
    history = run(s, what, "CloseHistory", PRIMARY)
    pairs = take(history, 100_000, what)
    expected = read_pairs(PRIMARY)
    expect.equal(len(pairs), len(expected), what=f"the number of pairs in {what}")
    expect.equal(pairs[:3], [("2015-01-02", 84.2), ("2015-01-05", 84.39), ("2015-01-06", 85.17)], what=f"the first three pairs of {what}")
    expect.is_type(pairs[0][1], float, what="a close")
    expect.equal(pairs[-1], expected[-1], what=f"the last pair of {what}")


@check(
    "CloseHistory can be read again, and by two loops at once",
    concept="py.iterators",
    feedback="An iterable hands out a new iterator every time `iter()` is called on it, which is what a "
    "`for` loop does. An object whose `__iter__` returns itself, or that opens its file once and keeps the "
    "position, is an iterator: one loop uses it up, and two loops share one position.",
)
def history_reiterable(s):
    what = 'CloseHistory("closes_backup.csv")'
    history = run(s, what, "CloseHistory", BACKUP)
    first = take(history, 100_000, what)
    second = take(history, 100_000, what)
    expect.true(len(first) > 0, f"Looping over `{what}` gave nothing.")
    expect.true(
        len(second) == len(first),
        f"The first loop over `{what}` gave {len(first):,} pairs and the second gave {len(second):,}. "
        "Every loop must start again from the top of the file.",
    )
    expect.true(second == first, "The second loop gave different pairs from the first.")
    try:
        one = iter(history)
        early = [next(one), next(one)]
        two = iter(history)
        restart = next(two)
        third = next(one)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Two loops over `{what}` at once raised {type(exc).__name__}: {exc}") from None
    expect.true(one is not two, f"`iter()` on `{what}` gave the same iterator twice.")
    expect.equal(tuple(restart), first[0], what="the first pair seen by a second loop started part-way through the first")
    expect.equal(tuple(early[1]), first[1], what="the second pair seen by the first loop")
    expect.equal(tuple(third), first[2], what="the third pair seen by the first loop, after the second loop started")


@check("merge_closes fills the primary's gaps from the backup, and prefers the primary", concept="py.lazy_pipelines")
def merges(s):
    primary = [("2020-03-10", 100.0), ("2020-03-11", 98.0), ("2020-03-16", 90.0)]
    backup = [("2020-03-10", 100.05), ("2020-03-12", 95.0), ("2020-03-13", 93.0), ("2020-03-16", 90.1), ("2020-03-17", 88.0)]
    what = "merge_closes(primary, backup)"
    merged = take(run(s, what, "merge_closes", list(primary), list(backup)), 50, what)
    expect.equal(
        merged,
        [
            ("2020-03-10", 100.0),
            ("2020-03-11", 98.0),
            ("2020-03-12", 95.0),
            ("2020-03-13", 93.0),
            ("2020-03-16", 90.0),
            ("2020-03-17", 88.0),
        ],
        what=what,
    )


@check(
    "merge_closes carries on when one feed ends before the other",
    category="edge",
    concept="py.iterators",
    feedback="`next(iterator)` raises StopIteration when a feed runs out, and `next(iterator, None)` "
    "returns None instead. When one feed is finished the other still has pairs to give: the merge ends "
    "only when both have.",
)
def merge_uneven(s):
    pairs = [("2020-03-10", 100.0), ("2020-03-11", 98.0), ("2020-03-12", 95.0)]
    expect.equal(take(run(s, "merge_closes(primary, [])", "merge_closes", list(pairs), []), 50, "merge_closes(primary, [])"), pairs, what="merge_closes(primary, [])")
    expect.equal(take(run(s, "merge_closes([], backup)", "merge_closes", [], list(pairs)), 50, "merge_closes([], backup)"), pairs, what="merge_closes([], backup)")
    expect.equal(take(run(s, "merge_closes([], [])", "merge_closes", [], []), 50, "merge_closes([], [])"), [], what="merge_closes([], [])")
    short = [("2020-03-11", 98.5)]
    what = "merge_closes(a_primary_with_one_day, backup)"
    expect.equal(
        take(run(s, what, "merge_closes", list(short), list(pairs)), 50, what),
        [("2020-03-10", 100.0), ("2020-03-11", 98.5), ("2020-03-12", 95.0)],
        what=what,
    )


@check("drawdowns measures each close against the highest close so far, and breaches filters them", category="numerical", concept="py.accumulators")
def drawdown_values(s):
    what = "drawdowns(closes_of_100_120_90_108_150_75)"
    found = take(run(s, what, "drawdowns", list(SERIES)), 50, what)
    expect_pairs(found, list(zip([date for date, _ in SERIES], [0.0, 0.0, -0.25, -0.10, 0.0, -0.5])), what)
    what = "breaches(closes_of_100_120_90_108_150_75, 0.20)"
    found = take(run(s, what, "breaches", list(SERIES), 0.20), 50, what)
    expect_pairs(found, [("2020-03-04", -0.25), ("2020-03-09", -0.5)], what)
    what = "breaches(closes_of_100_120_90_108_150_75, 0.05)"
    found = take(run(s, what, "breaches", list(SERIES), 0.05), 50, what)
    expect_pairs(found, [("2020-03-04", -0.25), ("2020-03-05", -0.10), ("2020-03-09", -0.5)], what)


@check(
    "Every stage works on a feed that never ends, reading no further than it must",
    category="edge",
    concept="py.lazy_pipelines",
)
def endless(s):
    # The primary has every second day; the backup has every day at a different price.
    primary = Feed(lambda number: 100.0 + number, step=2)
    backup = Feed(lambda number: 500.0 + number)
    what = "merge_closes(endless_primary, endless_backup)"
    merged = run(s, what, "merge_closes", primary, backup)
    must_be_iterator(merged, what)
    expect.true(
        primary.taken <= 1 and backup.taken <= 1,
        f"`{what}` took {primary.taken} closes from the primary and {backup.taken} from the backup before "
        "anybody asked for a result. " + LAZY,
    )
    first = take(merged, 6, what)
    expect_pairs(first, [(day(0), 100.0), (day(1), 501.0), (day(2), 102.0), (day(3), 503.0), (day(4), 104.0), (day(5), 505.0)], what)
    expect.true(
        primary.taken <= 5 and backup.taken <= 8,
        f"Six merged closes need four pairs from this primary and seven from this backup, counting one "
        f"unread pair from each. `{what}` took {primary.taken} and {backup.taken}. " + LAZY,
    )

    feed = Feed(lambda number: 100.0 if number % 2 == 0 else 70.0)
    what = "drawdowns(endless_feed)"
    stream = run(s, what, "drawdowns", feed)
    must_be_iterator(stream, what)
    expect.true(feed.taken <= 1, f"`{what}` took {feed.taken} closes before anybody asked for a drawdown. " + LAZY)
    expect_pairs(take(stream, 3, what), [(day(0), 0.0), (day(1), -0.30), (day(2), 0.0)], what)
    expect.true(feed.taken <= 4, f"Three drawdowns need three closes. `{what}` took {feed.taken}. " + LAZY)

    feed = Feed(lambda number: 100.0 if number % 2 == 0 else 70.0)
    what = "breaches(endless_feed, 0.20)"
    stream = run(s, what, "breaches", feed, 0.20)
    must_be_iterator(stream, what)
    expect_pairs(take(stream, 3, what), [(day(1), -0.30), (day(3), -0.30), (day(5), -0.30)], what)
    expect.true(feed.taken <= 7, f"The third breach is the sixth close of this feed. `{what}` took {feed.taken}. " + LAZY)


@check("The whole monitor reproduces HLX's merged history, worst drawdown and breaches", concept="py.lazy_pipelines")
def whole_history(s):
    merged = reference_merge(read_pairs(PRIMARY), read_pairs(BACKUP))
    falls = reference_drawdowns(merged)

    def pipeline():
        primary = run(s, "CloseHistory(...)", "CloseHistory", PRIMARY)
        backup = run(s, "CloseHistory(...)", "CloseHistory", BACKUP)
        return run(s, "merge_closes(primary_history, backup_history)", "merge_closes", primary, backup)

    what = "merge_closes(primary_history, backup_history)"
    found = take(pipeline(), 100_000, what)
    expect.equal(len(found), len(merged), what=f"the number of dates from {what}")
    expect.true(found == merged, f"`{what}` has the right number of dates, but some pairs differ from the two files merged by hand.")

    what = "drawdowns(merge_closes(primary_history, backup_history))"
    found = take(run(s, what, "drawdowns", pipeline()), 100_000, what)
    worst = min(found, key=lambda pair: pair[1])
    expect.equal(worst[0], "2020-03-18", what="the date of the worst drawdown")
    expect.close(worst[1], min(value for _, value in falls), tol=1e-12, what="the worst drawdown")

    what = "breaches(merge_closes(primary_history, backup_history), 0.20)"
    found = take(run(s, what, "breaches", pipeline(), 0.20), 100_000, what)
    expect.equal(len(found), sum(1 for _, value in falls if value <= -0.20), what=f"the number of days from {what}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.iterators",
    feedback="A hidden case merges feeds that are generators and can be read only once, two feeds with "
    "exactly the same dates, a backup that lies entirely before the primary and one entirely after it, "
    "and feeds where the two vendors disagree about a close. Every date must come out once, in order, "
    "with the primary's close wherever the primary has that date, without calling `len`, indexing or "
    "reading either feed twice.",
)
def merge_awkward(s):
    def stream(pairs):
        return (pair for pair in pairs)

    primary = [("2021-01-04", 10.0), ("2021-01-05", 11.0), ("2021-01-06", 12.0)]
    backup = [("2021-01-04", 10.5), ("2021-01-05", 11.5), ("2021-01-06", 12.5)]
    found = take(run(s, "merge_closes(...)", "merge_closes", stream(primary), stream(backup)), 50, "merge_closes(...)")
    expect.equal(found, primary, what="the merged closes")

    early = [("2020-12-29", 8.0), ("2020-12-30", 9.0)]
    found = take(run(s, "merge_closes(...)", "merge_closes", stream(primary), stream(early)), 50, "merge_closes(...)")
    expect.equal(found, early + primary, what="the merged closes")
    late = [("2021-01-07", 13.0), ("2021-01-08", 14.0)]
    found = take(run(s, "merge_closes(...)", "merge_closes", stream(primary), stream(late)), 50, "merge_closes(...)")
    expect.equal(found, primary + late, what="the merged closes")

    gappy = [("2021-01-05", 11.0), ("2021-01-08", 14.0)]
    full = [("2021-01-04", 10.5), ("2021-01-05", 11.5), ("2021-01-06", 12.5), ("2021-01-07", 13.5), ("2021-01-08", 14.5), ("2021-01-11", 15.5)]
    found = take(run(s, "merge_closes(...)", "merge_closes", stream(gappy), stream(full)), 50, "merge_closes(...)")
    expect.equal(
        found,
        [("2021-01-04", 10.5), ("2021-01-05", 11.0), ("2021-01-06", 12.5), ("2021-01-07", 13.5), ("2021-01-08", 14.0), ("2021-01-11", 15.5)],
        what="the merged closes",
    )


@check(
    "Hidden check",
    hidden=True,
    category="efficiency",
    concept="py.generators",
    feedback="A hidden case loops twice over a history twenty times as long as the files in your "
    "workspace, runs it through `drawdowns`, and measures peak memory with `tracemalloc`. Re-iterable "
    "does not mean stored: an object that reads the file into a list, in `__init__` or on the first loop, "
    "holds the whole history. It should remember only how to start again.",
)
def history_memory(s):
    with open("closes_long.csv", "w", newline="") as handle:
        handle.write("date,close\n")
        for number in range(50_000):
            handle.write(f"{1900 + number // 336}-{1 + number // 28 % 12:02d}-{1 + number % 28:02d},{100 + number % 37 + number / 1000:.2f}\n")
    counts = []

    def task():
        history = s.fn("CloseHistory")("closes_long.csv")
        counts.append(sum(1 for _ in history))
        counts.append(sum(1 for _ in s.fn("drawdowns")(history)))

    try:
        peak = peak_kb(task)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(counts, [50_000, 50_000], what="the counts")
    expect.true(peak < 400, f"peak memory was {peak:,.0f} KB")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.accumulators",
    feedback="A hidden case measures drawdowns on an empty feed, on a single close, on closes that only "
    "rise, on a close that returns exactly to the previous high, and on a generator. The first close is "
    "its own peak, so its drawdown is 0.0; an empty feed yields nothing and raises nothing; and a new "
    "high resets the measure for everything after it.",
)
def drawdown_edges(s):
    expect.equal(take(run(s, "drawdowns(...)", "drawdowns", []), 5, "drawdowns(...)"), [], what="the drawdowns")
    expect.equal(take(run(s, "breaches(...)", "breaches", iter([]), 0.1), 5, "breaches(...)"), [], what="the breaches")
    expect_pairs(take(run(s, "drawdowns(...)", "drawdowns", [("2021-01-04", 42.0)]), 5, "drawdowns(...)"), [("2021-01-04", 0.0)], "drawdowns(...)")
    rising = [("2021-01-04", 10.0), ("2021-01-05", 10.0), ("2021-01-06", 12.5), ("2021-01-07", 40.0)]
    expect_pairs(take(run(s, "drawdowns(...)", "drawdowns", (pair for pair in rising)), 9, "drawdowns(...)"), [(date, 0.0) for date, _ in rising], "drawdowns(...)")
    expect.equal(take(run(s, "breaches(...)", "breaches", (pair for pair in rising), 0.01), 9, "breaches(...)"), [], what="the breaches")
    path = [("2021-01-04", 80.0), ("2021-01-05", 60.0), ("2021-01-06", 80.0), ("2021-01-07", 100.0), ("2021-01-08", 80.0), ("2021-01-11", 50.0)]
    expect_pairs(
        take(run(s, "drawdowns(...)", "drawdowns", (pair for pair in path)), 9, "drawdowns(...)"),
        list(zip([date for date, _ in path], [0.0, -0.25, 0.0, 0.0, -0.2, -0.5])),
        "drawdowns(...)",
    )
    expect_pairs(
        take(run(s, "breaches(...)", "breaches", (pair for pair in path), 0.22), 9, "breaches(...)"),
        [("2021-01-05", -0.25), ("2021-01-11", -0.5)],
        "breaches(...)",
    )
