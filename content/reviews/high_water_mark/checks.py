from qcheck import CheckFailed, check, expect, short

NONLOCAL = (
    "The mark has to survive from one call to the next and belong to one tracker. Keep it in a variable "
    "of `watermark_tracker` and declare it `nonlocal` in the inner function before assigning to it."
)


def tracker(s, initial_mark):
    made = s.call("watermark_tracker", initial_mark)
    expect.true(
        callable(made),
        f"`watermark_tracker({initial_mark!r})` should return a function to call with each new unit value, "
        f"but it returned {short(made)} ({type(made).__name__}).",
    )
    return made


def feed(track, values, what):
    """Call a tracker with each value in turn and collect what it returns."""
    gains = []
    for value in values:
        try:
            gains.append(track(value))
        except Exception as exc:  # noqa: BLE001 - the player's function may raise anything
            raise CheckFailed(
                f"`{what}` raised {type(exc).__name__} when called with {value!r}: {exc}", raised=type(exc).__name__
            ) from None
    return gains


@check("A value above the mark returns the gain", concept="py.closures", feedback=NONLOCAL)
def first_gain(s):
    track = tracker(s, 100.0)
    gains = feed(track, [104.0], "watermark_tracker(100.0)")
    expect.close(gains[0], 4.0, tol=1e-9, what="watermark_tracker(100.0)(104.0)")


@check("The mark rises with each new high", concept="py.closures", feedback=NONLOCAL)
def mark_rises(s):
    track = tracker(s, 100.0)
    gains = feed(track, [104.0, 110.0, 111.5], "the tracker")
    expect.seq_close(gains, [4.0, 6.0, 1.5], tol=1e-9, what="the gains for unit values 104.0, 110.0, 111.5 from a mark of 100.0")


@check("At or below the mark, the gain is 0.0", category="edge", concept="py.closures")
def no_gain(s):
    track = tracker(s, 100.0)
    gains = feed(track, [97.0, 100.0], "the tracker")
    expect.seq_close(gains, [0.0, 0.0], tol=1e-9, what="the gains for unit values 97.0, 100.0 from a mark of 100.0")


@check(
    "A recovery is not charged twice",
    concept="py.closures",
    feedback="After a fall, the mark stays at the old high. Climbing back to it earns no fee; only the "
    "part above it does. Lowering the mark when the value falls would charge the client twice for the "
    "same ground.",
)
def recovery(s):
    track = tracker(s, 100.0)
    gains = feed(track, [104.0, 95.0, 103.0, 104.0, 109.0], "the tracker")
    expect.seq_close(
        gains, [4.0, 0.0, 0.0, 0.0, 5.0], tol=1e-9,
        what="the gains for unit values 104.0, 95.0, 103.0, 104.0, 109.0 from a mark of 100.0",
    )


@check(
    "Each tracker keeps its own mark",
    category="edge",
    concept="py.closures",
    feedback="Every call of `watermark_tracker` must create a mark of its own. A mark kept in a "
    "module-level variable is shared by all three funds, and the last one to move it wins.",
)
def separate_marks(s):
    first = tracker(s, 100.0)
    second = tracker(s, 250.0)
    first_gains = feed(first, [120.0], "the first tracker")
    second_gains = feed(second, [262.5], "the second tracker")
    first_gains += feed(first, [125.0], "the first tracker")
    second_gains += feed(second, [270.0], "the second tracker")
    expect.seq_close(first_gains, [20.0, 5.0], tol=1e-9, what="the first fund's gains (mark 100.0; values 120.0, 125.0)")
    expect.seq_close(
        second_gains, [12.5, 7.5], tol=1e-9, what="the second fund's gains (mark 250.0; values 262.5, 270.0)"
    )
