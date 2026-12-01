import asyncio
import inspect
import time

from qcheck import CheckFailed, check, expect, short

OVERLAP = (
    "Awaiting each source in a loop asks them one after another. Create a coroutine for every source "
    "first and hand them all to `asyncio.gather`, so that their waits overlap."
)
KEEP_GOING = (
    "By default `gather` raises the first exception and the other results never reach you. With "
    "`return_exceptions=True` each exception comes back as a value, in its source's place, and "
    "`isinstance(result, Exception)` tells the two kinds apart."
)


class Desk:
    """Records how a set of simulated vendors was used."""

    def __init__(self):
        self.asked = []
        self.active = 0
        self.peak = 0

    def vendor(self, name, delay=0.02, error=None):
        async def ask():
            self.asked.append(name)
            self.active += 1
            self.peak = max(self.peak, self.active)
            try:
                await asyncio.sleep(delay)
                if error is not None:
                    raise error
                return payload(name)
            finally:
                self.active -= 1

        return ask


def payload(name):
    return {"vendor": name, "rows": 100 + len(name)}


def run_async(s, name, *args, budget=1.5):
    """Call the player's coroutine function and run it to completion on a fresh event loop."""
    function = s.fn(name)
    expect.true(
        inspect.iscoroutinefunction(function),
        f"`{name}` should be a coroutine function. Define it with `async def`, so that it can `await` the "
        "sources.",
    )

    async def runner():
        try:
            async with asyncio.timeout(budget) as scope:
                return await function(*args)
        except TimeoutError:
            if scope.expired():
                raise CheckFailed(f"`await {name}(sources)` had not finished after {budget:g} seconds.") from None
            raise

    try:
        return asyncio.run(runner())
    except CheckFailed:
        raise
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        raise CheckFailed(
            f"`await {name}(sources)` raised {type(error).__name__}: {error}", raised=type(error).__name__
        ) from None


def pull(s, sources, name="pull_all"):
    """Run the player's pull; return (data, errors, timings, seconds)."""
    started = time.perf_counter()
    result = run_async(s, name, sources) if name == "pull_all" else s.call(name, sources)
    elapsed = time.perf_counter() - started
    if inspect.iscoroutine(result):
        result.close()
        raise CheckFailed(
            f"`{name}(sources)` returned a coroutine that nobody ran. An ordinary function has to start "
            "the event loop itself, with `asyncio.run(...)`."
        )
    expect.true(
        isinstance(result, tuple) and len(result) == 3,
        f"`{name}(sources)` should give three dicts `(data, errors, timings)`, but it gave {short(result)}.",
    )
    for part, label in zip(result, ("data", "errors", "timings")):
        expect.is_type(part, dict, what=label)
    return (*result, elapsed)


def use_stopwatch(s, timings, name):
    function = s.fn("stopwatch")
    try:
        manager = function(timings, name)  # called directly: the check must see the same dict
    except Exception as error:  # noqa: BLE001 - turned into a readable failure
        raise CheckFailed(
            f"`stopwatch(timings, {name!r})` raised {type(error).__name__}: {error}", raised=type(error).__name__
        ) from None
    expect.true(
        hasattr(manager, "__enter__") and hasattr(manager, "__exit__"),
        f"`stopwatch(timings, {name!r})` should return a context manager for a `with` statement, but it "
        f"returned {short(manager)}. `@contextmanager` turns a generator function into one.",
    )
    return manager


@check(
    "stopwatch stores the seconds its block took",
    concept="py.contextlib",
    feedback="Read `time.perf_counter()` before the `yield` and again after it; the difference goes in "
    "`timings[name]`.",
)
def stopwatch_times_a_block(s):
    timings = {}
    with use_stopwatch(s, timings, "fx"):
        time.sleep(0.03)
    expect.true("fx" in timings, "After `with stopwatch(timings, \"fx\"):` there is no `timings[\"fx\"]`.")
    expect.true(
        isinstance(timings["fx"], float) and 0.027 <= timings["fx"] < 0.25,
        "A block that slept for 0.03 seconds was timed at "
        + (f"{timings['fx']:.3f}" if isinstance(timings["fx"], float) else short(timings["fx"]))
        + ". It should be about 0.03, as a float.",
    )


