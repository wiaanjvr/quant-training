import csv
import tracemalloc
from itertools import islice

from qcheck import CheckFailed, check, expect

PATHS = ["ticks_2015_10.csv", "ticks_2015_11.csv", "ticks_2015_12.csv"]
HEADER = "timestamp,ticker,price,size\n"

LAZY = (
    "A lazy stage yields each result as soon as it can and keeps nothing it has finished with. A stage "
    "that fills a list or a dict with the whole stream before yielding has to see the last tick first, "
    "and a live feed has no last tick."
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
            f"`{what}` gave back a {type(result).__name__} holding every result at once. It should give an "
            "iterator that produces each result when it is asked for."
        )
    try:
        single_pass = iter(result) is result
    except TypeError:
        single_pass = False
    expect.true(single_pass, f"`{what}` should give an iterator, such as a generator, but it gave {result!r}.")


def tick(date, clock, price, size):
    return {"timestamp": f"{date}T{clock}", "ticker": "HLX", "price": price, "size": size}


class DayFeed:
    """An endless feed of one company's ticks, four a day, that counts how many have been taken."""

    def __init__(self, limit=2_000):
        self.taken = 0
        self.limit = limit

    def __iter__(self):
        return self

    def __next__(self):
        if self.taken >= self.limit:
            raise CheckFailed(
                f"Your code took {self.limit:,} ticks from a feed that never ends and was still asking for "
                "more before handing anything back."
            )
        day, slot = divmod(self.taken, 4)
        self.taken += 1
        date = f"{2016 + day // 336}-{1 + day // 28 % 12:02d}-{1 + day % 28:02d}"
        price = 100.0 + day + (0.0, 2.0, -1.0, 1.0)[slot]
        return tick(date, f"{10 + slot}:00:00", price, 100 * (slot + 1))


def day_bar(day):
    """The bar DayFeed produces on its day number `day` (from 0)."""
    date = f"{2016 + day // 336}-{1 + day // 28 % 12:02d}-{1 + day % 28:02d}"
    return {
        "date": date,
        "open": 100.0 + day,
        "high": 102.0 + day,
        "low": 99.0 + day,
        "close": 101.0 + day,
        "volume": 1000,
    }


def as_pairs(items, what):
    pairs = []
    for item in items:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2,
            f"`{what}` should yield `(date, return)` pairs, but it yielded {item!r}.",
        )
        pairs.append((item[0], item[1]))
    return pairs


def reference_bars(paths, ticker):
    """Daily bars computed the plain way, for comparison."""
    days = {}
    for path in paths:
        with open(path, newline="") as handle:
            for row in csv.DictReader(handle):
                if row["ticker"] == ticker:
                    days.setdefault(row["timestamp"][:10], []).append((float(row["price"]), int(row["size"])))
    bars = []
    for date in sorted(days):
        prices = [price for price, _ in days[date]]
        bars.append(
            {
                "date": date,
                "open": prices[0],
                "high": max(prices),
                "low": min(prices),
                "close": prices[-1],
                "volume": sum(size for _, size in days[date]),
            }
        )
    return bars


def hlx_only(s, paths):
    from vh.ticks import only_ticker  # the support package in the workspace

    return only_ticker(run(s, "all_ticks(paths)", "all_ticks", paths), "HLX")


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


@check("all_ticks joins the files into one stream, in order", concept="py.lazy_pipelines")
def joins_files(s):
    what = "all_ticks(the three monthly files)"
    ticks = take(run(s, what, "all_ticks", list(PATHS)), 20_000, what)
    expect.equal(len(ticks), 7800, what=f"the number of ticks in {what}")
    expect.equal(
        ticks[0],
        {"timestamp": "2015-10-01T09:30:11", "ticker": "ORB", "price": 47.45, "size": 300},
        what=f"the first tick of {what}",
    )
    expect.equal(ticks[2640]["timestamp"][:10], "2015-11-02", what="the date of the first tick after the October file")
    expect.equal(ticks[-1]["timestamp"][:10], "2015-12-31", what=f"the date of the last tick of {what}")


