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


def trade(s, *args, **kwargs):
    parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
    what = f"Trade({', '.join(parts)})".replace("'", '"')
    return build(what, the_class(s, "Trade"), *args, **kwargs)


def blotter_with(s, trades):
    blotter = build("Blotter()", the_class(s, "Blotter"))
    held = build("blotter.current()", method(blotter, "current", "blotter"))
    if isinstance(held, list) and held:
        raise CheckFailed(
            f"A new `Blotter()` should start empty, but it already holds {len(held)} trade(s) booked in a "
            "different blotter. Storage defined on the class, or written as a default, is shared by every "
            "instance."
        )
    for item in trades:
        build("blotter.book(trade)", method(blotter, "book", "blotter"), item)
    return blotter


def ask(blotter, name, *args, **kwargs):
    parts = [repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()]
    what = f"blotter.{name}({', '.join(parts)})".replace("'", '"')
    return build(what, method(blotter, name, "blotter"), *args, **kwargs)


def versions_of(trades, what):
    expect.is_type(trades, list, what=what)
    return [(read(item, "trade_id", "a trade"), read(item, "version", "a trade")) for item in trades]


@check(
    "A Trade applies its defaults, compares by value, knows its signed quantity and cannot be changed",
    concept="py.immutability",
    feedback="A trade is a fact about the past. A frozen dataclass gives it named fields, equality by "
    "value and protection from assignment; a value derived from the fields is a property, not a field.",
)
def trade_record(s):
    what = 'Trade("T1", "HLX", "BUY", 500, 41.5)'
    purchase = trade(s, "T1", "HLX", "BUY", 500, 41.5)
    expect.equal(read(purchase, "trade_id", what), "T1", what=f"{what}.trade_id")
    expect.equal(read(purchase, "side", what), "BUY", what=f"{what}.side")
    expect.equal(read(purchase, "quantity", what), 500, what=f"{what}.quantity")
    expect.close(read(purchase, "price", what), 41.5, what=f"{what}.price")
    expect.equal(read(purchase, "currency", what), "USD", what=f"{what}.currency")
    expect.equal(read(purchase, "version", what), 1, what=f"{what}.version")
    expect.true(purchase == trade(s, "T1", "HLX", "BUY", 500, 41.5), "Two trades built from the same values should be equal.")
    signed = read(purchase, "signed_quantity", what)
    expect.true(
        not callable(signed),
        "`trade.signed_quantity` should be read like a field, without brackets. Make it a property.",
    )
    expect.equal(signed, 500, what=f"{what}.signed_quantity")
    sale = trade(s, "T2", "ORB", "SELL", 200, 18.2, currency="GBP")
    expect.equal(read(sale, "signed_quantity", "the sale"), -200, what='Trade("T2", "ORB", "SELL", 200, 18.2).signed_quantity')
    expect.equal(read(sale, "currency", "the sale"), "GBP", what="the currency of a trade booked in GBP")
    cannot_set(purchase, "quantity", 300, "trade.quantity = 300")
    expect.equal(read(purchase, "quantity", what), 500, what="trade.quantity after the failed assignment")


@check(
    "An impossible trade cannot be built",
    category="edge",
    concept="py.dataclasses",
    feedback="The hint `Literal[\"BUY\", \"SELL\"]` documents the two legal sides but does not enforce "
    "them, and `int` does not enforce a positive quantity. Both rules, and the one for price, have to be "
    "checked in `__post_init__`.",
)
def trade_validates(s):
    trade_class = the_class(s, "Trade")
    expect.raises(ValueError, trade_class, "T1", "HLX", "buy", 500, 41.5, what='Trade("T1", "HLX", "buy", 500, 41.5)')
    expect.raises(ValueError, trade_class, "T1", "HLX", "HOLD", 500, 41.5, what='Trade("T1", "HLX", "HOLD", 500, 41.5)')
    expect.raises(ValueError, trade_class, "T1", "HLX", "BUY", 0, 41.5, what='Trade("T1", "HLX", "BUY", 0, 41.5)')
    expect.raises(ValueError, trade_class, "T1", "HLX", "SELL", -200, 41.5, what='Trade("T1", "HLX", "SELL", -200, 41.5)')
    expect.raises(ValueError, trade_class, "T1", "HLX", "BUY", 500, 0.0, what='Trade("T1", "HLX", "BUY", 500, 0.0)')
    expect.raises(ValueError, trade_class, "T1", "HLX", "BUY", 500, -41.5, what='Trade("T1", "HLX", "BUY", 500, -41.5)')


@check("book records new trades, and refuses a trade_id it already holds", concept="py.dataclasses")
def book_and_current(s):
    helix = trade(s, "T1", "HLX", "BUY", 500, 41.5)
    orbis = trade(s, "T2", "ORB", "SELL", 200, 18.2)
    blotter = blotter_with(s, [helix, orbis])
    current = ask(blotter, "current")
    expect.equal(versions_of(current, "blotter.current()"), [("T1", 1), ("T2", 1)], what="the (trade_id, version) pairs of blotter.current()")
    history = ask(blotter, "history", "T1")
    expect.is_type(history, list, what='blotter.history("T1")')
    expect.true(history == [helix], '`blotter.history("T1")` should be a list holding the one version of T1 that was booked.')
    duplicate = trade(s, "T1", "KDR", "BUY", 50, 7.3)
    expect.raises(ValueError, method(blotter, "book", "blotter"), duplicate, what="booking a second trade with the trade_id T1")
    after = ask(blotter, "current")
    expect.true(after == [helix, orbis], "A refused booking must leave the blotter exactly as it was.")


