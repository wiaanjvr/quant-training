import copy
import time

from qcheck import CheckFailed, check, expect, short

PRICES = {
    ("FNM", "2026-03-31"): 101.5,
    ("FNM", "2026-02-27"): 98.25,
    ("SLP", "2026-03-31"): 48.2,
}
KEYS = {"function", "args", "kwargs", "source", "seconds"}

THREE_LAYERS = (
    "`metered(ledger, remember=False)` takes the settings and returns a decorator; the decorator takes "
    "the function and returns a wrapper; the wrapper takes the call."
)


def vendor(calls):
    """A stand-in for a vendor request. `calls` records every time the body really runs."""

    def closing_price(ticker, date="2026-03-31"):
        """Closing price of `ticker` on `date`, in the share's own currency."""
        calls.append((ticker, date))
        return PRICES[(ticker, date)]

    return closing_price


def decorator_for(s, ledger, **settings):
    factory = s.fn("metered")
    shown = ", ".join(["ledger"] + [f"{key}={value!r}" for key, value in settings.items()])
    try:
        decorator = factory(ledger, **settings)
    except Exception as exc:  # noqa: BLE001 - the player's code may raise anything
        raise CheckFailed(f"`metered({shown})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        callable(decorator),
        f"`metered({shown})` should return a decorator, but it returned {short(decorator)}. " + THREE_LAYERS,
    )
    return decorator, shown


def meter(s, ledger, function, **settings):
    """Decorate `function` with the player's metered(ledger, **settings)."""
    decorator, shown = decorator_for(s, ledger, **settings)
    return apply(decorator, function, shown)


def apply(decorator, function, shown="ledger"):
    try:
        wrapped = decorator(function)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Applying `@metered({shown})` to a function raised {type(exc).__name__}: {exc}. " + THREE_LAYERS,
            raised=type(exc).__name__,
        ) from None
    expect.true(
        callable(wrapped),
        f"The decorator returned by `metered({shown})` should return a wrapper function, but it returned "
        f"{short(wrapped)}. " + THREE_LAYERS,
    )
    return wrapped


