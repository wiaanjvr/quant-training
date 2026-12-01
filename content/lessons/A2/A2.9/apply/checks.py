import tracemalloc
from array import array

from qcheck import CheckFailed, check, expect

LAZY = (
    "A generator function hands over one bar at each `yield` and then waits. Building a list of bars "
    "first, or calling `list()` on the lines, reads everything before the caller has seen one bar."
)
HOLDING = (
    "Whatever is still referred to cannot be freed. A running total and a count are two numbers; a list of "
    "bars, or of closing prices, is every bar. Let each bar go as soon as its price has been added."
)


def run(s, what, name, *args):
    """Call the player's code on these exact objects: a stream cannot be copied, and identity matters."""
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def drain(result, what):
    """Everything the player's generator yields, with failures reported in the player's terms."""
    if result is None:
        raise CheckFailed(f"`{what}` gave None. A generator function needs a `yield`.")
    try:
        return list(result)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Reading from `{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def traced(build):
    """(peak bytes, result) of build(), measured with tracemalloc regardless of what the player left running."""
    if tracemalloc.is_tracing():
        tracemalloc.stop()
    tracemalloc.start()
    try:
        result = build()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return peak, result


def fields(count):
    """Deterministic (ticker, minute, close, volume) values shaped like the real file."""
    tickers = ["HLX", "ORB", "VHG", "KDR"]
    return [
        (
            tickers[number % 4],
            f"2026-01-{5 + number // 390 % 20:02d}T{9 + number % 390 // 60:02d}:{number % 60:02d}",
            100 + (number * 37) % 5000 / 100,
            1000 + (number * 7919) % 9000,
        )
        for number in range(count)
    ]


def as_line(ticker, minute, close, volume):
    return f"{ticker},{minute},{close:.2f},{volume}"


def load_as_dicts(lines):
    """Dev's loader, exactly as it appears in the starter."""
    bars = []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        ticker, minute, close, volume = text.split(",")
        bars.append({"ticker": ticker, "minute": minute, "close": float(close), "volume": int(volume)})
    return bars


def same_bar(bar, expected, what):
    ticker, minute, close, volume = expected
    for name, value in [("ticker", ticker), ("minute", minute), ("volume", volume)]:
        expect.true(hasattr(bar, name), f"`{what}` should be a `Bar` with a `{name}` attribute, but it is {bar!r}.")
        expect.equal(getattr(bar, name), value, what=f"{what}.{name}")
    expect.true(hasattr(bar, "close"), f"`{what}` should be a `Bar` with a `close` attribute, but it is {bar!r}.")
    expect.close(bar.close, close, what=f"{what}.close")


@check("Bar holds the four values, and bars with the same values are equal", concept="py.classes")
def bar_fields(s):
    what = 'Bar("HLX", "2026-01-05T09:31", 104.25, 18200)'
    bar = run(s, what, "Bar", "HLX", "2026-01-05T09:31", 104.25, 18200)
    same_bar(bar, ("HLX", "2026-01-05T09:31", 104.25, 18200), what)
    twin = run(s, what, "Bar", "HLX", "2026-01-05T09:31", 104.25, 18200)
    other = run(s, what, "Bar", "HLX", "2026-01-05T09:31", 104.30, 18200)
    expect.true(
        bar == twin,
        "Two bars created with the same four values are not equal. A class compares by identity unless it "
        "defines `__eq__`; a dataclass writes one for you.",
    )
    expect.true(bar != other, "Two bars with different closing prices compare as equal.")


@check(
    "Bar instances carry no __dict__ and accept no undeclared attribute",
    concept="py.slots",
    feedback="Declare the attributes with `__slots__ = (...)` in the class body, or use "
    "`@dataclass(slots=True)`. An instance with a `__dict__` pays for a dictionary it does not need.",
)
def bar_no_dict(s):
    what = 'Bar("HLX", "2026-01-05T09:31", 104.25, 18200)'
    bar = run(s, what, "Bar", "HLX", "2026-01-05T09:31", 104.25, 18200)
    expect.true(not hasattr(bar, "__dict__"), f"`{what}` has a `__dict__`: every bar is carrying its own dictionary.")
    try:
        bar.sector = "Industrials"
    except (AttributeError, TypeError):
        return
    raise CheckFailed("`bar.sector = \"Industrials\"` succeeded. A slotted class has room only for the attributes it declares.")