@check(
    "stopwatch records the time even when its block raises, and lets the error through",
    category="edge",
    concept="py.contextlib",
    feedback="An exception in the block is raised at the `yield`. Put the `yield` in a `try` and store "
    "the time in its `finally`; do not catch the exception.",
)
def stopwatch_survives_an_error(s):
    timings = {}
    try:
        with use_stopwatch(s, timings, "news"):
            time.sleep(0.01)
            raise ConnectionError("news is not answering")
    except ConnectionError:
        pass
    else:
        raise CheckFailed("The `ConnectionError` raised inside the `with` block was swallowed by `stopwatch`.")
    expect.true(
        "news" in timings and timings["news"] >= 0.009,
        "The block raised after 0.01 seconds, and `timings[\"news\"]` was not recorded.",
    )


@check("pull_all returns every vendor's data, keyed by name", concept="py.async_await")
def everything_arrives(s):
    desk = Desk()
    names = ["prices", "fx", "fundamentals", "estimates", "news"]
    sources = {name: desk.vendor(name) for name in names}
    data, errors, timings, _ = pull(s, sources)
    expect.equal(data, {name: payload(name) for name in names}, what="data")
    expect.equal(errors, {}, what="errors")
    expect.equal(sorted(timings), sorted(names), what="sorted(timings)")
    expect.equal(sorted(desk.asked), sorted(names), what="the vendors that were asked")


@check(
    "The waits overlap: six 0.05-second vendors take far less than 0.30 seconds",
    category="efficiency",
    concept="py.async_gather",
    feedback=OVERLAP,
)
def waits_overlap(s):
    desk = Desk()
    sources = {f"vendor {number}": desk.vendor(f"vendor {number}", delay=0.05) for number in range(1, 7)}
    _, _, _, elapsed = pull(s, sources)
    expect.true(
        desk.peak >= 2 and elapsed < 0.22,
        f"Six vendors of 0.05 seconds took {elapsed:.2f} seconds, with at most {desk.peak} being waited on "
        "at once. One after another takes 0.30 seconds; all six together take about 0.05.",
    )


@check(
    "The dicts keep the order of sources, whichever vendor answers first",
    concept="py.async_gather",
    feedback="`gather` returns results in the order of its arguments, so pair them with the names in "
    "that order. Anything filled in as the vendors finish, such as the timings, is in finishing order "
    "and needs putting back.",
)
def keeps_order(s):
    desk = Desk()
    names = ["prices", "fx", "fundamentals", "estimates", "news"]
    delays = [0.06, 0.05, 0.04, 0.03, 0.02]
    sources = {name: desk.vendor(name, delay=delay) for name, delay in zip(names, delays)}
    data, _, timings, _ = pull(s, sources)
    expect.equal(list(data), names, what="list(data)")
    expect.equal(list(timings), names, what="list(timings)")


@check(
    "One broken vendor is reported in errors and the other four still arrive",
    category="edge",
    concept="py.async_gather",
    feedback=KEEP_GOING,
)
def one_failure_does_not_sink_the_pull(s):
    desk = Desk()
    broken = ConnectionError("fx is not answering")
    sources = {
        "prices": desk.vendor("prices"),
        "fx": desk.vendor("fx", error=broken),
        "fundamentals": desk.vendor("fundamentals"),
        "estimates": desk.vendor("estimates"),
        "news": desk.vendor("news"),
    }
    data, errors, _, _ = pull(s, sources)
    expect.equal(
        data, {name: payload(name) for name in ["prices", "fundamentals", "estimates", "news"]}, what="data"
    )
    expect.true(
        list(errors) == ["fx"] and errors["fx"] is broken,
        f"`errors` should map \"fx\" to the ConnectionError that vendor raised, but it is {short(errors)}.",
    )


