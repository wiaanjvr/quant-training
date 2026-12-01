import asyncio
import inspect
import time

from qcheck import CheckFailed, check, expect, short

TICKERS = ["HLX", "ORB", "VHG", "KDR", "TMS", "PYR", "SLT", "ALD", "HXR", "NGB", "KSC", "VRC"]

SEMAPHORE = (
    "An `asyncio.Semaphore(limit)` admits `limit` tasks at a time: start a task for every ticker, and "
    "have each one hold the semaphore with `async with` only while its request is in flight."
)
CLOCK = (
    "Where the timeout sits decides what it measures. Around the request alone, inside the semaphore, "
    "it measures the vendor. Around the whole task it also measures the queue, and a ticker can time out "
    "before it has been asked for."
)


def fundamentals(ticker):
    return {"ticker": ticker, "eps": 1.5 + 0.25 * TICKERS.index(ticker)}


class Castlegate:
    """A simulated Castlegate that records how it was used."""

    def __init__(self, delay=0.02, delays=None, errors=None, hang=()):
        self.delay = delay
        self.delays = delays or {}
        self.errors = errors or {}
        self.hang = set(hang)
        self.requested = []
        self.active = 0
        self.peak = 0
        self.cancelled = []
        self.returned = False
        self.in_flight_at_return = 0

    async def __call__(self, ticker):
        self.requested.append(ticker)
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(3.0 if ticker in self.hang else self.delays.get(ticker, self.delay))
            if ticker in self.errors:
                raise self.errors[ticker]
            return fundamentals(ticker)
        except asyncio.CancelledError:
            if not self.returned:
                self.cancelled.append(ticker)
            raise
        finally:
            self.active -= 1

    def mark_returned(self):
        self.returned = True
        self.in_flight_at_return = self.active


def fetch(s, tickers, vendor, budget=1.5, **kwargs):
    """Run the player's fetch_watchlist on a fresh event loop; return (data, problems, seconds)."""
    function = s.fn("fetch_watchlist")
    what = "fetch_watchlist(tickers, fetch" + "".join(f", {k}={v}" for k, v in kwargs.items()) + ")"
    expect.true(
        inspect.iscoroutinefunction(function),
        "`fetch_watchlist` should be a coroutine function. Define it with `async def`.",
    )

    async def runner():
        try:
            async with asyncio.timeout(budget) as scope:
                result = await function(tickers, vendor, **kwargs)
        except TimeoutError:
            if scope.expired():
                raise CheckFailed(
                    f"`await {what}` had not finished after {budget:g} seconds. Is something waiting on a "
                    "request that will never answer, or on a semaphore slot that was never given back?"
                ) from None
            raise
        vendor.mark_returned()
        return result

    started = time.perf_counter()
    try:
        result = asyncio.run(runner())
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        raise CheckFailed(f"`await {what}` raised {type(error).__name__}: {error}", raised=type(error).__name__) from None
    elapsed = time.perf_counter() - started
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`await {what}` should give a pair `(data, problems)`, but it gave {short(result)}.",
    )
    data, problems = result
    expect.is_type(data, dict, what="data")
    expect.is_type(problems, dict, what="problems")
    return data, problems, elapsed


@check("Every ticker's fundamentals are fetched, once each", concept="py.async_gather")
def fetches_the_watchlist(s):
    vendor = Castlegate()
    data, problems, _ = fetch(s, TICKERS[:8], vendor)
    expect.equal(data, {ticker: fundamentals(ticker) for ticker in TICKERS[:8]}, what="data")
    expect.equal(problems, {}, what="problems")
    expect.equal(sorted(vendor.requested), sorted(TICKERS[:8]), what="the tickers requested")


@check(
    "With limit=5, five requests are in flight at once and ten tickers take two waves",
    category="efficiency",
    concept="py.async_patterns",
    feedback=SEMAPHORE,
)
def uses_the_allowance(s):
    vendor = Castlegate(delay=0.04)
    _, _, elapsed = fetch(s, TICKERS[:10], vendor, limit=5)
    expect.true(
        vendor.peak == 5 and elapsed < 0.3,
        f"Ten requests of 0.04 seconds with `limit=5` took {elapsed:.2f} seconds, and the number in flight "
        f"peaked at {vendor.peak}. It should peak at exactly 5 and take about 0.08 seconds; one at a time "
        "takes 0.40.",
    )


@check(
    "The limit is never exceeded, whatever it is set to",
    category="edge",
    concept="py.async_patterns",
    feedback=SEMAPHORE,
)
def never_exceeds_the_limit(s):
    vendor = Castlegate(delay=0.02)
    fetch(s, TICKERS[:6], vendor, limit=2)
    expect.true(
        vendor.peak == 2,
        f"With `limit=2` and six tickers, the number of requests in flight peaked at {vendor.peak}.",
    )
    vendor = Castlegate(delay=0.01)
    fetch(s, TICKERS[:5], vendor, limit=1)
    expect.true(
        vendor.peak == 1,
        f"With `limit=1`, the number of requests in flight peaked at {vendor.peak}.",
    )