@check(
    "all_ticks does not open a file before the stream reaches it",
    category="edge",
    concept="py.generators",
    feedback="The second file in this check does not exist yet, and the check asks only for the first "
    "three ticks of the first. A generator function runs none of its body until its first value is "
    "requested, so `read_ticks(path)` for a later file costs nothing until the stream arrives there. "
    "Opening or loading every file up front pays for all 120 before the first tick appears.",
)
def opens_late(s):
    what = 'all_ticks(["ticks_2015_10.csv", "not_delivered_yet.csv"])'
    result = run(s, what, "all_ticks", ["ticks_2015_10.csv", "not_delivered_yet.csv"])
    must_be_lazy(result, what)
    first = take(result, 3, what)
    expect.equal([item["ticker"] for item in first], ["ORB", "VHG", "ORB"], what=f"the first three tickers of {what}")


@check("daily_bars builds open, high, low, close and volume for each day", concept="py.lazy_pipelines")
def builds_bars(s):
    ticks = [
        tick("2015-10-01", "09:31:00", 84.0, 100),
        tick("2015-10-01", "11:02:10", 84.6, 300),
        tick("2015-10-01", "13:45:30", 83.9, 200),
        tick("2015-10-01", "15:59:58", 84.2, 100),
        tick("2015-10-02", "09:30:05", 84.5, 500),
        tick("2015-10-02", "15:58:40", 85.1, 250),
    ]
    what = "daily_bars(six_ticks_over_two_days)"
    bars = take(run(s, what, "daily_bars", list(ticks)), 10, what)
    expect.equal(len(bars), 2, what=f"the number of bars from {what}")
    expect.equal(
        bars[0],
        {"date": "2015-10-01", "open": 84.0, "high": 84.6, "low": 83.9, "close": 84.2, "volume": 700},
        what="the bar for 2015-10-01",
    )
    expect.equal(
        bars[1],
        {"date": "2015-10-02", "open": 84.5, "high": 85.1, "low": 84.5, "close": 85.1, "volume": 750},
        what="the bar for 2015-10-02",
    )


@check(
    "The last day of a stream gets its bar, and so does a day with a single trade",
    category="edge",
    concept="py.iterators",
    feedback="The end of the stream ends the last day as surely as the first tick of the next day would. "
    "`groupby` takes care of that. A hand-written loop that starts a new bar when the date changes must "
    "still hand over the bar it is building when the loop finishes.",
)
def last_day(s):
    ticks = [
        tick("2015-12-29", "10:00:00", 96.0, 100),
        tick("2015-12-29", "15:00:00", 97.5, 100),
        tick("2015-12-30", "12:00:00", 97.0, 400),
        tick("2015-12-31", "09:45:00", 96.5, 100),
        tick("2015-12-31", "15:30:00", 98.0, 200),
    ]
    what = "daily_bars(five_ticks_over_three_days)"
    bars = take(run(s, what, "daily_bars", iter(ticks)), 10, what)
    expect.equal([bar["date"] for bar in bars], ["2015-12-29", "2015-12-30", "2015-12-31"], what=f"the dates from {what}")
    expect.equal(
        bars[1],
        {"date": "2015-12-30", "open": 97.0, "high": 97.0, "low": 97.0, "close": 97.0, "volume": 400},
        what="the bar for a day with one trade",
    )
    expect.equal(bars[2]["close"], 98.0, what="the close of the last day")


@check(
    "daily_bars hands over each bar as soon as its day is complete",
    category="edge",
    concept="py.lazy_pipelines",
    feedback=LAZY,
)
def bars_are_lazy(s):
    feed = DayFeed()
    what = "daily_bars(endless_feed)"
    result = run(s, what, "daily_bars", feed)
    expect.true(
        feed.taken == 0,
        f"`{what}` took {feed.taken:,} ticks from the feed before anybody asked for a bar.",
    )
    must_be_lazy(result, what)
    first = take(result, 1, what)
    expect.equal([bar["date"] for bar in first], [day_bar(0)["date"]], what=f"the date of the first bar of {what}")
    expect.true(
        feed.taken <= 5,
        f"The feed has four ticks a day, so the first bar is complete when the fifth tick arrives. `{what}` "
        f"took {feed.taken:,} ticks before handing it over.",
    )
    more = take(result, 2, what)
    expect.equal(
        [bar["date"] for bar in more],
        [day_bar(1)["date"], day_bar(2)["date"]],
        what=f"the dates of the second and third bars of {what}",
    )
    expect.true(feed.taken <= 13, f"`{what}` took {feed.taken:,} ticks to produce three bars; thirteen are enough.")