@check(
    "timings shows how long each vendor took, including one that failed",
    concept="py.async_await",
    feedback="Time each vendor separately: a `with stopwatch(...)` block around the `await` of that one "
    "source measures its wait, however many other sources are in progress. One stopwatch around the "
    "whole `gather` gives every vendor the same figure.",
)
def timings_find_the_slow_vendor(s):
    desk = Desk()
    delays = {"prices": 0.02, "fundamentals": 0.2, "news": 0.08}
    sources = {name: desk.vendor(name, delay=delay) for name, delay in delays.items()}
    sources["fx"] = desk.vendor("fx", delay=0.03, error=TimeoutError("fx timed out"))
    delays["fx"] = 0.03
    _, _, timings, _ = pull(s, sources)
    for name, delay in delays.items():
        expect.true(name in timings, f"`timings` has no entry for {name!r}. Every vendor should be timed.")
        expect.true(
            isinstance(timings[name], float) and 0.9 * delay <= timings[name] < delay + 0.15,
            f"The {name} vendor took {delay:.2f} seconds to answer, but `timings[{name!r}]` is "
            + (f"{timings[name]:.2f}." if isinstance(timings[name], float) else f"{short(timings[name])}."),
        )


@check(
    "morning_pull is an ordinary function that runs the pull and returns its result",
    concept="py.async_await",
    feedback="`asyncio.run(coroutine)` is the bridge from ordinary code: it starts an event loop, runs "
    "the coroutine to completion, closes the loop and returns the result.",
)
def morning_pull_is_plain(s):
    function = s.fn("morning_pull")
    expect.true(
        not inspect.iscoroutinefunction(function),
        "`morning_pull` should be an ordinary `def`, not `async def`: Dev's scheduler cannot await it.",
    )
    for _ in range(2):  # a scheduler calls it every morning: each call needs its own event loop
        desk = Desk()
        sources = {"prices": desk.vendor("prices"), "fx": desk.vendor("fx", error=ConnectionError("down"))}
        data, errors, timings, _ = pull(s, sources, name="morning_pull")
        expect.equal(data, {"prices": payload("prices")}, what="data")
        expect.equal(list(errors), ["fx"], what="list(errors)")
        expect.equal(list(timings), ["prices", "fx"], what="list(timings)")


@check("With no sources there is nothing to fetch and nothing goes wrong", category="edge", concept="py.async_gather")
def no_sources(s):
    data, errors, timings, _ = pull(s, {})
    expect.equal((data, errors, timings), ({}, {}, {}), what="pull_all({})")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.async_gather",
    feedback="A hidden case is a bad morning: every vendor fails, each with a different kind of "
    "exception, some at once and some after a wait. `data` must be empty, `errors` must hold each "
    "vendor's own exception in the order of `sources`, every vendor must still be timed, and the "
    "failures must still have been waited for together, not one after another.",
)
def bad_morning(s):
    desk = Desk()
    raised = {
        "prices": ConnectionError("line dropped"),
        "fx": TimeoutError("no reply"),
        "fundamentals": ValueError("malformed payload"),
        "estimates": LookupError("no such feed"),
    }
    delays = {"prices": 0.05, "fx": 0.0, "fundamentals": 0.05, "estimates": 0.05}
    sources = {name: desk.vendor(name, delay=delays[name], error=error) for name, error in raised.items()}
    data, errors, timings, elapsed = pull(s, sources)
    expect.equal(data, {}, what="data")
    expect.equal(list(errors), list(raised), what="order")
    expect.true(all(errors[name] is raised[name] for name in raised), "the wrong exceptions were recorded")
    expect.equal(list(timings), list(raised), what="order")
    expect.true(elapsed < 0.12, "the failures were not waited for together")
