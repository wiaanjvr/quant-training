from qcheck import CheckFailed, check, expect


def schedule_class(s, name):
    if name not in s.ns or not isinstance(s.ns[name], type):
        raise CheckFailed(f"I could not find a class called `{name}` at the top level of your file.")
    return s.ns[name]


def schedule(s, name, *args):
    """Create a fee schedule, turning any failure into a readable message."""
    klass = schedule_class(s, name)
    label = f"{name}({', '.join(repr(a) for a in args)})"
    try:
        return klass(*args), label
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def fee(made, method, value):
    """Call annual_fee or quarterly_fee on a schedule."""
    obj, label = made
    what = f"{label}.{method}({value!r})"
    try:
        result = getattr(obj, method)(value)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    return result, what


def expect_fee(made, method, value, expected):
    result, what = fee(made, method, value)
    expect.close(result, expected, tol=1e-6, what=what)


@check("FlatFee charges one rate on the whole portfolio", concept="py.inheritance")
def flat(s):
    expect_fee(schedule(s, "FlatFee", 0.01), "annual_fee", 2_400_000.0, 24_000.0)
    expect_fee(schedule(s, "FlatFee", 0.0075), "annual_fee", 800_000.0, 6_000.0)


@check(
    "TieredFee charges the first rate up to the threshold and the excess rate above it",
    concept="py.polymorphism",
    feedback="Only the slice above the threshold is charged at the excess rate. The first slice is "
    "`min(value, threshold)`, and the excess is whatever is left, never less than zero.",
)
def tiered(s):
    made = schedule(s, "TieredFee", 5_000_000.0, 0.010, 0.006)
    expect_fee(made, "annual_fee", 8_000_000.0, 68_000.0)
    expect_fee(made, "annual_fee", 3_000_000.0, 30_000.0)


@check(
    "A portfolio exactly at the threshold, or worth nothing, is charged correctly",
    category="edge",
    concept="py.polymorphism",
    feedback="Below the threshold there is no excess. If `value - threshold` is allowed to go negative, "
    "a small portfolio is given a rebate at the excess rate.",
)
def tier_boundaries(s):
    made = schedule(s, "TieredFee", 5_000_000.0, 0.010, 0.006)
    expect_fee(made, "annual_fee", 5_000_000.0, 50_000.0)
    expect_fee(made, "annual_fee", 0.0, 0.0)
    expect_fee(made, "annual_fee", 1_000_000.0, 10_000.0)


@check(
    "quarterly_fee is written once, in FeeSchedule, and is right for both schedules",
    concept="py.inheritance",
    feedback="Define `quarterly_fee` in `FeeSchedule` only, and have it call `self.annual_fee(value)`. "
    "Both subclasses inherit it, and each call reaches that object's own `annual_fee`.",
)
def quarterly(s):
    base = schedule_class(s, "FeeSchedule")
    for name in ("FlatFee", "TieredFee"):
        klass = schedule_class(s, name)
        expect.true(issubclass(klass, base), f"`{name}` should inherit from `FeeSchedule`.")
        expect.true(
            "quarterly_fee" not in vars(klass),
            f"`{name}` defines its own `quarterly_fee`. Write it once, in `FeeSchedule`.",
        )
    expect_fee(schedule(s, "FlatFee", 0.01), "quarterly_fee", 2_400_000.0, 6_000.0)
    expect_fee(schedule(s, "TieredFee", 5_000_000.0, 0.010, 0.006), "quarterly_fee", 8_000_000.0, 17_000.0)


@check(
    "A bare FeeSchedule cannot be created",
    category="edge",
    concept="py.inheritance",
    feedback="`FeeSchedule` must inherit from `ABC` and keep `annual_fee` marked with `@abstractmethod`. "
    "Python then refuses to create one, with a TypeError.",
)
def abstract(s):
    base = schedule_class(s, "FeeSchedule")
    try:
        base()
    except TypeError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`FeeSchedule()` should raise TypeError, but it raised {type(exc).__name__}: {exc}") from None
    raise CheckFailed("`FeeSchedule()` should raise TypeError, but a schedule with no fee was created.")


@check(
    "A schedule written after yours is billed correctly by your quarterly_fee",
    concept="py.polymorphism",
    feedback="This check defines a third kind of schedule, with a minimum annual fee, and asks your "
    "`quarterly_fee` to bill it. That works only if `quarterly_fee` asks the object for its annual fee "
    "with `self.annual_fee(value)` instead of working a fee out itself.",
)
def later_schedule(s):
    base = schedule_class(s, "FeeSchedule")

    class MinimumFee(base):
        def __init__(self, rate, minimum):
            self.rate = rate
            self.minimum = minimum

        def annual_fee(self, value):
            return max(value * self.rate, self.minimum)

    try:
        hartwell = MinimumFee(0.008, 20_000.0)
        small = hartwell.quarterly_fee(1_000_000.0)
        large = hartwell.quarterly_fee(5_000_000.0)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Billing a new kind of schedule through `quarterly_fee` raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    expect.close(small, 5_000.0, tol=1e-6, what="MinimumFee(0.008, 20000.0).quarterly_fee(1000000.0)")
    expect.close(large, 10_000.0, tol=1e-6, what="MinimumFee(0.008, 20000.0).quarterly_fee(5000000.0)")
