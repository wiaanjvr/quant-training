from qcheck import CheckFailed, check, expect


class Rejected(Exception):
    """The error the checks raise on purpose."""


def manager(s, what, *args):
    function = s.fn("audited")
    try:
        made = function(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not (hasattr(made, "__enter__") and hasattr(made, "__exit__")):
        raise CheckFailed(
            f"`{what}` gave {made!r}, which cannot be used in a `with` statement. A context manager is an "
            "object with `__enter__` and `__exit__`, or a generator function under `@contextmanager`."
        )
    return made


def entries(trail):
    return [tuple(item) if isinstance(item, (list, tuple)) else item for item in trail]


def run_failing(s, trail, action, error):
    """Run a block that raises `error` under audited; return only if that same error came out."""
    what = f'audited(trail, "{action}")'
    try:
        with manager(s, what, trail, action):
            raise error
    except CheckFailed:
        raise
    except type(error) as caught:
        expect.true(caught is error, "A different error came out of the block than the one raised inside it.")
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"The block raised {type(error).__name__}, but what came out was {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(
        f"A {type(error).__name__} raised inside `with {what}:` vanished. Record the failure, then let it "
        "continue: with `@contextmanager`, a bare `raise` in the `except`; in a class, a false return "
        "value from `__exit__`."
    )


@check("A block that finishes signs in and signs out", concept="py.contextlib")
def finishes(s):
    trail = []
    what = 'audited(trail, "load holdings")'
    try:
        with manager(s, what, trail, "load holdings"):
            during = entries(trail)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`with {what}:` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(during, [("start", "load holdings")], what="trail, inside the block")
    expect.equal(entries(trail), [("start", "load holdings"), ("done", "load holdings")], what="trail, after the block")


@check(
    "A block that raises is recorded as failed, and the error still reaches the caller",
    category="edge",
    concept="py.context_managers",
    feedback="The block's exception arrives at the `yield` (or in the arguments of `__exit__`). That is "
    "the moment to record it, and it must then be allowed to continue.",
)
def fails(s):
    trail = []
    run_failing(s, trail, "export statements", Rejected("the custodian refused the file"))
    expect.equal(
        entries(trail),
        [("start", "export statements"), ("failed", "export statements", "Rejected")],
        what="trail, after a block that raised",
    )


@check("The recorded name is the type of the error that happened", concept="py.contextlib")
def names_the_error(s):
    trail = []
    run_failing(s, trail, "revalue", ZeroDivisionError("no weights"))
    run_failing(s, trail, "revalue", KeyError("KDR"))
    expect.equal(
        entries(trail),
        [("start", "revalue"), ("failed", "revalue", "ZeroDivisionError"), ("start", "revalue"), ("failed", "revalue", "KeyError")],
        what="trail, after two failures",
    )


@check(
    "A failure is never also recorded as done",
    category="edge",
    concept="py.context_managers",
    feedback="The two ways out are alternatives. An entry appended in `finally`, or after a `try` block "
    "that has already handled the failure, is appended on both.",
)
def one_outcome(s):
    trail = []
    run_failing(s, trail, "post fees", Rejected("fee schedule out of date"))
    expect.true(
        ("done", "post fees") not in entries(trail),
        f"The block raised, and the trail says it was done as well: {entries(trail)}.",
    )
    expect.equal(len(trail), 2, what="the number of entries after one failed block")


@check("Nested blocks sign out in reverse order", category="edge", concept="py.context_managers")
def nested(s):
    trail = []
    outer = manager(s, 'audited(trail, "month end")', trail, "month end")
    inner = manager(s, 'audited(trail, "valuation")', trail, "valuation")
    failing = manager(s, 'audited(trail, "fee run")', trail, "fee run")
    try:
        with outer:
            with inner:
                pass
            try:
                with failing:
                    raise Rejected("stop")
            except Rejected:
                pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Nested `audited` blocks raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.equal(
        entries(trail),
        [
            ("start", "month end"),
            ("start", "valuation"),
            ("done", "valuation"),
            ("start", "fee run"),
            ("failed", "fee run", "Rejected"),
            ("done", "month end"),
        ],
        what="trail, after nested blocks",
    )
