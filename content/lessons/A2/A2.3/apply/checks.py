import types
import typing

from qcheck import CheckFailed, check, expect

UNIONS = (typing.Union, types.UnionType)


def the_class(s, name):
    """The player's class, with a readable failure if it is missing or is not a class."""
    if not s.has(name):
        raise CheckFailed(
            f"I could not find a class called `{name}`. Check the spelling and that it is defined at the "
            "top level of your file."
        )
    found = s.ns[name]
    if not isinstance(found, type):
        raise CheckFailed(f"`{name}` exists but is a {type(found).__name__}, not a class.")
    return found


def build(what, factory, *args, **kwargs):
    """Call a class, function or method, describing any error in the words the player would type."""
    try:
        return factory(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`.")
    return getattr(record, name)


def method(record, name, what):
    found = read(record, name, what)
    if not callable(found):
        raise CheckFailed(f"`{what}.{name}` should be a method, but it is a {type(found).__name__}.")
    return found


def cannot_set(record, name, value, what):
    """Assigning to a field of a frozen record must raise FrozenInstanceError (an AttributeError)."""
    try:
        setattr(record, name, value)
    except AttributeError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise FrozenInstanceError, but it raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(
        f"`{what}` should raise FrozenInstanceError, but the assignment went through and the record changed."
    )


def same_hint(actual, expected):
    """Compare two hints, treating Optional[X] as X | None and typing.List[X] as list[X]."""
    if actual == expected:
        return True
    actual_origin, expected_origin = typing.get_origin(actual), typing.get_origin(expected)
    if actual_origin is None or expected_origin is None:
        return False
    actual_args, expected_args = typing.get_args(actual), typing.get_args(expected)
    if len(actual_args) != len(expected_args):
        return False
    if actual_origin in UNIONS and expected_origin in UNIONS:
        return all(any(same_hint(a, e) for a in actual_args) for e in expected_args)
    if actual_origin is not expected_origin:
        return False
    return all(same_hint(a, e) for a, e in zip(actual_args, expected_args))


def hint_text(hint):
    if hint is type(None):
        return "None"
    if isinstance(hint, type) and not typing.get_args(hint):
        return hint.__name__
    return str(hint).replace("typing.", "").replace("__main__.", "")


def expect_hints(target, label, expected):
    """The annotations of a function, method or class must match the specification."""
    try:
        found = typing.get_type_hints(target)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"I could not read the hints of `{label}`: {type(exc).__name__}: {exc}") from None
    for name, hint in expected.items():
        shown = "its return value" if name == "return" else f"`{name}`"
        if name not in found:
            raise CheckFailed(f"`{label}` has no hint for {shown}. It should be `{hint_text(hint)}`.")
        if not same_hint(found[name], hint):
            raise CheckFailed(
                f"In `{label}`, {shown} is annotated `{hint_text(found[name])}`; "
                f"the specification calls for `{hint_text(hint)}`."
            )


def observation(s, *args, **kwargs):
    parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
    what = f"PriceObservation({', '.join(parts)})".replace("'", '"')
    return build(what, the_class(s, "PriceObservation"), *args, **kwargs)


def history_with(s, ticker, observations):
    history = build(f'PriceHistory("{ticker}")', the_class(s, "PriceHistory"), ticker)
    held = read(history, "observations", f'PriceHistory("{ticker}")')
    if len(held) != 0:
        raise CheckFailed(
            f'A new `PriceHistory("{ticker}")` should start with no observations, but it already holds '
            f"{len(held)}, left there by a different history. A list defined on the class, or written as a "
            "default, is one list shared by every instance."
        )
    for item in observations:
        build("history.add(observation)", method(history, "add", "history"), item)
    return history


@check("A PriceObservation holds its fields, applies its defaults and compares by value", concept="py.dataclasses")
def observation_fields(s):
    what = 'PriceObservation("2026-03-13", "HLX", 41.5)'
    close = observation(s, "2026-03-13", "HLX", 41.5)
    expect.equal(read(close, "obs_date", what), "2026-03-13", what=f"{what}.obs_date")
    expect.equal(read(close, "ticker", what), "HLX", what=f"{what}.ticker")
    expect.close(read(close, "price", what), 41.5, what=f"{what}.price")
    expect.equal(read(close, "currency", what), "USD", what=f"{what}.currency")
    expect.equal(read(close, "source", what), "vendor", what=f"{what}.source")
    sterling = observation(s, "2026-03-13", "KST", 312.0, currency="GBP")
    expect.equal(read(sterling, "currency", "the observation"), "GBP", what="the currency of a GBP observation")
    expect.true(
        close == observation(s, "2026-03-13", "HLX", 41.5),
        "Two observations built from the same values should be equal.",
    )
    expect.true(
        close != observation(s, "2026-03-13", "HLX", 41.6),
        "Observations with different prices should not be equal.",
    )


@check(
    "A PriceObservation cannot be changed after it is built",
    concept="py.immutability",
    feedback="A recorded price is a fact about the past. `frozen=True` makes every assignment to a field "
    "raise an error, which is what stops a correction being typed over the original.",
)
def observation_frozen(s):
    close = observation(s, "2026-03-13", "HLX", 41.5)
    cannot_set(close, "price", 40.9, "observation.price = 40.9")
    cannot_set(close, "source", "correction", 'observation.source = "correction"')
    expect.close(read(close, "price", "observation"), 41.5, what="observation.price after the failed assignment")


@check(
    "A price that is not above zero raises ValueError",
    category="edge",
    concept="py.dataclasses",
    feedback="A share does not close at zero or below. `__post_init__` runs after the generated `__init__` "
    "and is where a record refuses to exist in an impossible state.",
)
def observation_validates(s):
    observation_class = the_class(s, "PriceObservation")
    expect.raises(ValueError, observation_class, "2026-03-13", "HLX", 0.0, what='PriceObservation("2026-03-13", "HLX", 0.0)')
    expect.raises(ValueError, observation_class, "2026-03-13", "HLX", -41.5, what='PriceObservation("2026-03-13", "HLX", -41.5)')


@check(
    "sorted() orders observations by date, then by ticker",
    concept="py.tuples",
    feedback="`order=True` compares records as tuples of their fields, in the order the fields are "
    "declared. The first field declared is the first thing compared, so the order of the fields is the "
    "sort order.",
)
def sorts_by_date_then_ticker(s):
    orb_late = observation(s, "2026-03-12", "ORB", 18.2)
    orb_early = observation(s, "2026-03-11", "ORB", 18.6)
    hlx_late = observation(s, "2026-03-12", "HLX", 41.5)
    kdr_early = observation(s, "2026-03-11", "KDR", 7.3)
    ordered = build("sorted(observations)", sorted, [orb_late, orb_early, hlx_late, kdr_early])
    found = [(read(item, "obs_date", "an observation"), read(item, "ticker", "an observation")) for item in ordered]
    expected = [("2026-03-11", "KDR"), ("2026-03-11", "ORB"), ("2026-03-12", "HLX"), ("2026-03-12", "ORB")]
    expect.equal(found, expected, what="the (date, ticker) pairs of sorted(observations)")


@check(
    "corrected returns a new observation and leaves the original alone",
    concept="py.immutability",
    feedback="`dataclasses.replace(record, field=value)` builds a new record from an existing one with the "
    "named fields changed and everything else carried over. The original is never touched.",
)
def corrected_is_new(s):
    function = s.fn("corrected")
    original = observation(s, "2026-03-13", "KST", 312.0, currency="GBP")
    fixed = build("corrected(observation, 309.5)", function, original, 309.5)
    expect.true(
        isinstance(fixed, the_class(s, "PriceObservation")),
        f"`corrected(observation, 309.5)` should return a PriceObservation, but it returned {fixed!r}.",
    )
    expect.true(fixed is not original, "`corrected` returned the very observation it was given. Return a new one.")
    expect.close(read(fixed, "price", "the correction"), 309.5, what="corrected(observation, 309.5).price")
    expect.equal(read(fixed, "source", "the correction"), "correction", what="corrected(observation, 309.5).source")
    expect.equal(read(fixed, "obs_date", "the correction"), "2026-03-13", what="corrected(observation, 309.5).obs_date")
    expect.equal(read(fixed, "ticker", "the correction"), "KST", what="corrected(observation, 309.5).ticker")
    expect.equal(read(fixed, "currency", "the correction"), "GBP", what="corrected(observation, 309.5).currency")
    expect.close(read(original, "price", "the original"), 312.0, what="the original's price after the correction")
    expect.equal(read(original, "source", "the original"), "vendor", what="the original's source after the correction")


@check(
    "Every PriceHistory starts with its own empty list",
    concept="py.default_args",
    feedback="One list shared by every history is the mutable-default trap of A1.5. In a dataclass, "
    "`field(default_factory=list)` builds a new list for each instance.",
)
def histories_are_separate(s):
    helix = history_with(s, "HLX", [])
    orbis = history_with(s, "ORB", [])
    expect.equal(read(helix, "ticker", 'PriceHistory("HLX")'), "HLX", what='PriceHistory("HLX").ticker')
    expect.equal(read(helix, "observations", 'PriceHistory("HLX")'), [], what='PriceHistory("HLX").observations')
    build("hlx_history.add(observation)", method(helix, "add", "hlx_history"), observation(s, "2026-03-13", "HLX", 41.5))
    expect.equal(len(read(helix, "observations", "hlx_history")), 1, what="len(hlx_history.observations)")
    shared = len(read(orbis, "observations", "orb_history"))
    expect.true(
        shared == 0,
        f"Adding a price to the HLX history put {shared} observation into the ORB history as well: the two "
        "histories are sharing one list.",
    )


@check("add records observations in order, and latest returns the one with the latest date", concept="py.dataclasses")
def add_and_latest(s):
    empty = history_with(s, "HLX", [])
    expect.equal(
        build("history.latest()", method(empty, "latest", "history")),
        None,
        what='PriceHistory("HLX").latest()',
    )
    thursday = observation(s, "2026-03-12", "HLX", 41.1)
    friday = observation(s, "2026-03-13", "HLX", 41.5)
    wednesday = observation(s, "2026-03-11", "HLX", 44.0)
    history = history_with(s, "HLX", [thursday, friday, wednesday])
    recorded = read(history, "observations", "history")
    expect.true(
        list(recorded) == [thursday, friday, wednesday],
        "`history.observations` should hold the observations in the order they were added.",
    )
    newest = build("history.latest()", method(history, "latest", "history"))
    expect.true(
        newest == friday,
        f"`history.latest()` should give the observation dated 2026-03-13, but it gave {newest!r}. "
        "The latest is decided by date, not by price and not by the order of arrival.",
    )


@check(
    "add refuses an observation for a different share",
    category="edge",
    concept="py.classes",
    feedback="A price for ORB filed under HLX would value the wrong share. Compare the observation's "
    "ticker with the history's own before appending, and raise `ValueError` when they differ.",
)
def add_refuses_other_ticker(s):
    history = history_with(s, "HLX", [observation(s, "2026-03-12", "HLX", 41.1)])
    stray = observation(s, "2026-03-12", "ORB", 18.2)
    expect.raises(ValueError, method(history, "add", "hlx_history"), stray, what="hlx_history.add(orb_observation)")
    kept = len(read(history, "observations", "hlx_history"))
    expect.true(kept == 1, f"A refused observation must not be stored, but the HLX history now holds {kept} observations.")


@check(
    "Fields, parameters and return values are annotated",
    concept="py.type_hints",
    feedback="A hint follows each field or parameter after a colon, and a return type follows `->`. "
    "Something that may be missing is written `PriceObservation | None`.",
)
def annotations(s):
    observation_class = the_class(s, "PriceObservation")
    history_class = the_class(s, "PriceHistory")
    expect_hints(
        observation_class,
        "PriceObservation",
        {"obs_date": str, "ticker": str, "price": float, "currency": str, "source": str},
    )
    expect_hints(
        s.fn("corrected"),
        "corrected",
        {"observation": observation_class, "new_price": float, "return": observation_class},
    )
    expect_hints(read(history_class, "add", "PriceHistory"), "PriceHistory.add", {"observation": observation_class})
    expect_hints(
        read(history_class, "latest", "PriceHistory"),
        "PriceHistory.latest",
        {"return": observation_class | None},
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.dataclasses",
    feedback="A hidden case records a correction on the same date as the price it corrects, where the "
    "corrected price is the lower of the two, and then adds an older price afterwards. `max()` on ordered "
    "records compares every field in turn, so on an equal date and ticker it prefers the higher price. The "
    "rule in the brief is different: on the latest date, the observation added most recently wins.",
)
def correction_supersedes(s):
    function = s.fn("corrected")
    vendor = observation(s, "2026-03-13", "HLX", 41.5)
    fixed = build("corrected(...)", function, vendor, 40.9)
    older = observation(s, "2026-03-10", "HLX", 43.0)
    history = history_with(s, "HLX", [vendor, fixed, older])
    newest = build("history.latest()", method(history, "latest", "history"))
    expect.true(newest == fixed, "the correction should supersede the vendor price on the same date")
    expect.equal(len(read(history, "observations", "history")), 3, what="the number of observations kept")
    raised = build("corrected(...)", function, observation(s, "2026-03-13", "ORB", 18.2), 18.9)
    second = history_with(s, "ORB", [observation(s, "2026-03-13", "ORB", 18.2), raised])
    expect.true(
        build("history.latest()", method(second, "latest", "history")) == raised,
        "a correction that raises the price should supersede the vendor price too",
    )