@check(
    "daily_returns is the simple return of each close on the previous close",
    category="numerical",
    concept="py.lazy_pipelines",
    feedback="Each return compares a bar with the bar before it, so three bars give two returns, and the "
    "date attached to a return is the later of the two. The firm's convention is a decimal: 10% is 0.10.",
)
def returns_from_closes(s):
    bars = [
        {"date": "2015-10-01", "open": 99.0, "high": 101.0, "low": 98.0, "close": 100.0, "volume": 1000},
        {"date": "2015-10-02", "open": 100.0, "high": 111.0, "low": 100.0, "close": 110.0, "volume": 1500},
        {"date": "2015-10-05", "open": 110.0, "high": 110.0, "low": 97.0, "close": 99.0, "volume": 2500},
    ]
    what = "daily_returns(three_bars_closing_at_100_110_99)"
    pairs = as_pairs(take(run(s, what, "daily_returns", list(bars)), 10, what), what)
    expect.equal([date for date, _ in pairs], ["2015-10-02", "2015-10-05"], what=f"the dates from {what}")
    expect.close(pairs[0][1], 0.10, tol=1e-12, what="the return on 2015-10-02")
    expect.close(pairs[1][1], -0.10, tol=1e-12, what="the return on 2015-10-05")


@check(
    "daily_returns needs two bars to make a return, and does not read ahead",
    category="edge",
    concept="py.iterators",
    feedback="One bar has no previous close, so it yields no return, and no bars yield none. On an endless "
    "stream of bars, each return needs exactly one more bar than the last. " + LAZY,
)
def returns_edges(s):
    one = [{"date": "2015-10-01", "open": 99.0, "high": 101.0, "low": 98.0, "close": 100.0, "volume": 1000}]
    expect.equal(take(run(s, "daily_returns(one_bar)", "daily_returns", list(one)), 5, "daily_returns(one_bar)"), [], what="list(daily_returns(one_bar))")
    expect.equal(take(run(s, "daily_returns([])", "daily_returns", []), 5, "daily_returns([])"), [], what="list(daily_returns([]))")

    made = []

    def endless_bars():
        day = 0
        while True:
            if day >= 500:
                raise CheckFailed(
                    "Your code took 500 bars from a stream that never ends and was still asking for more."
                )
            made.append(day)
            yield day_bar(day)
            day += 1

    what = "daily_returns(endless_bars)"
    result = run(s, what, "daily_returns", endless_bars())
    must_be_lazy(result, what)
    pairs = as_pairs(take(result, 2, what), what)
    expect.equal(len(pairs), 2, what=f"the number of returns taken from {what}")
    expect.true(len(made) <= 4, f"Two returns need three bars. `{what}` took {len(made)}.")


@check("The connected pipeline reproduces HLX's bars and returns from the three files", concept="py.lazy_pipelines")
def connected(s):
    expected = reference_bars(PATHS, "HLX")
    what = 'daily_bars(only_ticker(all_ticks(paths), "HLX"))'
    bars = take(run(s, what, "daily_bars", hlx_only(s, list(PATHS))), 500, what)
    expect.equal(len(bars), len(expected), what=f"the number of bars from {what}")
    expect.equal(bars[0], expected[0], what=f"the first bar of {what}")
    for bar, wanted in zip(bars, expected):
        expect.equal(bar, wanted, what=f"the bar for {wanted['date']}")
    what = 'daily_returns(daily_bars(only_ticker(all_ticks(paths), "HLX")))'
    stream = run(s, what, "daily_returns", run(s, what, "daily_bars", hlx_only(s, list(PATHS))))
    pairs = as_pairs(take(stream, 500, what), what)
    expect.equal(len(pairs), len(expected) - 1, what=f"the number of returns from {what}")
    worst = min(pairs, key=lambda pair: pair[1])
    expect.equal(worst[0], "2015-10-07", what="the date of the largest one-day fall")
    for (date, value), previous, current in zip(pairs, expected, expected[1:]):
        expect.equal(date, current["date"], what="a return's date")
        expect.close(value, current["close"] / previous["close"] - 1, tol=1e-12, what=f"the return on {date}")


