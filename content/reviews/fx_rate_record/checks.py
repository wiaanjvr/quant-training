from qcheck import CheckFailed, check, expect


def the_class(s):
    if not s.has("FxRate"):
        raise CheckFailed("I could not find a class called `FxRate`. Check the spelling and that it is defined at the top level of your file.")
    found = s.ns["FxRate"]
    if not isinstance(found, type):
        raise CheckFailed(f"`FxRate` exists but is a {type(found).__name__}, not a class.")
    return found


def build(what, factory, *args):
    try:
        return factory(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`.")
    return getattr(record, name)


def sterling(s):
    return build('FxRate("GBP", "USD", 1.25)', the_class(s), "GBP", "USD", 1.25)


@check("An FxRate holds its fields and compares by value", concept="py.dataclasses")
def fields_and_equality(s):
    what = 'FxRate("GBP", "USD", 1.25)'
    rate = sterling(s)
    expect.equal(read(rate, "base", what), "GBP", what=f"{what}.base")
    expect.equal(read(rate, "quote", what), "USD", what=f"{what}.quote")
    expect.close(read(rate, "rate", what), 1.25, what=f"{what}.rate")
    expect.true(rate == sterling(s), "Two rates built from the same values should be equal. `@dataclass` writes `__eq__` for you.")


@check(
    "An FxRate cannot be changed after it is built",
    concept="py.immutability",
    feedback="A rate that can be typed over halfway through a conversion is the fault Dev described. "
    "`frozen=True` in the decorator makes every assignment to a field raise an error.",
)
def frozen(s):
    rate = sterling(s)
    try:
        rate.rate = 1.31
    except AttributeError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`fx.rate = 1.31` should raise FrozenInstanceError, but it raised {type(exc).__name__}: {exc}") from None
    else:
        raise CheckFailed("`fx.rate = 1.31` should raise FrozenInstanceError, but the assignment went through and the rate changed.")
    expect.close(read(rate, "rate", "fx"), 1.25, what="fx.rate after the failed assignment")


@check(
    "A rate of zero or less raises ValueError",
    category="edge",
    concept="py.dataclasses",
    feedback="`__post_init__` runs straight after the generated `__init__`. It is the place for a record "
    "to refuse a value that cannot be true: a currency is never worth nothing or less.",
)
def refuses_impossible_rates(s):
    rate_class = the_class(s)
    sterling(s)
    expect.raises(ValueError, rate_class, "GBP", "USD", 0.0, what='FxRate("GBP", "USD", 0.0)')
    expect.raises(ValueError, rate_class, "GBP", "USD", -1.25, what='FxRate("GBP", "USD", -1.25)')


@check("invert swaps the currencies and takes the reciprocal", concept="py.dataclasses")
def inverts(s):
    function = s.fn("invert")
    what = 'invert(FxRate("GBP", "USD", 1.25))'
    result = build(what, function, sterling(s))
    expect.true(isinstance(result, the_class(s)), f"`{what}` should return an FxRate, but it returned {result!r}.")
    expect.equal(read(result, "base", what), "USD", what=f"{what}.base")
    expect.equal(read(result, "quote", what), "GBP", what=f"{what}.quote")
    expect.close(read(result, "rate", what), 0.8, tol=1e-12, what=f"{what}.rate")
    rand = build('FxRate("USD", "ZAR", 18.4)', the_class(s), "USD", "ZAR", 18.4)
    twice = build("invert(invert(fx))", function, build("invert(fx)", function, rand))
    expect.equal(read(twice, "base", "invert(invert(fx))"), "USD", what='invert(invert(FxRate("USD", "ZAR", 18.4))).base')
    expect.close(read(twice, "rate", "invert(invert(fx))"), 18.4, tol=1e-9, what='invert(invert(FxRate("USD", "ZAR", 18.4))).rate')


@check(
    "invert returns a new record and leaves the original alone",
    category="quality",
    concept="py.immutability",
    feedback="A frozen record is never altered. Build a second `FxRate` from the fields of the first and "
    "return that.",
)
def original_untouched(s):
    function = s.fn("invert")
    original = sterling(s)
    result = build('invert(FxRate("GBP", "USD", 1.25))', function, original)
    expect.true(result is not original, "`invert` returned the very rate it was given. Return a new one.")
    expect.equal(read(original, "base", "the original"), "GBP", what="the original's base after invert")
    expect.close(read(original, "rate", "the original"), 1.25, what="the original's rate after invert")
