import asyncio
import inspect
import itertools
import threading
import time

from qcheck import CheckFailed, check, expect, short

HOLDINGS = ["HLX", "ORB", "VHG", "KDR", "TMS", "PYR", "SLT", "ALD", "HXR", "NGB", "KSC", "VRC"]

PLACES = (
    "An `asyncio.Semaphore(limit)` held with `async with` around each call to `primary` caps the number "
    "in flight. Start a task for every ticker at once; the semaphore, not a loop, does the queueing."
)
RETRY = (
    "A dropped line is worth another attempt: loop over the attempts, catch `ConnectionError`, pause "
    "with `await asyncio.sleep(...)` for the next value from `backoff(base_delay)`, and try again. Stop "
    "after `attempts` attempts, and do not pause after the last one."
)
OFF_LOOP = (
    "`terminal` is an ordinary blocking function. Called directly inside a coroutine it holds the one "
    "thread the event loop has, and every other ticker stops until it returns. "
    "`await asyncio.to_thread(terminal, ticker)` runs it on a thread and lets the loop carry on."
)


def primary_price(ticker):
    return 50.0 + 7.25 * HOLDINGS.index(ticker)


def terminal_price(ticker):
    return primary_price(ticker) - 0.5


class Primary:
    """Tidewater's price service, simulated. Each ticker follows a script: one outcome per attempt
    ("ok", "drop", "silent" or "uncovered"), the last of which repeats. Unscripted tickers answer."""

    def __init__(self, scripts=None, delay=0.01, delays=None):
        self.scripts = scripts or {}
        self.delay = delay
        self.delays = delays or {}
        self.calls = []
        self.starts = {}
        self.ends = {}
        self.active = 0
        self.peak = 0
        self.cancelled = []
        self.returned = False
        self.in_flight_at_return = 0

    async def __call__(self, ticker):
        script = self.scripts.get(ticker, ["ok"])
        outcome = script[min(self.calls.count(ticker), len(script) - 1)]
        self.calls.append(ticker)
        self.starts.setdefault(ticker, []).append(time.perf_counter())
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(3.0 if outcome == "silent" else self.delays.get(ticker, self.delay))
            if outcome == "drop":
                raise ConnectionError(f"Tidewater dropped the line for {ticker}")
            if outcome == "uncovered":
                raise LookupError(f"Tidewater does not cover {ticker}")
            return primary_price(ticker)
        except asyncio.CancelledError:
            if not self.returned:
                self.cancelled.append(ticker)
            raise
        finally:
            self.active -= 1
            self.ends.setdefault(ticker, []).append(time.perf_counter())

    def mark_returned(self):
        self.returned = True
        self.in_flight_at_return = self.active


class Terminal:
    """The old dealing terminal: a blocking call that records which thread it ran on."""

    def __init__(self, missing=(), delay=0.02):
        self.missing = set(missing)
        self.delay = delay
        self.calls = []
        self.threads = []

    def __call__(self, ticker):
        self.calls.append(ticker)
        self.threads.append(threading.get_ident())
        time.sleep(self.delay)
        if ticker in self.missing:
            raise LookupError(f"the terminal has no price for {ticker}")
        return terminal_price(ticker)


def prices(s, tickers, primary, terminal, budget=1.7, **kwargs):
    """Run the player's morning_prices on a fresh event loop; return (result, seconds)."""
    function = s.fn("morning_prices")
    what = "morning_prices(tickers, primary, terminal" + "".join(f", {k}={v}" for k, v in kwargs.items()) + ")"
    expect.true(
        inspect.iscoroutinefunction(function),
        "`morning_prices` should be a coroutine function. Define it with `async def`.",
    )

    async def runner():
        try:
            async with asyncio.timeout(budget) as scope:
                result = await function(list(tickers), primary, terminal, **kwargs)
        except TimeoutError:
            if scope.expired():
                raise CheckFailed(
                    f"`await {what}` had not finished after {budget:g} seconds. Is it waiting for an answer "
                    "that will never come, or for a place that was never given back?"
                ) from None
            raise
        primary.mark_returned()
        return result

    started = time.perf_counter()
    try:
        result = asyncio.run(runner())
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        raise CheckFailed(f"`await {what}` raised {type(error).__name__}: {error}", raised=type(error).__name__) from None
    elapsed = time.perf_counter() - started
    expect.is_type(result, dict, what=f"await {what}")
    return result, elapsed


