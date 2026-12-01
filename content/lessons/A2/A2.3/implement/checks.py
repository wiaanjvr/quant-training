import dataclasses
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
    """Call a class or function, describing any error in the words the player would type."""
    try:
        return factory(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`.")
    return getattr(record, name)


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
    """The annotations of a function or class must match the brief."""
    try:
        found = typing.get_type_hints(target)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"I could not read the hints of `{label}`: {type(exc).__name__}: {exc}") from None
    for name, hint in expected.items():
        shown = "its return value" if name == "return" else f"`{name}`"
        if name not in found:
            raise CheckFailed(f"`{label}` has no hint for {shown}. The brief asks for `{hint_text(hint)}`.")
        if not same_hint(found[name], hint):
            raise CheckFailed(
                f"In `{label}`, {shown} is annotated `{hint_text(found[name])}`; "
                f"the brief asks for `{hint_text(hint)}`."
            )


@check("A Target holds its fields, and note is empty unless one is given", concept="py.dataclasses")
def stores_fields(s):
    target_class = the_class(s, "Target")
    target = build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    expect.equal(read(target, "ticker", 'Target("HLX", 0.05)'), "HLX", what='Target("HLX", 0.05).ticker')
    expect.close(read(target, "weight", 'Target("HLX", 0.05)'), 0.05, what='Target("HLX", 0.05).weight')
    expect.equal(read(target, "note", 'Target("HLX", 0.05)'), "", what='Target("HLX", 0.05).note')
    what = 'Target(ticker="ORB", weight=0.125, note="trim before quarter end")'
    noted = build(what, target_class, ticker="ORB", weight=0.125, note="trim before quarter end")
    expect.equal(read(noted, "note", what), "trim before quarter end", what=f"{what}.note")


@check(
    "Target is a dataclass whose fields carry the hints from the brief",
    concept="py.type_hints",
    feedback="A dataclass builds its fields from the annotated names in the class body, in the order they "
    "appear: `ticker: str`, then `weight: float`, then `note: str = \"\"`. A name without an annotation is "
    "not a field.",
)
def annotated_dataclass(s):
    target_class = the_class(s, "Target")
    expect.true(
        dataclasses.is_dataclass(target_class),
        "`Target` is an ordinary class. Put `@dataclass(frozen=True)` on the line above `class Target:` "
        "and declare the fields as annotated names in its body.",
    )
    names = [item.name for item in dataclasses.fields(target_class)]
    expect.equal(names, ["ticker", "weight", "note"], what="the fields of Target, in order")
    expect_hints(target_class, "Target", {"ticker": str, "weight": float, "note": str})


@check(
    "Targets with the same values are equal, and a Target prints with its field names",
    concept="py.dunder_methods",
    feedback="`@dataclass` writes `__init__`, `__repr__` and `__eq__` from the fields. If you wrote any of "
    "them by hand, as in A2.1, delete them and let the decorator do it.",
)
def equality_and_repr(s):
    target_class = the_class(s, "Target")
    first = build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    second = build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    other = build('Target("HLX", 0.06)', target_class, "HLX", 0.06)
    expect.true(
        first == second,
        '`Target("HLX", 0.05) == Target("HLX", 0.05)` should be True: two targets with the same values '
        "are the same target.",
    )
    expect.true(first != other, '`Target("HLX", 0.05) == Target("HLX", 0.06)` should be False.')
    expect.equal(repr(first), "Target(ticker='HLX', weight=0.05, note='')", what='repr(Target("HLX", 0.05))')


@check(
    "A Target cannot be changed after it is built",
    concept="py.immutability",
    feedback="A target that can be edited after the dealing desk has seen it is how the audit trail was "
    "lost. `frozen=True` in the decorator makes every assignment to a field raise an error.",
)
def frozen(s):
    target_class = the_class(s, "Target")
    target = build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    cannot_set(target, "weight", 0.5, "target.weight = 0.5")
    expect.close(read(target, "weight", "target"), 0.05, what="target.weight after the failed assignment")


@check(
    'Target("HLX", "5%") raises TypeError',
    concept="py.type_hints",
    feedback="The hint `weight: float` is not checked when the code runs. `__post_init__` runs straight "
    "after the generated `__init__`: test the weight there with `isinstance`, and raise `TypeError` when "
    "it is not a number.",
)
def rejects_text_weight(s):
    target_class = the_class(s, "Target")
    build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    expect.raises(TypeError, target_class, "HLX", "5%", what='Target("HLX", "5%")')