@check("read_bars turns lines into bars, converting the numbers and skipping blank lines", concept="py.generators")
def read_parses(s):
    rows = fields(4)
    lines = [as_line(*rows[0]), as_line(*rows[1]), "", as_line(*rows[2]), as_line(*rows[3])]
    bars = drain(run(s, "read_bars(lines)", "read_bars", lines), "read_bars(lines)")
    expect.equal(len(bars), 4, what="len(list(read_bars(lines)))")
    for index, (bar, row) in enumerate(zip(bars, rows)):
        same_bar(bar, row, f"list(read_bars(lines))[{index}]")
    expect.is_type(bars[0].close, float, what="list(read_bars(lines))[0].close")
    expect.is_type(bars[0].volume, int, what="list(read_bars(lines))[0].volume")


@check(
    "read_bars is lazy: nothing is read until a bar is asked for, and then only one line",
    category="edge",
    concept="py.generators",
    feedback=LAZY,
)
def read_is_lazy(s):
    consumed = []

    def lines():
        for row in fields(50):
            consumed.append(row)
            yield as_line(*row)

    result = run(s, "read_bars(lines)", "read_bars", lines())
    if result is None:
        raise CheckFailed("`read_bars(lines)` gave None. A generator function needs a `yield`.")
    expect.true(
        not isinstance(result, (list, tuple)),
        f"`read_bars(lines)` gave back a {type(result).__name__} holding every bar at once, not a generator.",
    )
    expect.true(
        len(consumed) == 0,
        f"`read_bars(lines)` had already read {len(consumed)} lines before anyone asked for a bar.",
    )
    try:
        first = next(iter(result))
    except StopIteration:
        raise CheckFailed("`read_bars(lines)` yielded nothing from a stream of fifty lines.") from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Asking `read_bars(lines)` for its first bar raised {type(exc).__name__}: {exc}") from None
    same_bar(first, fields(1)[0], "next(read_bars(lines))")
    expect.true(
        len(consumed) == 1,
        f"After one bar had been asked for, `read_bars` had read {len(consumed)} lines from the stream. "
        "It should read one.",
    )


@check("close_column gives an array of doubles, from a list or from a stream", concept="py.slots")
def column_is_array(s):
    rows = fields(6)
    bar_class = s.fn("Bar")
    bars = [run(s, "Bar(...)", "Bar", *row) for row in rows]
    result = run(s, "close_column(bars)", "close_column", bars)
    expect.true(
        isinstance(result, array) and result.typecode == "d",
        f"`close_column(bars)` should be an `array` with typecode \"d\", but it is {result!r} "
        f"({type(result).__name__}).",
    )
    expect.seq_close(list(result), [row[2] for row in rows], what="list(close_column(bars))")
    streamed = run(s, "close_column(generator_of_bars)", "close_column", (bar_class(*row) for row in rows))
    expect.true(isinstance(streamed, array), "`close_column` should accept any iterable of bars, including a generator.")
    expect.seq_close(list(streamed), [row[2] for row in rows], what="list(close_column(generator_of_bars))")
    empty = run(s, "close_column([])", "close_column", [])
    expect.true(isinstance(empty, array) and len(empty) == 0, "`close_column([])` should be an empty array of doubles.")


@check("average_close: the mean of the closing prices, and None when there are no bars", category="numerical", concept="py.generators")
def average_small(s):
    lines = [
        "HLX,2026-01-05T09:31,100.00,1200",
        "HLX,2026-01-05T09:32,101.00,900",
        "HLX,2026-01-05T09:33,103.00,1500",
    ]
    result = run(s, "average_close(lines)", "average_close", lines)
    expect.close(result, 304.0 / 3, tol=1e-9, what="average_close(three_lines)")
    stream = run(s, "average_close(generator_of_lines)", "average_close", (line for line in lines))
    expect.close(stream, 304.0 / 3, tol=1e-9, what="average_close(generator_of_lines)")
    nothing = run(s, "average_close([])", "average_close", [])
    expect.true(nothing is None, f"`average_close([])` should give None, but it gave {nothing!r}.")