@check("A file of 36,000 ticks needs no more memory than a short one", category="efficiency", concept="py.lazy_pipelines")
def flat_memory(s):
    with open("ticks_long.csv", "w", newline="") as handle:
        handle.write(HEADER)
        for number in range(36_000):
            day, slot = divmod(number, 120)
            date = f"{2016 + day // 336}-{1 + day // 28 % 12:02d}-{1 + day % 28:02d}"
            clock = f"{9 + slot // 20:02d}:{slot % 20 * 3:02d}:00"
            handle.write(f"{date}T{clock},HLX,{90 + day % 17 + slot % 7 * 0.25:.2f},{100 + slot % 5 * 50}\n")
    counted = []

    def task():
        bars = s.fn("daily_bars")(hlx_only(s, ["ticks_long.csv"]))
        counted.append(sum(1 for _ in s.fn("daily_returns")(bars)))

    try:
        peak = peak_kb(task)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"The pipeline raised {type(exc).__name__} on the long file: {exc}", raised=type(exc).__name__
        ) from None
    expect.equal(counted, [299], what="the number of returns from 300 days of ticks")
    expect.true(
        peak < 400,
        f"`tracemalloc` measured a peak of {peak:,.0f} KB while the pipeline ran over 36,000 ticks. Holding "
        "one day of ticks at a time needs under 80 KB however long the file is. Something is keeping every "
        "tick, or every day. " + LAZY,
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.lazy_pipelines",
    feedback="A hidden case splits one trading day across two files, includes a day on which every trade "
    "is at the same price and a close equal to the previous close, and passes generators where the visible "
    "checks pass lists. Bars belong to dates, not to files: join the streams first and group afterwards. "
    "A return of exactly zero is still a return.",
)
def split_day(s):
    def write(name, rows):
        with open(name, "w", newline="") as handle:
            handle.write(HEADER)
            for row in rows:
                handle.write(row + "\n")
        return name

    first = write(
        "part_one.csv",
        [
            "2016-03-30T10:00:00,HLX,50.00,100",
            "2016-03-30T15:00:00,HLX,52.00,100",
            "2016-03-31T10:00:00,HLX,52.50,300",
        ],
    )
    second = write(
        "part_two.csv",
        [
            "2016-03-31T14:00:00,HLX,51.00,200",
            "2016-03-31T15:30:00,HLX,52.00,100",
            "2016-04-01T11:00:00,HLX,39.00,500",
            "2016-04-01T12:00:00,HLX,39.00,500",
        ],
    )
    stream = run(s, "all_ticks(...)", "all_ticks", (path for path in [first, second]))
    bars = take(run(s, "daily_bars(...)", "daily_bars", stream), 10, "daily_bars(...)")
    expect.equal(
        bars,
        [
            {"date": "2016-03-30", "open": 50.0, "high": 52.0, "low": 50.0, "close": 52.0, "volume": 200},
            {"date": "2016-03-31", "open": 52.5, "high": 52.5, "low": 51.0, "close": 52.0, "volume": 600},
            {"date": "2016-04-01", "open": 39.0, "high": 39.0, "low": 39.0, "close": 39.0, "volume": 1000},
        ],
        what="the bars",
    )
    pairs = as_pairs(take(run(s, "daily_returns(...)", "daily_returns", (bar for bar in bars)), 10, "daily_returns(...)"), "daily_returns(...)")
    expect.equal([date for date, _ in pairs], ["2016-03-31", "2016-04-01"], what="the dates")
    expect.close(pairs[0][1], 0.0, tol=1e-12, what="the return")
    expect.close(pairs[1][1], -0.25, tol=1e-12, what="the return")