@check(
    "A request that never answers is abandoned at the timeout and reported as a TimeoutError",
    concept="py.async_gather",
    feedback="`asyncio.wait_for(fetch(ticker), timeout)` cancels the request when the time is up and "
    "raises `TimeoutError`. Returned as a value by `gather(..., return_exceptions=True)`, that error "
    "takes the ticker's place and the other tickers are unaffected.",
)
def hung_request_abandoned(s):
    vendor = Castlegate(hang={"VHG"})
    data, problems, elapsed = fetch(s, TICKERS[:6], vendor, timeout=0.12)
    expect.true(
        list(problems) == ["VHG"] and isinstance(problems["VHG"], TimeoutError),
        f"`problems` should map \"VHG\", which never answered, to a TimeoutError, but it is {short(problems)}.",
    )
    expect.equal(
        data, {ticker: fundamentals(ticker) for ticker in TICKERS[:6] if ticker != "VHG"}, what="data"
    )
    expect.true(
        elapsed < 0.6,
        f"With `timeout=0.12` the fetch took {elapsed:.2f} seconds: the hung request held everything up.",
    )
    expect.true(
        "VHG" in vendor.cancelled and vendor.in_flight_at_return == 0,
        "The request for VHG was still in flight when `fetch_watchlist` returned. An abandoned request "
        "must be cancelled, not left running.",
    )


@check(
    "The timeout clock starts when a request is sent, not while it queues for a slot",
    category="edge",
    concept="py.async_patterns",
    feedback=CLOCK,
)
def clock_starts_when_sent(s):
    vendor = Castlegate(delay=0.02)
    data, problems, _ = fetch(s, TICKERS[:10], vendor, limit=1, timeout=0.15)
    expect.true(
        not problems and len(data) == 10,
        "Ten requests of 0.02 seconds each, one at a time, with `timeout=0.15`: every request answers "
        f"well inside the timeout, but {len(problems)} of them were reported as problems: {short(problems)}.",
    )


@check(
    "A request that raises is reported with its exception, and its slot is given back",
    category="edge",
    concept="py.async_gather",
    feedback="`async with semaphore:` releases the slot however the block ends. And with "
    "`return_exceptions=True` the exception object itself comes back in that ticker's place: store it "
    "in `problems` as it is.",
)
def failure_is_isolated(s):
    not_covered = LookupError("Castlegate does not cover ORB")
    dropped = ConnectionError("connection reset")
    vendor = Castlegate(delay=0.01, errors={"ORB": not_covered, "TMS": dropped})
    data, problems, _ = fetch(s, TICKERS[:6], vendor, limit=1)
    expect.equal(list(data), ["HLX", "VHG", "KDR", "PYR"], what="list(data)")
    expect.true(
        list(problems) == ["ORB", "TMS"] and problems["ORB"] is not_covered and problems["TMS"] is dropped,
        "`problems` should map \"ORB\" and \"TMS\", in that order, to the exceptions their requests raised, "
        f"but it is {short(problems)}.",
    )


@check(
    "data keeps the order of the watchlist, whichever reply arrives first",
    concept="py.async_gather",
    feedback="`gather` returns results in the order of its arguments. Pair them with the tickers in "
    "that order, not in the order the replies arrive.",
)
def follows_the_watchlist(s):
    tickers = TICKERS[:7]
    delays = {ticker: 0.05 - 0.006 * index for index, ticker in enumerate(tickers)}
    data, _, _ = fetch(s, tickers, Castlegate(delays=delays), limit=7)
    expect.equal(list(data), tickers, what="list(data)")


@check(
    "The watchlist may be a generator that can be read only once",
    category="edge",
    concept="py.generators",
    feedback="A generator is exhausted after one pass (A2.7). If you need the tickers twice, once to "
    "start the requests and once to pair up the results, make a list of them first.",
)
def one_pass_over_a_generator(s):
    vendor = Castlegate(delay=0.01)
    lazy = (ticker for ticker in TICKERS[:6])
    data, problems, _ = fetch(s, lazy, vendor)
    expect.equal(data, {ticker: fundamentals(ticker) for ticker in TICKERS[:6]}, what="data")
    expect.equal(problems, {}, what="problems")
    expect.equal(len(vendor.requested), 6, what="the number of requests")


@check("An empty watchlist gives two empty dicts", category="edge", concept="py.async_gather")
def empty_watchlist(s):
    data, problems, _ = fetch(s, [], Castlegate())
    expect.equal((data, problems), ({}, {}), what="await fetch_watchlist([], fetch)")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.async_patterns",
    feedback="A hidden case is a rough morning: twelve tickers behind a limit of three, two requests "
    "that never answer, two that raise different errors, and replies arriving out of order. Every "
    "ticker must be requested exactly once; `data` and `problems` must both follow the watchlist; the "
    "limit must be reached and never passed; and the two silent requests must be cancelled at the "
    "timeout without holding up the rest.",
)
def rough_morning(s):
    not_covered = LookupError("Castlegate does not cover KDR")
    dropped = ConnectionError("connection reset")
    delays = {ticker: 0.01 + 0.005 * ((index * 5) % 4) for index, ticker in enumerate(TICKERS)}
    vendor = Castlegate(delays=delays, errors={"KDR": not_covered, "VRC": dropped}, hang={"TMS", "NGB"})
    data, problems, elapsed = fetch(s, TICKERS, vendor, limit=3, timeout=0.15)
    good = [ticker for ticker in TICKERS if ticker not in ("KDR", "VRC", "TMS", "NGB")]
    expect.equal(data, {ticker: fundamentals(ticker) for ticker in good}, what="data")
    expect.equal(list(data), good, what="order")
    expect.equal(list(problems), ["KDR", "TMS", "NGB", "VRC"], what="order")
    expect.true(problems["KDR"] is not_covered and problems["VRC"] is dropped, "the wrong exceptions")
    expect.true(all(isinstance(problems[ticker], TimeoutError) for ticker in ("TMS", "NGB")), "no timeout")
    expect.true(sorted(vendor.requested) == sorted(TICKERS), "a ticker was requested twice or not at all")
    expect.true(vendor.peak == 3, "the limit was not respected")
    expect.true(sorted(vendor.cancelled) == ["NGB", "TMS"] and vendor.in_flight_at_return == 0, "not cancelled")
    expect.true(elapsed < 1.2, "too slow")
