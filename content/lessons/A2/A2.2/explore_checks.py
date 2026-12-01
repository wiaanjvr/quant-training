from qcheck import CheckFailed, check, expect

SHIPPED = {"Equity", "Bond", "Cash"}


def _base(s):
    base = s.var("Instrument")
    expect.true(isinstance(base, type), "`Instrument` should still be a class.")
    return base


def _holdings(s):
    holdings = s.var("holdings")
    expect.true(isinstance(holdings, list), "`holdings` should still be a list.")
    return holdings


def _valued(holding):
    try:
        value = holding.market_value()
    except Exception as exc:  # noqa: BLE001 - the playground class may be mid-edit
        raise CheckFailed(
            f"`market_value()` on your {type(holding).__name__} raised {type(exc).__name__}: {exc}"
        ) from None
    expect.true(
        isinstance(value, (int, float)) and not isinstance(value, bool),
        f"`market_value()` on your {type(holding).__name__} should return a number.",
    )
    return value


@check("a new kind of Instrument is in holdings")
def e1(s):
    base = _base(s)
    new = [h for h in _holdings(s) if isinstance(h, base) and type(h).__name__ not in SHIPPED]
    expect.true(new, "Add an instance of a new subclass of `Instrument` to `holdings`.")
    _valued(new[0])


@check("the abstract class refused to be instantiated")
def e2(s):
    refusal = s.var("refusal")
    expect.true(
        isinstance(refusal, str) and "abstract" in refusal.lower(),
        "`refusal` should hold the message of the TypeError raised by `Instrument(...)`.",
    )


@check("holdings contains an object that is not an Instrument")
def e3(s):
    base = _base(s)
    ducks = [h for h in _holdings(s) if not isinstance(h, base)]
    expect.true(ducks, "Add an object to `holdings` whose class does not inherit from `Instrument`.")
    _valued(ducks[0])
