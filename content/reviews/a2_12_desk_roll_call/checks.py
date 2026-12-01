import asyncio
import inspect
import time

from qcheck import CheckFailed, check, expect

DESKS = ["equities", "rates", "credit", "currencies", "commodities", "structured"]
EXPOSURE = {"equities": 412.5, "rates": 0.0, "credit": 88.25, "currencies": -37.5, "commodities": 14.0, "structured": 251.75}


class Systems:
    """The desks' risk systems, simulated, recording how they were asked."""

    def __init__(self, delay=0.02, delays=None, silent=()):
        self.delay = delay
        self.delays = delays or {}
        self.silent = set(silent)
        self.asked = []
        self.active = 0
        self.peak = 0
        self.cancelled = []
        self.returned = False
        self.in_flight_at_return = 0

    async def __call__(self, desk):
        self.asked.append(desk)
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(3.0 if desk in self.silent else self.delays.get(desk, self.delay))
            return EXPOSURE[desk]
        except asyncio.CancelledError:
            if not self.returned:
                self.cancelled.append(desk)
            raise
        finally:
            self.active -= 1

    def mark_returned(self):
        self.returned = True
        self.in_flight_at_return = self.active


def call(s, desks, systems, timeout, budget=1.5):
    """Run the player's roll_call on a fresh event loop; return (result, seconds)."""
    function = s.fn("roll_call")
    what = f"roll_call(desks, ask, {timeout})"
    expect.true(
        inspect.iscoroutinefunction(function),
        "`roll_call` should be a coroutine function. Define it with `async def`.",
    )

    async def runner():
        try:
            async with asyncio.timeout(budget) as scope:
                result = await function(list(desks), systems, timeout)
        except TimeoutError:
            if scope.expired():
                raise CheckFailed(
                    f"`await {what}` had not finished after {budget:g} seconds. It is still waiting for a "
                    "desk that will not answer."
                ) from None
            raise
        systems.mark_returned()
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


@check(
    "Every desk's exposure is returned, in the order of desks",
    concept="py.async_gather",
    feedback="`gather` returns results in the order of its arguments, whichever desk answers first. "
    "Pair them with the desks in that order.",
)
def everyone_answers(s):
    delays = {desk: 0.05 - 0.007 * index for index, desk in enumerate(DESKS)}
    systems = Systems(delays=delays)
    result, _ = call(s, DESKS, systems, 0.5)
    expect.equal(result, dict(EXPOSURE), what="await roll_call(desks, ask, 0.5)")
    expect.equal(list(result), DESKS, what="list(await roll_call(desks, ask, 0.5))")
    expect.equal(sorted(systems.asked), sorted(DESKS), what="the desks that were asked")


@check(
    "The desks are asked at once: six 0.05-second answers take far less than 0.30 seconds",
    category="efficiency",
    concept="py.async_gather",
    feedback="Awaiting each desk in a loop asks them one after another. Create a coroutine for every "
    "desk and hand them all to `asyncio.gather`.",
)
def asked_together(s):
    systems = Systems(delay=0.05)
    _, elapsed = call(s, DESKS, systems, 0.5)
    expect.true(
        systems.peak >= 2 and elapsed < 0.22,
        f"Six desks of 0.05 seconds took {elapsed:.2f} seconds, with at most {systems.peak} being waited on "
        "at once. One after another takes 0.30 seconds; together they take about 0.05.",
    )


@check(
    "A desk that does not answer in time maps to None and its request is cancelled",
    category="edge",
    concept="py.async_gather",
    feedback="`asyncio.wait_for(ask(desk), timeout)` cancels the request at the deadline and raises "
    "`TimeoutError`. Catch that for the one desk and return `None`. Each desk needs its own `wait_for`: "
    "one timeout around the whole `gather` loses the answers that did arrive.",
)
def slow_desk(s):
    systems = Systems(silent={"credit"})
    result, elapsed = call(s, DESKS, systems, 0.12)
    expected = dict(EXPOSURE)
    expected["credit"] = None
    expect.equal(result, expected, what="await roll_call(desks, ask, 0.12)")
    expect.true(elapsed < 0.6, f"With a timeout of 0.12 seconds the roll call took {elapsed:.2f} seconds.")
    expect.true(
        "credit" in systems.cancelled and systems.in_flight_at_return == 0,
        "The request to the credit desk was still running when `roll_call` returned. A request that is "
        "given up on must be cancelled.",
    )


@check(
    "An answer of zero is an answer, and silence from every desk gives None for every desk",
    category="edge",
    concept="py.async_gather",
    feedback="Only a timeout means `None`. A desk that answers 0.0 has a flat book, which is a real "
    "exposure: test for the timeout itself, not for a value that happens to be falsy.",
)
def zero_is_not_silence(s):
    result, _ = call(s, ["rates", "equities"], Systems(), 0.5)
    expect.equal(result, {"rates": 0.0, "equities": 412.5}, what="await roll_call(desks, ask, 0.5)")
    result, elapsed = call(s, DESKS[:3], Systems(silent=DESKS[:3]), 0.05)
    expect.equal(result, {desk: None for desk in DESKS[:3]}, what="await roll_call(desks, ask, 0.05)")
    expect.true(elapsed < 0.5, f"Three silent desks with a timeout of 0.05 seconds took {elapsed:.2f} seconds.")


@check("No desks, no answers", category="edge", concept="py.async_gather")
def nobody_to_ask(s):
    result, _ = call(s, [], Systems(), 0.5)
    expect.equal(result, {}, what="await roll_call([], ask, 0.5)")
