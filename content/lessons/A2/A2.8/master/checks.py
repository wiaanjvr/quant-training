from qcheck import CheckFailed, check, expect

BOOK = {"HLX": 84.20, "ORB": 51.75, "VHG": 23.40}
POSITIONS = {"HLX": 15_000, "ORB": 42_000, "VHG": 60_000}

RESTORE = (
    "Save the contents of the price book before changing anything, and put them back in `finally`, so "
    "that the restore runs on every way out of the block. Restore the saved values themselves: dividing "
    "a shock back out leaves a price a few binary digits away from where it started."
)


class Crash(Exception):
    """The error the checks raise on purpose."""


def manager(s, what, name, *args):
    """Build one of the player's context managers, with a readable failure if it is not one."""
    function = s.fn(name)
    try:
        made = function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not (hasattr(made, "__enter__") and hasattr(made, "__exit__")):
        raise CheckFailed(
            f"`{what}` gave {made!r}, which cannot be used in a `with` statement. A context manager is an "
            "object with `__enter__` and `__exit__`, or a generator function under `@contextmanager`."
        )
    return made


def call(s, what, name, *args):
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def unchanged(prices, when):
    expect.true(
        prices == BOOK,
        f"{when}, the price book should be exactly {BOOK}, but it is {prices}.",
    )


def split(result, what):
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return the pair `(values, failures)`, but it returned {result!r}.",
    )
    values, failures = result
    expect.is_type(values, dict, what=f"the values from {what}")
    expect.is_type(failures, list, what=f"the failures from {what}")
    return values, [tuple(item) if isinstance(item, (list, tuple)) else item for item in failures]


@check("shocked: inside the block the price book carries the shocked prices", concept="py.contextlib")
def shock_applies(s):
    prices = dict(BOOK)
    what = 'shocked(prices, {"HLX": -0.30, "VHG": 0.10})'
    seen = {}
    try:
        with manager(s, what, "shocked", prices, {"HLX": -0.30, "VHG": 0.10}) as book:
            seen["same"] = book is prices
            seen["inside"] = dict(prices)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what} as book:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(seen.get("same"), f"`with {what} as book:` should give the block `prices` itself, the same dict.")
    expect.close(seen["inside"].get("HLX"), 84.20 * 0.70, tol=1e-9, what='prices["HLX"] inside the block')
    expect.close(seen["inside"].get("VHG"), 23.40 * 1.10, tol=1e-9, what='prices["VHG"] inside the block')
    expect.close(seen["inside"].get("ORB"), 51.75, tol=1e-12, what='prices["ORB"] inside the block')
    expect.equal(sorted(seen["inside"]), ["HLX", "ORB", "VHG"], what="the tickers in the price book inside the block")


@check("shocked: after the block the price book is exactly as it was", concept="py.contextlib", feedback=RESTORE)
def shock_restores(s):
    prices = dict(BOOK)
    what = 'shocked(prices, {"HLX": -0.30, "ORB": -0.30, "VHG": 0.10})'
    try:
        with manager(s, what, "shocked", prices, {"HLX": -0.30, "ORB": -0.30, "VHG": 0.10}):
            pass
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what}:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    unchanged(prices, f"After `with {what}:` finished")


@check(
    "shocked: the price book is restored when the block raises, and the error still reaches the caller",
    category="edge",
    concept="py.context_managers",
    feedback="This is last quarter's incident: the stress test failed half-way and the shocked prices "
    "stayed in the live book. " + RESTORE,
)
def shock_restores_on_error(s):
    prices = dict(BOOK)
    what = 'shocked(prices, {"HLX": -0.30})'
    error = Crash("the valuation failed")
    try:
        with manager(s, what, "shocked", prices, {"HLX": -0.30}):
            raise error
    except Crash as caught:
        expect.true(caught is error, "A different error came out of the block than the one raised inside it.")
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"The block raised Crash, but what came out was {type(exc).__name__}: {exc}") from None
    else:
        raise CheckFailed(
            f"An error raised inside `with {what}:` vanished. `shocked` restores the prices; it does not "
            "decide that a failed stress test succeeded."
        )
    unchanged(prices, f"After the block inside `with {what}:` raised")


@check(
    "shocked: a shock to a ticker with no price is refused, and nothing is changed",
    category="edge",
    concept="py.exceptions",
    feedback="A scenario must be applied completely or not at all. If the shocks are applied one by one "
    "and the unknown ticker is discovered half-way, the earlier ones are already in the live book and "
    "nothing will undo them, because a context manager whose entry fails never reaches its exit. Check "
    "every ticker before changing any price.",
)
def shock_unknown_ticker(s):
    prices = dict(BOOK)
    what = 'shocked(prices, {"HLX": -0.30, "KDR": 0.25})'
    entered = False
    try:
        with s.fn("shocked")(prices, {"HLX": -0.30, "KDR": 0.25}):
            entered = True
    except KeyError:
        pass
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"KDR has no price, so entering `with {what}:` should raise KeyError, but it raised "
            f"{type(exc).__name__}: {exc}"
        ) from None
    else:
        raise CheckFailed(f"KDR has no price, but `with {what}:` did not raise KeyError.")
    expect.true(not entered, "The block ran even though the scenario could not be applied.")
    unchanged(prices, "After a scenario was refused")


