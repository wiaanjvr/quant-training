from qcheck import CheckFailed, check, expect, short

INTERFACE = (
    "Every action answers one question, `apply(shares, cash)`, and gives back the new pair. Code that "
    "uses actions should call that method and nothing else: it should never ask which class it has."
)


def build(s, class_name, /, **fields):
    if not s.has(class_name):
        raise CheckFailed(f"I could not find a class called `{class_name}`. The brief names it exactly.")
    text = ", ".join(f"{key}={short(value)}" for key, value in fields.items())
    try:
        return s.ns[class_name](**fields)
    except Exception as exc:
        raise CheckFailed(f"`{class_name}({text})` raised {type(exc).__name__}: {exc}") from None


def applied(action, shares, cash, what):
    try:
        result = action.apply(shares, cash)
    except AttributeError:
        raise CheckFailed(f"`{what}` failed: a `{type(action).__name__}` has no `apply` method.") from None
    except Exception as exc:
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}") from None
    return pair(result, what)


def pair(result, what):
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return the pair (shares, cash), but it returned {short(result)}.",
    )
    return list(result)


def refused(s, class_name, why, /, **fields):
    text = ", ".join(f"{key}={short(value)}" for key, value in fields.items())
    try:
        made = s.ns[class_name](**fields)
    except ValueError:
        return
    except Exception as exc:
        raise CheckFailed(
            f"`{class_name}({text})` should raise ValueError because {why}, but it raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(f"`{class_name}({text})` should raise ValueError because {why}, but it built {short(made)}.")


@check("A cash dividend adds shares times the dividend to the cash", concept="py.polymorphism", feedback=INTERFACE)
def dividend(s):
    action = build(s, "CashDividend", per_share=1.25)
    expect.seq_close(
        applied(action, 4_000, 10_000.00, "CashDividend(per_share=1.25).apply(4000, 10000.0)"),
        [4_000.0, 15_000.00],
        what="CashDividend(per_share=1.25).apply(4000, 10000.0)",
    )
    expect.seq_close(
        applied(build(s, "CashDividend", per_share=0.0), 4_000, 250.0, "CashDividend(per_share=0.0).apply(4000, 250.0)"),
        [4_000.0, 250.0],
        what="CashDividend(per_share=0.0).apply(4000, 250.0)",
    )


@check("A split multiplies the shares and leaves the cash alone", concept="py.polymorphism", feedback=INTERFACE)
def split(s):
    expect.seq_close(
        applied(build(s, "StockSplit", ratio=2.0), 4_000, 500.00, "StockSplit(ratio=2.0).apply(4000, 500.0)"),
        [8_000.0, 500.00],
        what="StockSplit(ratio=2.0).apply(4000, 500.0)",
    )
    expect.seq_close(
        applied(build(s, "StockSplit", ratio=0.1), 4_000, 500.00, "StockSplit(ratio=0.1).apply(4000, 500.0)"),
        [400.0, 500.00],
        tol=1e-9,
        what="StockSplit(ratio=0.1).apply(4000, 500.0)",
    )


@check(
    "apply_actions applies the actions in order",
    concept="py.polymorphism",
    feedback="Each action starts from what the previous one left. A dividend declared before a 2-for-1 "
    "split is paid on the old share count; declared after, on twice as many. " + INTERFACE,
)
def in_order(s):
    pays, splits = build(s, "CashDividend", per_share=1.25), build(s, "StockSplit", ratio=2.0)
    first = pair(s.call("apply_actions", [pays, splits], 4_000, 0.0), "apply_actions([dividend, split], 4000, 0.0)")
    expect.seq_close(first, [8_000.0, 5_000.0], what="apply_actions([dividend, split], 4000, 0.0)")
    second = pair(s.call("apply_actions", [splits, pays], 4_000, 0.0), "apply_actions([split, dividend], 4000, 0.0)")
    expect.seq_close(second, [8_000.0, 10_000.0], what="apply_actions([split, dividend], 4000, 0.0)")
    nothing = pair(s.call("apply_actions", [], 4_000, 750.0), "apply_actions([], 4000, 750.0)")
    expect.seq_close(nothing, [4_000.0, 750.0], what="apply_actions([], 4000, 750.0)")


@check(
    "A kind of action written after yours works without changing your code",
    category="edge",
    concept="py.polymorphism",
    feedback="This check hands `apply_actions` a rights issue: a class it has never seen, with nothing in "
    "common with yours except an `apply(shares, cash)` method. A function that tests for `CashDividend` or "
    "`StockSplit` by name, or reads `per_share` or `ratio` itself, cannot apply it. " + INTERFACE,
)
def unseen_kind(s):
    class RightsIssue:
        """One new share for every four held, bought at a fixed price."""

        def apply(self, shares, cash):
            new_shares = shares / 4
            return shares + new_shares, cash - new_shares * 30.00

    actions = [build(s, "CashDividend", per_share=1.25), RightsIssue(), build(s, "StockSplit", ratio=2.0)]
    result = pair(
        s.call("apply_actions", actions, 4_000, 40_000.00), "apply_actions([dividend, rights issue, split], 4000, 40000.0)"
    )
    expect.seq_close(result, [10_000.0, 15_000.00], what="apply_actions([dividend, rights issue, split], 4000, 40000.0)")


@check(
    "A negative dividend and a non-positive ratio are refused",
    category="edge",
    concept="py.polymorphism",
    feedback="An action that cannot exist should fail when it is built, with a ValueError, not later when "
    "it quietly removes cash from an account or wipes out a holding.",
)
def invalid_actions(s):
    build(s, "CashDividend", per_share=1.25)
    build(s, "StockSplit", ratio=2.0)
    refused(s, "CashDividend", "a dividend cannot be negative", per_share=-0.40)
    refused(s, "StockSplit", "a split ratio of zero would wipe out the holding", ratio=0.0)
    refused(s, "StockSplit", "a split ratio cannot be negative", ratio=-2.0)