@check(
    "peak_bytes reports the high-water mark of an allocation, and switches tracing off",
    concept="py.memory_model",
    feedback="`tracemalloc.get_traced_memory()` returns `(current, peak)`. A function that builds something "
    "large and discards it has almost nothing allocated when it returns; the peak is what it needed.",
)
def peak_measures(s):
    def build():
        return len([0] * 250_000)  # a two-megabyte list that is gone by the time build() returns

    if tracemalloc.is_tracing():
        tracemalloc.stop()
    result = run(s, "peak_bytes(build)", "peak_bytes", build)
    still_tracing = tracemalloc.is_tracing()
    if still_tracing:
        tracemalloc.stop()
    expect.is_type(result, (int, float), what="peak_bytes(build)")
    expect.true(
        1_600_000 <= result <= 2_600_000,
        f"`build()` allocated a list of 250,000 references, about 2,000,000 bytes, and had released it by "
        f"the time it returned. `peak_bytes(build)` gave {result:,}.",
    )
    expect.true(not still_tracing, "`tracemalloc` was still tracing after `peak_bytes` returned. Call `tracemalloc.stop()`.")


@check(
    "20,000 Bar objects need at most half the memory of the same records as dicts",
    category="efficiency",
    concept="py.slots",
    feedback="The check holds the same 20,000 records twice, once as dicts and once as your `Bar`, and "
    "compares the peaks that `tracemalloc` reports. An instance without a `__dict__` is what closes the gap.",
)
def bars_smaller_than_dicts(s):
    rows = fields(20_000)
    bar_class = s.fn("Bar")
    dict_peak, _ = traced(
        lambda: [{"ticker": ticker, "minute": minute, "close": close, "volume": volume} for ticker, minute, close, volume in rows]
    )
    try:
        bar_peak, bars = traced(lambda: [bar_class(ticker, minute, close, volume) for ticker, minute, close, volume in rows])
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Creating 20,000 bars raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    same_bar(bars[0], rows[0], "the first bar")
    same_bar(bars[-1], rows[-1], "the last bar")
    share = bar_peak / dict_peak
    expect.true(
        share <= 0.5,
        f"20,000 of your `Bar` objects took {bar_peak / 20_000:.0f} bytes each against {dict_peak / 20_000:.0f} "
        f"for the dicts: {share:.0%} of the dict version. The specification asks for at most 50%.",
    )


@check(
    "average_close over 20,000 lines peaks below 1% of the memory Dev's loader needs",
    category="efficiency",
    concept="py.memory_model",
    feedback=HOLDING,
)
def average_streams(s):
    rows = fields(20_000)
    expected = sum(float(f"{row[2]:.2f}") for row in rows) / len(rows)

    def lines():
        return (as_line(*row) for row in rows)

    function = s.fn("average_close")
    dict_peak, _ = traced(lambda: load_as_dicts(lines()))
    try:
        stream_peak, result = traced(lambda: function(lines()))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`average_close(lines)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.close(result, expected, tol=1e-9, what="average_close(twenty_thousand_lines)")
    share = stream_peak / dict_peak
    expect.true(
        share <= 0.01,
        f"`average_close` peaked at {stream_peak:,} bytes over 20,000 lines; Dev's loader peaks at "
        f"{dict_peak:,}. That is {share:.1%} of the loader's memory, and the specification asks for less "
        "than 1%.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.generators",
    feedback="A hidden case reads lines exactly as a file hands them over: each with its line ending, some "
    "with stray spaces, and with empty lines between one day and the next. Only real bars may be yielded "
    "or counted, and a stream with no bars at all has no average.",
)
def lines_as_a_file_gives_them(s):
    lines = [
        "ORB,2026-03-02T09:31,41.50,800\n",
        "\n",
        "  ORB,2026-03-02T09:32,42.50,650  \n",
        "   \n",
        "ORB,2026-03-03T09:31,45.00,700\n",
    ]
    bars = drain(run(s, "read_bars(lines)", "read_bars", lines), "read_bars(lines)")
    expect.equal(len(bars), 3, what="the number of bars")
    same_bar(bars[1], ("ORB", "2026-03-02T09:32", 42.5, 650), "the second bar")
    expect.close(run(s, "average_close(lines)", "average_close", iter(lines)), 43.0, tol=1e-9, what="the average")
    single = run(s, "average_close(lines)", "average_close", ["KDR,2026-03-02T09:31,12.34,100\n"])
    expect.close(single, 12.34, tol=1e-9, what="the average of one bar")
    blank = run(s, "average_close(lines)", "average_close", ["\n", "  \n"])
    expect.true(blank is None, "a stream with no bars should have no average")
    column = run(s, "close_column(bars)", "close_column", iter(bars))
    expect.true(isinstance(column, array) and list(column) == [41.5, 42.5, 45.0], "the column of closes is wrong")