@check(
    "amend records the next version, returns it and leaves earlier versions alone",
    concept="py.immutability",
    feedback="An amendment is a new fact, not an edit. `dataclasses.replace` builds the successor from the "
    "latest version with only the named fields changed; the blotter then keeps both.",
)
def amend_adds_version(s):
    helix = trade(s, "T1", "HLX", "BUY", 500, 41.5)
    orbis = trade(s, "T2", "ORB", "SELL", 200, 18.2)
    blotter = blotter_with(s, [helix, orbis])
    what = 'blotter.amend("T1", quantity=300)'
    second = ask(blotter, "amend", "T1", quantity=300)
    expect.true(isinstance(second, the_class(s, "Trade")), f"`{what}` should return the new Trade, but it returned {second!r}.")
    expect.equal(read(second, "version", what), 2, what=f"{what}.version")
    expect.equal(read(second, "quantity", what), 300, what=f"{what}.quantity")
    expect.close(read(second, "price", what), 41.5, what=f"{what}.price")
    expect.equal(read(second, "ticker", what), "HLX", what=f"{what}.ticker")
    expect.equal(read(helix, "quantity", "version 1"), 500, what="the quantity of version 1 after the amendment")
    history = ask(blotter, "history", "T1")
    expect.true(history == [helix, second], '`blotter.history("T1")` should hold version 1 and then version 2, both intact.')
    third = ask(blotter, "amend", "T1", price=41.25)
    expect.equal(read(third, "version", "the next amendment"), 3, what='blotter.amend("T1", price=41.25).version')
    expect.equal(read(third, "quantity", "the next amendment"), 300, what='blotter.amend("T1", price=41.25).quantity')
    expect.close(read(third, "price", "the next amendment"), 41.25, what='blotter.amend("T1", price=41.25).price')
    current = ask(blotter, "current")
    expect.equal(
        versions_of(current, "blotter.current()"),
        [("T1", 3), ("T2", 1)],
        what="the (trade_id, version) pairs of blotter.current() after two amendments",
    )


@check(
    "An unknown trade_id raises KeyError",
    category="edge",
    concept="py.classes",
    feedback="Asking for a trade the blotter has never seen is the caller's mistake and should be loud. "
    "Looking up a missing key in a dict with square brackets raises exactly the right error.",
)
def unknown_ids(s):
    blotter = blotter_with(s, [trade(s, "T1", "HLX", "BUY", 500, 41.5)])
    expect.raises(KeyError, method(blotter, "amend", "blotter"), "T9", quantity=100, what='blotter.amend("T9", quantity=100)')
    expect.raises(KeyError, method(blotter, "history", "blotter"), "T9", what='blotter.history("T9")')


@check(
    "position nets purchases against sales, using only the current versions",
    concept="py.dataclasses",
    feedback="Only the latest version of each trade counts towards a position. Adding up every version "
    "counts an amended trade more than once.",
)
def position_from_current(s):
    blotter = blotter_with(
        s,
        [
            trade(s, "T1", "HLX", "BUY", 500, 41.5),
            trade(s, "T2", "ORB", "SELL", 200, 18.2),
            trade(s, "T3", "HLX", "SELL", 120, 42.0),
        ],
    )
    expect.equal(ask(blotter, "position", "HLX"), 380, what='blotter.position("HLX")')
    expect.equal(ask(blotter, "position", "ORB"), -200, what='blotter.position("ORB")')
    expect.equal(ask(blotter, "position", "KDR"), 0, what='blotter.position("KDR")')
    ask(blotter, "amend", "T1", quantity=300)
    expect.equal(ask(blotter, "position", "HLX"), 180, what='blotter.position("HLX") after T1 is amended to 300 shares')


