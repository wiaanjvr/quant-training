from qcheck import CheckFailed, check, expect

DEPOSIT = ("Garrowby Bank fixed deposit", "GBP", 400_000.0, 0.045, 73)     # 400,000 + 3,600
RESTRICTED = ("Verity Cloud", "USD", 20_000, 50.00, 0.15)                  # 1,000,000 less 15%

EXTEND_NOT_COPY = (
    "`super().market_value()` asks the parent for its answer. Multiply that by one minus the discount. "
    "Repeating `quantity * price` in the subclass gives the same number today and a different one on the "
    "day the library changes how an equity is valued."
)


def library():
    """The firm's library, as shipped in the workspace."""
    import instruments  # noqa: PLC0415 - only importable once the run workspace is on the path

    return instruments


def player_class(s, name):
    """The player's class, with a message that says what to look for."""
    if name not in s.ns:
        raise CheckFailed(
            f"I could not find a class called `{name}`. Check the spelling (Python is case-sensitive) "
            f"and that it is defined with `class {name}` at the top level of your file."
        )
    found = s.ns[name]
    if not isinstance(found, type):
        raise CheckFailed(f"`{name}` exists but is a {type(found).__name__}, not a class.")
    return found


def call_text(name, args):
    return f"{name}({', '.join(repr(a) for a in args)})"