def from_primary(ticker):
    return (primary_price(ticker), "primary")


def from_terminal(ticker):
    return (terminal_price(ticker), "terminal")


@check(
    "backoff yields base, then doubles, never exceeds the cap, and never runs out",
    concept="py.generators",
    feedback="A generator function with a `while True:` loop can yield for ever, and the caller takes "
    "only as many pauses as it needs. Yield the smaller of the current pause and the cap, then double.",
)
def backoff_doubles_to_the_cap(s):
    pauses = s.call("backoff", 0.05, 0.3)
    expect.true(
        hasattr(pauses, "__next__"),
        f"`backoff(0.05, 0.3)` should return a generator to take pauses from with `next`, but it returned "
        f"{short(pauses)}.",
    )
    expect.seq_close(list(itertools.islice(pauses, 6)), [0.05, 0.1, 0.2, 0.3, 0.3, 0.3], what="the first six pauses of backoff(0.05, 0.3)")
    expect.seq_close(
        list(itertools.islice(s.call("backoff", 0.25), 4)), [0.25, 0.5, 1.0, 1.0], what="the first four pauses of backoff(0.25)"
    )
    taken = len(list(itertools.islice(s.call("backoff", 0.001, 0.5), 200)))
    expect.true(
        taken == 200,
        f"`backoff(0.001, 0.5)` ran out after {taken} pauses. It should keep yielding for as long as it is asked.",
    )


@check("When the primary answers, every price comes from it, in the order of tickers", concept="py.async_gather")
def all_from_the_primary(s):
    tickers = HOLDINGS[:6]
    delays = {ticker: 0.05 - 0.007 * index for index, ticker in enumerate(tickers)}
    primary, terminal = Primary(delays=delays), Terminal()
    result, _ = prices(s, tickers, primary, terminal)
    expect.equal(result, {ticker: from_primary(ticker) for ticker in tickers}, what="the result")
    expect.equal(list(result), tickers, what="list(result)")
    expect.equal(terminal.calls, [], what="the tickers the terminal was asked for")


@check(
    "With limit=4, four calls to primary are in flight and twelve tickers take three waves",
    category="efficiency",
    concept="py.async_patterns",
    feedback=PLACES,
)
def limit_reached_never_passed(s):
    primary = Primary(delay=0.03)
    _, elapsed = prices(s, HOLDINGS, primary, Terminal(), limit=4)
    expect.true(
        primary.peak == 4 and elapsed < 0.27,
        f"Twelve calls of 0.03 seconds with `limit=4` took {elapsed:.2f} seconds, and the number in flight "
        f"peaked at {primary.peak}. It should peak at exactly 4 and take about 0.09 seconds; one at a time "
        "takes 0.36.",
    )


@check(
    "A dropped line is tried again, after pauses that double",
    concept="py.async_patterns",
    feedback=RETRY,
)
def dropped_line_is_retried(s):
    primary, terminal = Primary(scripts={"ORB": ["drop", "drop", "ok"]}), Terminal()
    result, _ = prices(s, ["HLX", "ORB", "VHG"], primary, terminal, attempts=3, base_delay=0.02)
    tries = primary.calls.count("ORB")
    expect.true(
        tries == 3,
        f"ORB's line dropped twice and then worked. With `attempts=3`, `primary` should be called 3 times "
        f"for ORB, but it was called {tries} time{'s' if tries != 1 else ''}.",
    )
    expect.equal(result.get("ORB"), from_primary("ORB"), what='result["ORB"]')
    first = primary.starts["ORB"][1] - primary.ends["ORB"][0]
    second = primary.starts["ORB"][2] - primary.ends["ORB"][1]
    expect.true(
        first >= 0.018 and second >= 0.036,
        f"With `base_delay=0.02` the pauses before the second and third attempts should be at least 0.02 "
        f"and 0.04 seconds. They were {first:.3f} and {second:.3f}.",
    )
    expect.equal(terminal.calls, [], what="the tickers the terminal was asked for")