@check(
    "Fields, parameters and return values are annotated as specified",
    concept="py.type_hints",
    feedback="`Literal[\"BUY\", \"SELL\"]` comes from `typing`. A value that may be left out is annotated "
    "`int | None` or `float | None` and given a default of `None`. A method that returns a list of trades "
    "is annotated `-> list[Trade]`.",
)
def annotations(s):
    trade_class = the_class(s, "Trade")
    blotter_class = the_class(s, "Blotter")
    expect_hints(
        trade_class,
        "Trade",
        {
            "trade_id": str,
            "ticker": str,
            "side": typing.Literal["BUY", "SELL"],
            "quantity": int,
            "price": float,
            "currency": str,
            "version": int,
        },
    )
    signed = trade_class.__dict__.get("signed_quantity")
    if isinstance(signed, property) and signed.fget is not None:
        expect_hints(signed.fget, "Trade.signed_quantity", {"return": int})
    expect_hints(read(blotter_class, "book", "Blotter"), "Blotter.book", {"trade": trade_class})
    expect_hints(
        read(blotter_class, "amend", "Blotter"),
        "Blotter.amend",
        {"trade_id": str, "quantity": int | None, "price": float | None, "return": trade_class},
    )
    expect_hints(read(blotter_class, "history", "Blotter"), "Blotter.history", {"trade_id": str, "return": list[trade_class]})
    expect_hints(read(blotter_class, "current", "Blotter"), "Blotter.current", {"return": list[trade_class]})
    expect_hints(read(blotter_class, "position", "Blotter"), "Blotter.position", {"ticker": str, "return": int})


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.immutability",
    feedback="A hidden case asks for amendments that would produce an impossible trade, including an "
    "amendment to zero. `None` means that no value was supplied; zero is a value, and `if quantity:` "
    "cannot tell the two apart, so test with `is None`. A refused amendment must raise `ValueError` and "
    "leave no trace: no extra version in the history, and no gap in the version numbers of the next "
    "sound amendment. Build the new version before you store it.",
)
def refused_amendments_leave_no_trace(s):
    first = trade(s, "T1", "HLX", "BUY", 500, 41.5)
    blotter = blotter_with(s, [first])
    amend = method(blotter, "amend", "blotter")
    expect.raises(ValueError, amend, "T1", quantity=0, what="an amendment to zero shares")
    expect.raises(ValueError, amend, "T1", quantity=-50, what="an amendment to a negative quantity")
    expect.raises(ValueError, amend, "T1", price=0.0, what="an amendment to a price of zero")
    expect.raises(ValueError, amend, "T1", quantity=200, price=-1.0, what="an amendment with a negative price")
    history = ask(blotter, "history", "T1")
    expect.true(history == [first], "refused amendments must not add versions")
    sound = ask(blotter, "amend", "T1", quantity=450)
    expect.equal(read(sound, "version", "the amendment"), 2, what="the version after the refused amendments")
    expect.equal(read(sound, "quantity", "the amendment"), 450, what="the amended quantity")
    expect.equal(ask(blotter, "position", "HLX"), 450, what="the position")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.dataclasses",
    feedback="A hidden case runs two blotters side by side, books the same trade_id in each, and amends a "
    "trade booked in a currency other than the default. Each blotter must own its storage: a default "
    "written as `= {}` or `= []`, or a variable defined on the class, is shared by every instance, and "
    "`field(default_factory=...)` is the cure. An amendment changes only what was supplied, so the "
    "currency and every other field carry over to the new version.",
)
def independent_blotters(s):
    first_blotter = blotter_with(s, [trade(s, "T1", "KST", "BUY", 1_000, 3.12, currency="GBP")])
    second_blotter = blotter_with(s, [])
    expect.equal(ask(second_blotter, "current"), [], what="the current trades of a new blotter")
    build("blotter.book(trade)", method(second_blotter, "book", "blotter"), trade(s, "T1", "HLX", "SELL", 40, 41.5))
    amended = ask(first_blotter, "amend", "T1", price=3.15)
    expect.equal(read(amended, "currency", "the amendment"), "GBP", what="the currency of the amended trade")
    expect.equal(read(amended, "quantity", "the amendment"), 1_000, what="the quantity of the amended trade")
    expect.equal(read(amended, "side", "the amendment"), "BUY", what="the side of the amended trade")
    expect.equal(versions_of(ask(first_blotter, "history", "T1"), "history"), [("T1", 1), ("T1", 2)], what="the versions in the first blotter")
    expect.equal(versions_of(ask(second_blotter, "history", "T1"), "history"), [("T1", 1)], what="the versions in the second blotter")
    expect.equal(ask(second_blotter, "position", "HLX"), -40, what="the second blotter's position")
    expect.equal(ask(second_blotter, "position", "KST"), 0, what="the second blotter's position in a share only the first one traded")
    expect.equal(ask(first_blotter, "position", "KST"), 1_000, what="the first blotter's position")


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="py.encapsulation",
    feedback="A hidden case takes the lists returned by `history` and `current` and empties, extends and "
    "reorders them, then asks the blotter the same questions again. If a method returns the list the "
    "blotter itself stores, the caller holds the blotter's internals and can rewrite the audit trail. "
    "Return a copy.",
)
def handed_back_lists_are_copies(s):
    first = trade(s, "T1", "HLX", "BUY", 500, 41.5)
    blotter = blotter_with(s, [first, trade(s, "T2", "ORB", "BUY", 200, 18.2)])
    second = ask(blotter, "amend", "T1", quantity=300)
    history = ask(blotter, "history", "T1")
    history.reverse()
    history.clear()
    history.append(trade(s, "T1", "HLX", "BUY", 9_999, 41.5, version=7))
    current = ask(blotter, "current")
    current.clear()
    expect.true(ask(blotter, "history", "T1") == [first, second], "the history must survive a caller changing the list it was given")
    expect.equal(versions_of(ask(blotter, "current"), "current"), [("T1", 2), ("T2", 1)], what="the current trades")
    expect.equal(ask(blotter, "position", "HLX"), 300, what="the position")