@check(
    "A weight above 1 or below 0 raises ValueError",
    concept="py.dataclasses",
    feedback="A weight is a decimal share of the portfolio, so it lies between 0 and 1. A value such as "
    "5.0 is a percentage that lost its sign. Refuse it in `__post_init__` with `ValueError`.",
)
def rejects_out_of_range(s):
    target_class = the_class(s, "Target")
    build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    expect.raises(ValueError, target_class, "HLX", 5.0, what='Target("HLX", 5.0)')
    expect.raises(ValueError, target_class, "HLX", -0.01, what='Target("HLX", -0.01)')
    expect.raises(ValueError, target_class, "HLX", 1.5, what='Target("HLX", 1.5)')


@check(
    "Weights of exactly 0 and 1 are accepted, as floats or as ints",
    category="edge",
    concept="py.dataclasses",
    feedback="0 means sell the holding entirely and 1 means the whole portfolio: both are legitimate "
    "targets. An `int` is a number too, so `Target(\"HLX\", 1)` must be accepted.",
)
def boundaries(s):
    target_class = the_class(s, "Target")
    build('Target("HLX", 0.0)', target_class, "HLX", 0.0)
    build('Target("HLX", 1.0)', target_class, "HLX", 1.0)
    build('Target("HLX", 0)', target_class, "HLX", 0)
    build('Target("HLX", 1)', target_class, "HLX", 1)


@check("target_value and target_values turn weights into values", concept="py.dataclasses")
def values(s):
    target_class = the_class(s, "Target")
    helix = build('Target("HLX", 0.05)', target_class, "HLX", 0.05)
    orbis = build('Target("ORB", 0.125, "trim")', target_class, "ORB", 0.125, "trim")
    s.expect_call("target_value", 2_400_000.0, helix, returns=120_000.0, tol=1e-6)
    s.expect_call("target_value", 880_000.0, orbis, returns=110_000.0, tol=1e-6)
    what = "target_values(2_400_000.0, [helix, orbis])"
    result = s.call("target_values", 2_400_000.0, [helix, orbis])
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["HLX", "ORB"], what=f"the keys of {what}")
    expect.close(result["HLX"], 120_000.0, tol=1e-6, what=f'{what}["HLX"]')
    expect.close(result["ORB"], 300_000.0, tol=1e-6, what=f'{what}["ORB"]')
    expect.equal(s.call("target_values", 2_400_000.0, []), {}, what="target_values(2_400_000.0, [])")


@check(
    "The two functions carry the hints from the brief",
    concept="py.type_hints",
    feedback="A hint follows each parameter after a colon, and the return type follows `->` before the "
    "final colon. A list of targets is `list[Target]`, and a dict of ticker to value is `dict[str, float]`.",
)
def signatures(s):
    target_class = the_class(s, "Target")
    expect_hints(
        s.fn("target_value"),
        "target_value",
        {"portfolio_value": float, "target": target_class, "return": float},
    )
    expect_hints(
        s.fn("target_values"),
        "target_values",
        {"portfolio_value": float, "targets": list[target_class], "return": dict[str, float]},
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.immutability",
    feedback="A hidden case builds targets from text that looks like a number and from weights just "
    "outside the range, makes a corrected copy of a sound target with `dataclasses.replace`, and tries to "
    "edit each field of a built target. The checks belong in `__post_init__`, so that no route to a "
    "`Target`, a copy included, can skip them, and `frozen=True` protects every field, not only the weight.",
)
def no_way_round(s):
    target_class = the_class(s, "Target")
    expect.raises(TypeError, target_class, "HLX", "0.05", what="a target with a text weight")
    expect.raises(TypeError, target_class, "HLX", None, what="a target with no weight")
    expect.raises(ValueError, target_class, "HLX", 1.0000001, what="a target just above the range")
    expect.raises(ValueError, target_class, "HLX", -1e-9, what="a target just below the range")
    sound = build("a sound target", target_class, "KDR", 0.2, "hold")
    expect.raises(ValueError, dataclasses.replace, sound, weight=5.0, what="a copy with an impossible weight")
    copy = build("a corrected copy", dataclasses.replace, sound, weight=0.25)
    expect.close(read(copy, "weight", "the copy"), 0.25, what="the copy's weight")
    expect.equal(read(copy, "note", "the copy"), "hold", what="the copy's note")
    expect.close(read(sound, "weight", "the original"), 0.2, what="the original's weight")
    cannot_set(sound, "ticker", "ORB", "an assignment to ticker")
    cannot_set(sound, "note", "sell", "an assignment to note")