@check(
    "A ticker the primary does not cover goes to the terminal without a second attempt",
    category="edge",
    concept="py.exceptions",
    feedback="`LookupError` means the vendor does not cover the ticker, and asking again cannot change "
    "that. Catch it separately from `ConnectionError`: no retry, straight to the terminal.",
)
def not_covered_goes_to_the_terminal(s):
    primary, terminal = Primary(scripts={"VHG": ["uncovered"]}), Terminal()
    result, _ = prices(s, ["HLX", "VHG", "KDR"], primary, terminal, base_delay=0.01)
    tries = primary.calls.count("VHG")
    expect.true(
        tries == 1,
        f"`primary` raised LookupError for VHG and was then called {tries} times for it in all. Once is enough.",
    )
    expect.equal(
        result, {"HLX": from_primary("HLX"), "VHG": from_terminal("VHG"), "KDR": from_primary("KDR")}, what="the result"
    )
    expect.equal(terminal.calls, ["VHG"], what="the tickers the terminal was asked for")


@check(
    "An attempt that gets no answer is abandoned at the timeout and counts as a dropped line",
    concept="py.async_gather",
    feedback="Wrap each attempt in `asyncio.wait_for(primary(ticker), timeout)`. At the deadline the "
    "attempt is cancelled and `TimeoutError` is raised, which deserves the same treatment as a "
    "`ConnectionError`: pause, try again, and go to the terminal when the attempts run out.",
)
def silent_attempt_is_abandoned(s):
    primary, terminal = Primary(scripts={"KDR": ["silent"]}), Terminal()
    result, elapsed = prices(s, ["HLX", "KDR", "TMS"], primary, terminal, timeout=0.05, attempts=2, base_delay=0.01)
    tries = primary.calls.count("KDR")
    expect.true(
        tries == 2,
        f"The primary never answered for KDR. With `attempts=2` it should be asked twice, but it was asked "
        f"{tries} time{'s' if tries != 1 else ''}.",
    )
    expect.true(
        primary.cancelled.count("KDR") == 2 and primary.in_flight_at_return == 0,
        "An attempt for KDR was still in flight when `morning_prices` returned. An attempt that overruns "
        "the timeout must be cancelled, not left running.",
    )
    expect.equal(
        result, {"HLX": from_primary("HLX"), "KDR": from_terminal("KDR"), "TMS": from_primary("TMS")}, what="the result"
    )
    expect.true(elapsed < 1.0, f"With `timeout=0.05` and two attempts the run took {elapsed:.2f} seconds.")


@check(
    "The blocking terminal never runs on the event loop's thread",
    concept="py.async_await",
    feedback=OFF_LOOP,
)
def terminal_runs_off_the_loop(s):
    uncovered = {ticker: ["uncovered"] for ticker in ("ORB", "KDR", "PYR")}
    primary, terminal = Primary(scripts=uncovered), Terminal(delay=0.03)
    result, _ = prices(s, HOLDINGS[:6], primary, terminal)
    expect.equal(sorted(terminal.calls), ["KDR", "ORB", "PYR"], what="the tickers the terminal was asked for")
    on_loop = sum(1 for thread in terminal.threads if thread == threading.get_ident())
    expect.true(
        on_loop == 0,
        f"{on_loop} of the 3 calls to `terminal` ran on the event loop's own thread, so every other ticker "
        "stood still while they waited.",
    )
    expect.equal(result.get("KDR"), from_terminal("KDR"), what='result["KDR"]')