@check("tolerating: the named kind of error is recorded and swallowed", concept="py.context_managers")
def tolerating_swallows(s):
    failures = []
    what = 'tolerating(KeyError, failures, "KDR takeover")'
    reached = False
    try:
        with manager(s, what, "tolerating", KeyError, failures, "KDR takeover"):
            raise KeyError("KDR")
        reached = True
    except CheckFailed:
        raise
    except KeyError:
        raise CheckFailed(
            f"A KeyError raised inside `with {what}:` came out of the block. The exit of the context manager "
            "decides: a true return value from `__exit__` swallows the exception."
        ) from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what}:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(reached, "Execution did not continue after the block.")
    expect.equal(
        [tuple(item) if isinstance(item, (list, tuple)) else item for item in failures],
        [("KDR takeover", "KeyError")],
        what="failures",
    )


@check(
    "tolerating: any other error passes through, and a block that succeeds records nothing",
    category="edge",
    concept="py.exceptions",
    feedback="`__exit__` receives the type of the exception, or None when the block succeeded. Return a "
    "true value only when that type is the tolerated one or a subclass of it. Returning True "
    "unconditionally, or catching `Exception`, hides defects along with the failures you meant to allow.",
)
def tolerating_is_narrow(s):
    failures = []
    what = 'tolerating(KeyError, failures, "equities down 30%")'
    try:
        with manager(s, what, "tolerating", KeyError, failures, "equities down 30%"):
            pass
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what}:` raised {type(exc).__name__}: {exc} around a block that did nothing.") from None
    expect.equal(failures, [], what="failures after a block that succeeded")
    for error in (Crash("the valuation failed"), TypeError("unsupported operand")):
        try:
            with manager(s, what, "tolerating", KeyError, failures, "equities down 30%"):
                raise error
        except type(error) as caught:
            expect.true(caught is error, "A different error came out of the block than the one raised inside it.")
        except CheckFailed:
            raise
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"The block raised {type(error).__name__}, but what came out was {type(exc).__name__}: {exc}"
            ) from None
        else:
            raise CheckFailed(
                f"A {type(error).__name__} raised inside `with {what}:` was swallowed. Only KeyError was to be tolerated."
            )
        expect.equal(failures, [], what=f"failures after a {type(error).__name__} passed through")


@check("run_stress: the value of the book under each scenario, with the price book left as it was", category="numerical", concept="py.contextlib")
def stress_values(s):
    prices = dict(BOOK)
    scenarios = [
        ("equities down 30%", {"HLX": -0.30, "ORB": -0.30, "VHG": -0.30}),
        ("HLX profit warning", {"HLX": -0.40}),
        ("no change", {}),
    ]
    what = "run_stress(prices, positions, three_scenarios)"
    values, failures = split(call(s, what, "run_stress", prices, dict(POSITIONS), scenarios), what)
    expect.equal(sorted(values), ["HLX profit warning", "equities down 30%", "no change"], what=f"the scenario names in the values from {what}")
    expect.close(values["equities down 30%"], 3_388_350.0, tol=1e-6, what='values["equities down 30%"]')
    expect.close(values["HLX profit warning"], 4_335_300.0, tol=1e-6, what='values["HLX profit warning"]')
    expect.close(values["no change"], 4_840_500.0, tol=1e-6, what='values["no change"]')
    expect.equal(failures, [], what=f"the failures from {what}")
    unchanged(prices, f"After `{what}` returned")


@check(
    "run_stress: a scenario that names an unpriced ticker is recorded and skipped, and the rest still run",
    category="edge",
    concept="py.context_managers",
    feedback="The KeyError here is raised while entering `shocked`, before the block starts. In "
    "`with first(...), second(...):` the managers are entered left to right and behave like nested "
    "blocks, so an error from entering the second is seen by the first, and not the other way round.",
)
def stress_bad_scenario(s):
    prices = dict(BOOK)
    scenarios = [
        ("HLX profit warning", {"HLX": -0.40}),
        ("KDR takeover", {"ORB": -0.05, "KDR": 0.25}),
        ("equities down 30%", {"HLX": -0.30, "ORB": -0.30, "VHG": -0.30}),
    ]
    what = "run_stress(prices, positions, scenarios_with_one_unpriced_ticker)"
    values, failures = split(call(s, what, "run_stress", prices, dict(POSITIONS), scenarios), what)
    expect.equal(failures, [("KDR takeover", "KeyError")], what=f"the failures from {what}")
    expect.equal(sorted(values), ["HLX profit warning", "equities down 30%"], what=f"the scenario names in the values from {what}")
    expect.close(values["equities down 30%"], 3_388_350.0, tol=1e-6, what='values["equities down 30%"]')
    unchanged(prices, f"After `{what}` returned")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.contextlib",
    feedback="A hidden case lets the block add, delete and overwrite entries in the price book, nests one "
    "`shocked` block inside another, lets an inner scenario be refused or fail while an outer one is "
    "active, and applies a scenario with no shocks. Every exit must put back exactly what its own entry "
    "found: the same dict object, the same keys, the same values. A restore that only reverses its own "
    "arithmetic, or that rebinds a name to a new dict, does not survive this.",
)
def exact_and_nested(s):
    shocked = s.fn("shocked")
    prices = dict(BOOK)
    with shocked(prices, {"HLX": -0.30}):
        del prices["ORB"]
        prices["KDR"] = 112.60
        prices["VHG"] = 0.0
    unchanged(prices, "afterwards")

    with shocked(prices, {"HLX": -0.50}):
        outer = dict(prices)
        expect.close(prices["HLX"], 42.10, tol=1e-9, what="the price")
        with shocked(prices, {"HLX": -0.50, "ORB": 0.10}):
            expect.close(prices["HLX"], 21.05, tol=1e-9, what="the price")
            expect.close(prices["ORB"], 56.925, tol=1e-9, what="the price")
        expect.true(prices == outer, "inner exit did not restore the outer scenario")
        try:
            with shocked(prices, {"VHG": -0.10, "PYR": -0.10}):
                raise CheckFailed("entered")
        except KeyError:
            pass
        expect.true(prices == outer, "a refused inner scenario changed the outer one")
        try:
            with shocked(prices, {"VHG": -1.0}):
                expect.close(prices["VHG"], 0.0, tol=1e-12, what="the price")
                raise Crash("stop")
        except Crash:
            pass
        expect.true(prices == outer, "a failed inner block changed the outer scenario")
    unchanged(prices, "afterwards")

    with shocked(prices, {}) as book:
        expect.true(book is prices and prices == BOOK, "an empty scenario changed the book")
    unchanged(prices, "afterwards")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.exceptions",
    feedback="A hidden case passes the scenarios as a generator, runs a batch in which every scenario "
    "fails and one with no scenarios at all, tolerates a family of errors through a parent type, and "
    "plants a defect that raises an error other than KeyError in the middle of a run. The defect must "
    "come out of `run_stress`, nothing may be recorded for it, and the price book must be as it was all "
    "the same. Tolerating a type means tolerating its subclasses, and nothing else.",
)
def defects_and_generators(s):
    prices = dict(BOOK)
    run_stress = s.fn("run_stress")
    tolerating = s.fn("tolerating")

    def scenarios():
        yield "first", {"HLX": 0.10}
        yield "second", {"TMS": -0.20}
        yield "third", {"VHG": -0.50}

    values, failures = split(run_stress(prices, dict(POSITIONS), scenarios()), "run_stress(...)")
    expect.equal(failures, [("second", "KeyError")], what="the failures")
    expect.equal(sorted(values), ["first", "third"], what="the names")
    expect.close(values["first"], 4_966_800.0, tol=1e-6, what="the value")
    expect.close(values["third"], 4_138_500.0, tol=1e-6, what="the value")
    unchanged(prices, "afterwards")

    values, failures = split(run_stress(prices, dict(POSITIONS), iter([("a", {"KDR": 0.1}), ("b", {"PYR": 0.1})])), "run_stress(...)")
    expect.equal((values, failures), ({}, [("a", "KeyError"), ("b", "KeyError")]), what="the result")
    values, failures = split(run_stress(prices, dict(POSITIONS), iter([])), "run_stress(...)")
    expect.equal((values, failures), ({}, []), what="the result")

    broken = {"HLX": 15_000, "ORB": None, "VHG": 60_000}
    try:
        run_stress(prices, broken, iter([("first", {"HLX": 0.10}), ("second", {"VHG": -0.5})]))
    except TypeError:
        pass
    else:
        raise CheckFailed("a defect was hidden")
    unchanged(prices, "afterwards")

    failures = []
    with tolerating(LookupError, failures, "family"):
        raise KeyError("KDR")
    with tolerating(LookupError, failures, "family"):
        raise IndexError("no such row")
    expect.equal([tuple(item) for item in failures], [("family", "KeyError"), ("family", "IndexError")], what="the failures")
    try:
        with tolerating(KeyError, failures, "narrow"):
            raise LookupError("parent type")
    except LookupError:
        pass
    else:
        raise CheckFailed("a parent type was swallowed")
    expect.equal(len(failures), 2, what="the number of failures")