def build(s, name, *args):
    """Create an instance of a player's class."""
    klass = player_class(s, name)
    try:
        return klass(*args)
    except Exception as exc:  # noqa: BLE001 - any failure in player code becomes a readable message
        raise CheckFailed(
            f"`{call_text(name, args)}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def refused(s, name, *args):
    """The constructor must raise ValueError for these arguments."""
    klass = player_class(s, name)
    what = call_text(name, args)
    try:
        klass(*args)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but the object was created without complaint.")


def read(obj, name, what):
    """Read an attribute or property of a player's object."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise CheckFailed(
            f"`{what}.{name}` does not exist. If the parent class is meant to provide it, does your "
            "`__init__` call `super().__init__(...)` with the arguments the parent expects?",
            raised="AttributeError",
        ) from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Reading `{what}.{name}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def call(obj, name, *args, what):
    """Call a method of a player's object. `what` names the object as the player would."""
    method = read(obj, name, what)
    label = f"{what}.{name}({', '.join(repr(a) for a in args)})"
    if not callable(method):
        raise CheckFailed(f"`{label}` cannot be called: `{name}` is a {type(method).__name__}, not a method.")
    try:
        return method(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def value(obj, what):
    return call(obj, "market_value", what=what)


def assign(obj, name, new_value, what):
    try:
        setattr(obj, name, new_value)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def assign_refused(obj, name, new_value, what):
    try:
        setattr(obj, name, new_value)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but the assignment was accepted.")


def exposure(s, holdings, what):
    """Call exposure_by_currency without copying the holdings (they are live objects)."""
    fn = s.fn("exposure_by_currency")
    try:
        result = fn(holdings)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.is_type(result, dict, what=what)
    return result


class SurveyedProperty:
    """A valuation from the surveyors' system. Deliberately not an Instrument."""

    def __init__(self, currency, valuation):
        self.currency = currency
        self.valuation = valuation

    def market_value(self):
        return self.valuation


@check(
    "A term deposit is worth its principal plus simple interest to date",
    category="numerical",
    concept="py.inheritance",
    feedback="Simple interest on actual/365: principal x annual rate (a decimal) x days held / 365. The "
    "deposit is worth the principal plus that amount. Interest is not compounded and the rate is not a "
    "percentage.",
)
def deposit_value(s):
    deposit = build(s, "TermDeposit", *DEPOSIT)
    expect.close(call(deposit, "accrued_interest", what="deposit"), 3_600.0, tol=1e-6, what="deposit.accrued_interest()")
    expect.close(value(deposit, "deposit"), 403_600.0, tol=1e-6, what="deposit.market_value()")


@check(
    "TermDeposit is an Instrument: the library keeps and checks its name and currency",
    category="edge",
    concept="py.inheritance",
    feedback="`class TermDeposit(Instrument)`, and `super().__init__(name, currency)` as the first line "
    "of its `__init__`. The parent then stores the name, checks the currency and supplies `currency` "
    "and `return_since`; you write only what is particular to a deposit, including its own rule about "
    "the principal.",
)
def deposit_family(s):
    deposit = build(s, "TermDeposit", *DEPOSIT)
    expect.true(
        isinstance(deposit, library().Instrument),
        "`TermDeposit` should inherit from the library's `Instrument`: `class TermDeposit(Instrument)`.",
    )
    expect.equal(read(deposit, "name", "deposit"), "Garrowby Bank fixed deposit", what="deposit.name")
    expect.equal(read(deposit, "currency", "deposit"), "GBP", what="deposit.currency")
    refused(s, "TermDeposit", "Nikkara Bank deposit", "JPY", 400_000.0, 0.045, 73)
    refused(s, "TermDeposit", "Garrowby Bank fixed deposit", "GBP", 0.0, 0.045, 73)
    refused(s, "TermDeposit", "Garrowby Bank fixed deposit", "GBP", -400_000.0, 0.045, 73)


@check(
    "RestrictedEquity is an Equity, valued at a discount",
    concept="py.inheritance",
    feedback="`class RestrictedEquity(Equity)`. Hand the first four arguments to `super().__init__` so "
    "that `Equity` stores the quantity and the price, then deal with the discount. A discount of 0.15 "
    "leaves 85% of the ordinary value: multiply by `1 - discount`.",
)
def restricted_value(s):
    restricted = build(s, "RestrictedEquity", *RESTRICTED)
    expect.true(
        isinstance(restricted, library().Equity),
        "`RestrictedEquity` should inherit from the library's `Equity`: `class RestrictedEquity(Equity)`.",
    )
    expect.equal(read(restricted, "quantity", "restricted"), 20_000, what="restricted.quantity")
    expect.close(read(restricted, "price", "restricted"), 50.00, what="restricted.price")
    expect.equal(read(restricted, "currency", "restricted"), "USD", what="restricted.currency")
    expect.close(value(restricted, "restricted"), 850_000.0, tol=1e-6, what="restricted.market_value()")


@check(
    "RestrictedEquity follows any change to how an Equity is valued",
    concept="py.inheritance",
    feedback=EXTEND_NOT_COPY,
)
def follows_parent(s):
    restricted = build(s, "RestrictedEquity", *RESTRICTED)
    equity_class = library().Equity
    original = equity_class.market_value
    equity_class.market_value = lambda self: 900_000.0   # the library now values these shares at the bid
    try:
        repriced = value(restricted, "restricted")
    finally:
        equity_class.market_value = original
    is_number = isinstance(repriced, (int, float)) and not isinstance(repriced, bool)
    expect.true(
        is_number and abs(repriced - 765_000.0) < 1e-6,
        "With the library's `Equity.market_value` changed to give 900,000 for these shares, "
        f"`restricted.market_value()` should give 765,000 (900,000 less 15%), but it gave {repriced!r}. "
        "Your method is repeating the parent's arithmetic instead of asking the parent.",
    )


@check(
    "discount is guarded at creation and on every assignment",
    concept="py.encapsulation",
    feedback="Make `discount` a property with a setter that raises before storing, and have `__init__` "
    "assign `self.discount = discount`, so that one rule covers creation and every later revision. The "
    "rule has two sides: at least 0, and below 1.",
)
def discount_rule(s):
    restricted = build(s, "RestrictedEquity", *RESTRICTED)
    expect.close(read(restricted, "discount", "restricted"), 0.15, what="restricted.discount")
    assign(restricted, "discount", 0.10, "restricted.discount = 0.10")
    expect.close(value(restricted, "restricted"), 900_000.0, tol=1e-6, what="restricted.market_value() after restricted.discount = 0.10")
    for bad in (1.0, 1.5, -0.05):
        assign_refused(restricted, "discount", bad, f"restricted.discount = {bad!r}")
        expect.close(read(restricted, "discount", "restricted"), 0.10, what=f"restricted.discount after the refused assignment of {bad!r}")
    refused(s, "RestrictedEquity", "Verity Cloud", "USD", 20_000, 50.00, 1.0)
    refused(s, "RestrictedEquity", "Verity Cloud", "USD", 20_000, 50.00, -0.2)


@check(
    "The library's own functions accept the new classes",
    concept="py.polymorphism",
    feedback="`total_value` and `return_since` were written before a deposit or a restricted share "
    "existed. They work on anything that is an `Instrument` and answers `market_value()` with a number, "
    "so if they fail here, one of your classes is not keeping that promise.",
)
def library_accepts(s):
    lib = library()
    deposit = build(s, "TermDeposit", *DEPOSIT)
    restricted = build(s, "RestrictedEquity", "Verity Cloud", "GBP", 20_000, 50.00, 0.15)
    holdings = [
        lib.Equity("Helix Therapeutics", "GBP", 1500, 84.20),
        lib.Bond("Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 73),
        deposit,
        restricted,
    ]
    try:
        total = lib.total_value(holdings)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`total_value([equity, bond, deposit, restricted])` raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    deposit_value_now, restricted_value_now = value(deposit, "deposit"), value(restricted, "restricted")
    expect.close(
        total,
        126_300.0 + 198_600.0 + deposit_value_now + restricted_value_now,
        tol=1e-6,
        what="total_value([equity, bond, deposit, restricted])",
    )
    expect.close(
        call(deposit, "return_since", 400_000.0, what="deposit"),
        (deposit_value_now - 400_000.0) / 400_000.0,
        tol=1e-9,
        what="deposit.return_since(400000.0)",
    )
    expect.close(
        call(restricted, "return_since", 800_000.0, what="restricted"),
        (restricted_value_now - 800_000.0) / 800_000.0,
        tol=1e-9,
        what="restricted.return_since(800000.0)",
    )


@check(
    "exposure_by_currency totals market value per currency",
    concept="py.polymorphism",
    feedback="Keep a running total per currency in a dict: for each holding, add its `market_value()` to "
    "the entry under its `currency`, starting from 0.0 the first time a currency appears.",
)
def exposure_totals(s):
    lib = library()
    holdings = [
        lib.Equity("Helix Therapeutics", "USD", 1500, 84.20),                   # 126,300 USD
        lib.Cash("GBP", 40_000.0),
        lib.Bond("Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 73),     # 198,600 GBP
        lib.Fund("Calder European Bond Fund", "EUR", 12_000, 25.00),            # 300,000 EUR
        lib.Cash("USD", 50_000.0),
    ]
    result = exposure(s, holdings, "exposure_by_currency(holdings)")
    expect.equal(sorted(result), ["EUR", "GBP", "USD"], what="the currencies in exposure_by_currency(holdings)")
    expect.close(result["USD"], 176_300.0, tol=1e-6, what='exposure_by_currency(holdings)["USD"]')
    expect.close(result["GBP"], 238_600.0, tol=1e-6, what='exposure_by_currency(holdings)["GBP"]')
    expect.close(result["EUR"], 300_000.0, tol=1e-6, what='exposure_by_currency(holdings)["EUR"]')
    with_new = [build(s, "TermDeposit", *DEPOSIT), build(s, "RestrictedEquity", *RESTRICTED)]
    result = exposure(s, with_new, "exposure_by_currency([deposit, restricted])")
    expect.close(result.get("GBP", 0.0), value(with_new[0], "deposit"), tol=1e-6, what='exposure_by_currency([deposit, restricted])["GBP"]')
    expect.close(result.get("USD", 0.0), value(with_new[1], "restricted"), tol=1e-6, what='exposure_by_currency([deposit, restricted])["USD"]')


@check(
    "The report counts a holding that is not an Instrument",
    concept="py.polymorphism",
    feedback="Camille's property valuations have a `currency` and a `market_value()` and no ancestor in "
    "the library. A function that tests `isinstance(holding, Instrument)` leaves them out or fails on "
    "them. Ask each holding for the two things you need and accept whatever can answer.",
)
def exposure_duck(s):
    lib = library()
    holdings = [lib.Cash("GBP", 40_000.0), SurveyedProperty("GBP", 750_000.0), SurveyedProperty("ZAR", 9_500_000.0)]
    result = exposure(s, holdings, "exposure_by_currency([cash, house_in_gbp, house_in_zar])")
    expect.close(result.get("GBP", 0.0), 790_000.0, tol=1e-6, what='exposure_by_currency([cash, house_in_gbp, house_in_zar])["GBP"]')
    expect.close(result.get("ZAR", 0.0), 9_500_000.0, tol=1e-6, what='exposure_by_currency([cash, house_in_gbp, house_in_zar])["ZAR"]')


@check(
    "An empty book has no exposure, and the report keeps nothing between calls",
    category="edge",
    concept="py.polymorphism",
    feedback="Create the dict of totals inside the function on every call. A dict that lives outside "
    "the function, or in a default argument, still holds the previous book's totals the next time.",
)
def exposure_fresh(s):
    lib = library()
    expect.equal(exposure(s, [], "exposure_by_currency([])"), {}, what="exposure_by_currency([])")
    holdings = [lib.Cash("USD", 10_000.0), lib.Cash("USD", 5_000.0)]
    first = exposure(s, holdings, "exposure_by_currency(holdings)")
    second = exposure(s, holdings, "exposure_by_currency(holdings)")
    expect.close(first.get("USD", 0.0), 15_000.0, tol=1e-6, what='exposure_by_currency([usd_cash, more_usd_cash])["USD"]')
    expect.close(second.get("USD", 0.0), 15_000.0, tol=1e-6, what='the same call made a second time, ["USD"]')
    expect.equal(len(holdings), 2, what="len(holdings) after the report")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.encapsulation",
    feedback="A hidden case sits on the boundaries of your rules. A discount of exactly zero is allowed: "
    "the lock-up has ended and the shares are worth what any equity is. A discount just below 1 is "
    "allowed; exactly 1 is not. A deposit on the day it is placed, or at a rate of zero, is worth its "
    "principal. And a restricted share that has been refused a discount must still be worth what it was.",
)
def boundaries(s):
    lib = library()
    free = build(s, "RestrictedEquity", "Verity Cloud", "USD", 3_000, 40.00, 0.0)
    expect.close(value(free, "restricted"), 120_000.0, tol=1e-6, what="the value at a discount of zero")
    expect.close(value(free, "restricted"), lib.Equity("Verity Cloud", "USD", 3_000, 40.00).market_value(), tol=1e-6, what="the value at a discount of zero")
    assign(free, "discount", 0.999, "restricted.discount = ...")
    expect.close(value(free, "restricted"), 120.0, tol=1e-6, what="the value at a discount just below 1")
    assign_refused(free, "discount", 1.0, "restricted.discount = ...")
    expect.close(value(free, "restricted"), 120.0, tol=1e-6, what="the value after a refused discount")
    assign(free, "discount", 0.0, "restricted.discount = ...")
    expect.close(call(free, "return_since", 100_000.0, what="restricted"), 0.2, tol=1e-9, what="the return")
    new = build(s, "TermDeposit", "Thornbury Bank deposit", "ZAR", 2_500_000.0, 0.0825, 0)
    expect.close(value(new, "deposit"), 2_500_000.0, tol=1e-6, what="the value of a deposit on the day it is placed")
    expect.close(call(new, "return_since", 2_500_000.0, what="deposit"), 0.0, tol=1e-9, what="the return")
    idle = build(s, "TermDeposit", "Thornbury Bank deposit", "ZAR", 2_500_000.0, 0.0, 200)
    expect.close(value(idle, "deposit"), 2_500_000.0, tol=1e-6, what="the value of a deposit at a rate of zero")
    year = build(s, "TermDeposit", "Thornbury Bank deposit", "ZAR", 1_000_000.0, 0.08, 365)
    expect.close(value(year, "deposit"), 1_080_000.0, tol=1e-6, what="the value of a deposit after 365 days")