@check(
    "A ticker neither source can price maps to None, and the others are unaffected",
    category="edge",
    concept="py.async_gather",
    feedback="When the terminal raises `LookupError` too, there is no price: the ticker maps to `None`. "
    "Catch that error for the one ticker, so that the rest of the book is still priced. Never substitute "
    "a zero.",
)
def no_price_is_none(s):
    primary = Primary(scripts={"TMS": ["uncovered"], "PYR": ["drop"]})
    terminal = Terminal(missing={"TMS", "PYR"})
    tickers = ["HLX", "TMS", "VHG", "PYR", "SLT"]
    result, _ = prices(s, tickers, primary, terminal, attempts=2, base_delay=0.005)
    expect.equal(
        result,
        {"HLX": from_primary("HLX"), "TMS": None, "VHG": from_primary("VHG"), "PYR": None, "SLT": from_primary("SLT")},
        what="the result",
    )
    expect.equal(list(result), tickers, what="list(result)")
    tries = primary.calls.count("PYR")
    expect.true(
        tries == 2,
        f"PYR's line dropped every time. With `attempts=2` the primary should be asked twice before the "
        f"terminal is tried, but it was asked {tries} time{'s' if tries != 1 else ''}.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.async_patterns",
    feedback="A hidden case has a single place at the primary. First, one ticker's line drops and it "
    "pauses before its second attempt: while it pauses, its place must be free for the tickers behind "
    "it, so take a place for one attempt at a time, not for the whole retry loop. Second, the queue for "
    "that one place is longer than the timeout: time spent queueing is not time spent waiting for an "
    "answer, so the timeout belongs around the call to `primary` alone.",
)
def one_place_at_the_primary(s):
    primary, terminal = Primary(scripts={"HLX": ["drop", "ok"]}), Terminal()
    result, _ = prices(s, ["HLX", "ORB", "VHG"], primary, terminal, limit=1, base_delay=0.08)
    expect.equal(primary.calls, ["HLX", "ORB", "VHG", "HLX"], what="order")
    expect.equal(result, {ticker: from_primary(ticker) for ticker in ["HLX", "ORB", "VHG"]}, what="result")

    primary, terminal = Primary(delay=0.02), Terminal()
    result, _ = prices(s, HOLDINGS[:10], primary, terminal, limit=1, timeout=0.15, attempts=1)
    expect.equal(result, {ticker: from_primary(ticker) for ticker in HOLDINGS[:10]}, what="result")
    expect.true(len(primary.calls) == 10 and not terminal.calls, "attempts")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.async_gather",
    feedback="A hidden case is a difficult open: twelve holdings behind a limit of three, with lines "
    "that drop once or always, tickers one source or both do not cover, and a primary that sometimes "
    "does not answer at all. Each ticker must get exactly the attempts the rules give it and no more; "
    "the terminal must be asked once for each ticker the primary could not price and never for one it "
    "could, and never on the event loop's thread; every ticker must appear in the result, in order, "
    "with the right source or `None`. An empty list of tickers gives an empty dict.",
)
def a_difficult_open(s):
    scripts = {
        "ORB": ["drop", "ok"],
        "VHG": ["uncovered"],
        "KDR": ["silent"],
        "TMS": ["drop"],
        "SLT": ["uncovered"],
        "ALD": ["silent", "ok"],
        "NGB": ["drop", "drop", "ok"],
    }
    primary, terminal = Primary(scripts=scripts), Terminal(missing={"TMS", "SLT"})
    result, elapsed = prices(s, HOLDINGS, primary, terminal, limit=3, timeout=0.12, attempts=3, base_delay=0.005)
    expected = {ticker: from_primary(ticker) for ticker in HOLDINGS}
    expected.update({"VHG": from_terminal("VHG"), "KDR": from_terminal("KDR"), "TMS": None, "SLT": None})
    expect.equal(result, expected, what="result")
    expect.equal(list(result), HOLDINGS, what="order")
    counts = {ticker: primary.calls.count(ticker) for ticker in HOLDINGS}
    wanted = dict.fromkeys(HOLDINGS, 1)
    wanted.update({"ORB": 2, "KDR": 3, "TMS": 3, "ALD": 2, "NGB": 3})
    expect.equal(counts, wanted, what="attempts")
    expect.equal(sorted(terminal.calls), ["KDR", "SLT", "TMS", "VHG"], what="terminal")
    expect.true(all(thread != threading.get_ident() for thread in terminal.threads), "terminal on the loop")
    expect.true(primary.peak <= 3 and primary.in_flight_at_return == 0, "limit")
    expect.true(elapsed < 1.5, "too slow")

    result, _ = prices(s, [], Primary(), Terminal())
    expect.equal(result, {}, what="empty")