def call(what, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def entries(ledger, count, what):
    expect.equal(len(ledger), count, what=f"the number of ledger entries after {what}")
    for entry in ledger:
        expect.true(
            isinstance(entry, dict) and set(entry) == KEYS,
            'Every ledger entry should be a dict with exactly the keys "function", "args", "kwargs", '
            f'"source" and "seconds", but one is {short(entry)}.',
        )
    return ledger


def sources(ledger):
    return [entry["source"] for entry in ledger]


@check(
    "A metered function behaves as it did: result, name and docstring",
    concept="py.functools_wraps",
    feedback="The wrapper returns exactly what the function returns, for positional and keyword "
    "arguments alike, and `@functools.wraps(func)` keeps the function's name and docstring on it. If "
    "a remembering function returns the answer to a different question, look at what its memory uses "
    "as the key: it must be the whole call.",
)
def transparent(s):
    for settings in ({}, {"remember": True}):
        wrapped = meter(s, [], vendor([]), **settings)
        shown = "remember=True" if settings else "the default settings"
        result = call('closing_price("FNM")', wrapped, "FNM")
        expect.close(result, 101.5, tol=1e-9, what=f'closing_price("FNM"), metered with {shown}')
        result = call('closing_price("FNM", date="2026-02-27")', wrapped, "FNM", date="2026-02-27")
        expect.close(result, 98.25, tol=1e-9, what=f'closing_price("FNM", date="2026-02-27"), metered with {shown}')
        expect.equal(wrapped.__name__, "closing_price", what=f"closing_price.__name__, metered with {shown}")
        expect.equal(
            wrapped.__doc__, "Closing price of `ticker` on `date`, in the share's own currency.",
            what=f"closing_price.__doc__, metered with {shown}",
        )


@check("Every call adds one entry with the function, its arguments, the source and the time", concept="py.decorators")
def ledger_entry(s):
    ledger = []
    wrapped = meter(s, ledger, vendor([]))
    what = 'closing_price("FNM", date="2026-02-27")'
    call(what, wrapped, "FNM", date="2026-02-27")
    entry = entries(ledger, 1, f"one call, {what}")[0]
    expect.equal(entry["function"], "closing_price", what='ledger[0]["function"]')
    expect.is_type(entry["args"], tuple, what='ledger[0]["args"]')
    expect.equal(entry["args"], ("FNM",), what='ledger[0]["args"]')
    expect.is_type(entry["kwargs"], dict, what='ledger[0]["kwargs"]')
    expect.equal(entry["kwargs"], {"date": "2026-02-27"}, what='ledger[0]["kwargs"]')
    expect.equal(entry["source"], "vendor", what='ledger[0]["source"]')
    expect.is_type(entry["seconds"], float, what='ledger[0]["seconds"]')
    expect.true(entry["seconds"] >= 0, f'`ledger[0]["seconds"]` should be an elapsed time, but it is {entry["seconds"]!r}.')


@check(
    "remember=True serves a repeat from memory without running the body",
    concept="py.caching",
    feedback="A remembered call must not reach the function body at all, and its ledger entry says "
    '`"memory"`. `functools.lru_cache(maxsize=None)(func)` gives one function a memory, and its '
    "`cache_info().hits` rises by one each time that memory answers.",
)
def remember_serves_repeats(s):
    calls, ledger = [], []
    wrapped = meter(s, ledger, vendor(calls), remember=True)
    results = [call('closing_price("FNM")', wrapped, "FNM") for _ in range(3)]
    results.append(call('closing_price("SLP")', wrapped, "SLP"))
    expect.seq_close(results, [101.5, 101.5, 101.5, 48.2], tol=1e-9, what="the four results")
    expect.equal(
        len(calls), 2,
        what='the number of times the body ran for closing_price("FNM") three times and closing_price("SLP") once',
    )
    entries(ledger, 4, "four calls")
    expect.equal(sources(ledger), ["vendor", "memory", "memory", "vendor"], what="the sources in the ledger")


@check(
    "Without remember=True, nothing is ever served from memory",
    concept="py.caching",
    feedback="The default protects live quotes: unless `remember` is true, the wrapper must call the "
    "function itself every time, and every successful entry says `\"vendor\"`.",
)
def default_never_remembers(s):
    for settings in ({}, {"remember": False}):
        calls, ledger = [], []
        wrapped = meter(s, ledger, vendor(calls), **settings)
        for _ in range(3):
            call('closing_price("FNM")', wrapped, "FNM")
        shown = "remember=False" if settings else "the default settings"
        expect.equal(len(calls), 3, what=f"the number of times the body ran for three identical calls, metered with {shown}")
        entries(ledger, 3, "three calls")
        expect.equal(sources(ledger), ["vendor", "vendor", "vendor"], what=f"the sources in the ledger, metered with {shown}")


@check(
    "A failed call is recorded, re-raised and not remembered",
    category="edge",
    concept="py.decorators",
    feedback="Write the ledger entry in a `finally` block so that it is written whether the call "
    "returned or raised, and let the exception continue to the caller. Only a result that was actually "
    "returned may be remembered.",
)
def failed_call(s):
    attempts, ledger = [], []

    def flaky_price(ticker):
        """A vendor request that times out the first time it is tried."""
        attempts.append(ticker)
        if len(attempts) == 1:
            raise TimeoutError("vendor did not answer")
        return 101.5

    wrapped = meter(s, ledger, flaky_price, remember=True)
    expect.raises(TimeoutError, wrapped, "FNM", what='flaky_price("FNM"), on the attempt that times out')
    entries(ledger, 1, "one failed call")
    expect.equal(ledger[0]["source"], "failed", what='ledger[0]["source"] after a call that raised')
    expect.equal(ledger[0]["function"], "flaky_price", what='ledger[0]["function"] after a call that raised')
    result = call('flaky_price("FNM"), second attempt', wrapped, "FNM")
    expect.close(result, 101.5, tol=1e-9, what='flaky_price("FNM") on the second attempt')
    call('flaky_price("FNM"), third attempt', wrapped, "FNM")
    entries(ledger, 3, "three calls")
    expect.equal(sources(ledger), ["failed", "vendor", "memory"], what="the sources in the ledger")
    expect.equal(len(attempts), 2, what="the number of times the body ran (one failure, one success, one repeat)")


@check(
    "Two functions writing to one ledger are recorded in call order under their own names",
    concept="py.decorators",
    feedback="Each use of the decorator closes over one `func`. The entry must carry that function's "
    "own `__name__`, and entries go on the end of the ledger in the order the calls happened.",
)
def shared_ledger(s):
    ledger = []

    def latest_price(ticker):
        """The price being quoted now."""
        return 100.0

    closing = meter(s, ledger, vendor([]), remember=True)
    latest = meter(s, ledger, latest_price)
    call('latest_price("FNM")', latest, "FNM")
    call('closing_price("FNM")', closing, "FNM")
    call('latest_price("FNM")', latest, "FNM")
    call('closing_price("FNM")', closing, "FNM")
    entries(ledger, 4, "four calls")
    expect.equal(
        [(entry["function"], entry["source"]) for entry in ledger],
        [("latest_price", "vendor"), ("closing_price", "vendor"), ("latest_price", "vendor"), ("closing_price", "memory")],
        what="the (function, source) pairs in the ledger",
    )


@check(
    "seconds is the elapsed time, and a remembered call costs almost nothing",
    category="efficiency",
    concept="py.caching",
    feedback="Read `time.perf_counter()` before the call and again when writing the entry; `seconds` is "
    "the difference. A call served from memory skips the body, so it should take a small fraction of "
    "the time the vendor request took.",
)
def seconds_recorded(s):
    ledger = []

    def slow_price(ticker):
        """A vendor request that takes about a twentieth of a second."""
        time.sleep(0.05)
        return 101.5

    wrapped = meter(s, ledger, slow_price, remember=True)
    call('slow_price("FNM")', wrapped, "FNM")
    call('slow_price("FNM")', wrapped, "FNM")
    entries(ledger, 2, "two calls")
    first, second = ledger[0]["seconds"], ledger[1]["seconds"]
    expect.is_type(first, float, what='ledger[0]["seconds"]')
    expect.is_type(second, float, what='ledger[1]["seconds"]')
    expect.true(
        0.04 <= first <= 1.0,
        f"A vendor request that sleeps for 0.05 seconds was recorded as taking {first:.4f} seconds.",
    )
    expect.true(
        0 <= second < first / 2,
        f"The repeat was recorded as taking {second:.4f} seconds against {first:.4f} for the vendor "
        "request. A remembered call should not run the body.",
    )


@check(
    "billable counts the vendor requests per function and leaves the ledger alone",
    concept="py.pure_functions",
    feedback="`billable` reads the ledger and returns a new dict. Give every function name an entry "
    "starting at 0, add one for each `\"vendor\"` entry, and change nothing in the ledger itself.",
)
def billable_counts(s):
    def entry(function, source):
        return {"function": function, "args": ("FNM",), "kwargs": {}, "source": source, "seconds": 0.01}

    ledger = [
        entry("closing_price", "vendor"),
        entry("latest_price", "vendor"),
        entry("closing_price", "memory"),
        entry("fx_rate", "failed"),
        entry("latest_price", "vendor"),
        entry("closing_price", "vendor"),
        entry("latest_price", "vendor"),
        entry("closing_price", "memory"),
    ]
    result = s.expect_no_mutation("billable", ledger)
    expect.equal(
        result, {"closing_price": 2, "latest_price": 3, "fx_rate": 0},
        what="billable(ledger) for 2 + 3 vendor requests and a function whose only call failed",
    )
    expect.equal(s.call("billable", []), {}, what="billable([])")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.closures",
    feedback="A hidden case applies one decorator, the result of a single `metered(...)` call, to two "
    "different functions and calls both with the same arguments; it also decorates the same function "
    "twice and uses two ledgers at once. Where a variable is created decides who shares it. A memory "
    "created in the outer layer is shared by every function that decorator touches, so one function "
    "answers for another. Create it in the layer that receives `func`, and write only to the ledger "
    "that this decorator was given.",
)
def separate_memories(s):
    ledger = []
    decorator, _ = decorator_for(s, ledger, remember=True)

    def closing_price(ticker):
        return 101.5

    def dividend_per_share(ticker):
        return 0.95

    price = apply(decorator, closing_price)
    dividend = apply(decorator, dividend_per_share)
    expect.close(call("the first function", price, "FNM"), 101.5, tol=1e-9, what="the first function's result")
    expect.close(call("the second function", dividend, "FNM"), 0.95, tol=1e-9, what="the second function's result")
    expect.close(call("the first function", price, "FNM"), 101.5, tol=1e-9, what="the first function's result")
    expect.close(call("the second function", dividend, "FNM"), 0.95, tol=1e-9, what="the second function's result")
    entries(ledger, 4, "four calls")
    expect.equal(
        [(entry["function"], entry["source"]) for entry in ledger],
        [("closing_price", "vendor"), ("dividend_per_share", "vendor"), ("closing_price", "memory"), ("dividend_per_share", "memory")],
        what="the ledger",
    )

    calls, first_ledger, second_ledger = [], [], []
    shared_body = vendor(calls)
    first = meter(s, first_ledger, shared_body, remember=True)
    second = meter(s, second_ledger, shared_body, remember=True)
    call("the function", first, "SLP")
    call("the function", second, "SLP")
    call("the function", first, "SLP")
    expect.equal(sources(entries(first_ledger, 2, "two calls")), ["vendor", "memory"], what="the first ledger")
    expect.equal(sources(entries(second_ledger, 1, "one call")), ["vendor"], what="the second ledger")
    expect.equal(len(calls), 2, what="the number of times the body ran")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.caching",
    feedback="A hidden case repeats calls that differ only in a keyword argument, and remembers "
    "functions whose correct answer is None or zero. The whole call is the key: two calls with "
    "different keyword arguments are different requests. And a remembered answer is an answer even "
    "when it is falsy, so do not use the value itself to decide whether something was remembered. "
    "`lru_cache` gets both right.",
)
def keys_and_falsy_answers(s):
    calls, ledger = [], []
    wrapped = meter(s, ledger, vendor(calls), remember=True)
    expect.close(call("the function", wrapped, "FNM", date="2026-03-31"), 101.5, tol=1e-9, what="the result")
    expect.close(call("the function", wrapped, "FNM", date="2026-02-27"), 98.25, tol=1e-9, what="the result")
    expect.close(call("the function", wrapped, "FNM", date="2026-03-31"), 101.5, tol=1e-9, what="the result")
    expect.equal(sources(entries(ledger, 3, "three calls")), ["vendor", "vendor", "memory"], what="the sources")
    expect.equal(ledger[1]["kwargs"], {"date": "2026-02-27"}, what="the recorded keyword arguments")

    runs, quiet_ledger = [], []

    def dividend_declared(ticker):
        runs.append(ticker)
        return None

    def accrued_interest():
        runs.append("accrued")
        return 0.0

    no_dividend = meter(s, quiet_ledger, dividend_declared, remember=True)
    nothing_accrued = meter(s, quiet_ledger, accrued_interest, remember=True)
    for _ in range(2):
        expect.true(call("the function", no_dividend, "HLD") is None, "A remembered answer of None should come back as None.")
        result = call("the function", nothing_accrued)
        expect.true(result == 0.0 and isinstance(result, float), f"A remembered answer of 0.0 came back as {short(result)}.")
    expect.equal(runs, ["HLD", "accrued"], what="the calls that reached the function bodies")
    expect.equal(
        sources(entries(quiet_ledger, 4, "four calls")), ["vendor", "vendor", "memory", "memory"], what="the sources"
    )
    expect.equal(quiet_ledger[1]["args"], (), what="the recorded positional arguments")
    expect.equal(s.call("billable", copy.deepcopy(quiet_ledger)), {"dividend_declared": 1, "accrued_interest": 1}, what="the billable counts")
