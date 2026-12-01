from qcheck import CheckFailed, check, expect

EQUITY = ("Helix Therapeutics", "GBP", 1500, 84.20)                       # 126,300.00
BOND = ("Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 73)         # 197,000.00 + 1,600.00
FUND = ("Calder European Bond Fund", "GBP", 12_000, 25.00)                # 300,000.00
CASH = ("GBP", 40_000.0)

CALL_SUPER = (
    "A subclass that defines `__init__` replaces the parent's. Call `super().__init__(name, currency)` "
    "first, so that `Instrument` stores and checks what every instrument has in common, then store the "
    "subclass's own attributes on `self`."
)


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


def refused(s, name, *args, error=ValueError):
    """The constructor must raise `error` for these arguments."""
    klass = player_class(s, name)
    what = call_text(name, args)
    try:
        klass(*args)
    except error:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise {error.__name__}, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise {error.__name__}, but the object was created without complaint.")


def read(obj, name, what):
    """Read an attribute or property of a player's object."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise CheckFailed(
            f"`{what}.{name}` does not exist. Is it stored on `self`, and does the subclass call "
            "`super().__init__(...)` so that the parent can store its part?",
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


@check(
    "Equity is quantity times price; Fund is units times NAV",
    concept="py.inheritance",
    feedback=CALL_SUPER,
)
def equity_and_fund(s):
    expect.close(value(build(s, "Equity", *EQUITY), "equity"), 126_300.0, tol=1e-6, what=f"{call_text('Equity', EQUITY)}.market_value()")
    units = ("Calder European Bond Fund", "EUR", 12_000.5, 25.00)
    expect.close(value(build(s, "Fund", *units), "fund"), 300_012.5, tol=1e-6, what=f"{call_text('Fund', units)}.market_value()")


@check(
    "A bond is worth its clean value plus accrued interest",
    category="numerical",
    concept="py.polymorphism",
    feedback="Mind the units. The clean price is per 100 of face value, so the clean value is face value "
    "x clean price / 100. Accrued interest is face value x annual coupon rate (a decimal) x days accrued "
    "/ 365, and the holder is owed both.",
)
def bond_value(s):
    bond = build(s, "Bond", *BOND)
    expect.close(call(bond, "accrued_interest", what="bond"), 1_600.0, tol=1e-6, what="bond.accrued_interest()")
    expect.close(value(bond, "bond"), 198_600.0, tol=1e-6, what="bond.market_value()")
    on_coupon_day = build(s, "Bond", "Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 0)
    expect.close(value(on_coupon_day, "bond"), 197_000.0, tol=1e-6, what="bond.market_value() with no days accrued")


@check(
    "Cash is named after its currency and worth its balance",
    concept="py.inheritance",
    feedback="`Cash` takes no name, but `Instrument` needs one. A subclass can work out what to hand to "
    'its parent: `super().__init__(f"{currency} cash", currency)`.',
)
def cash_value(s):
    cash = build(s, "Cash", *CASH)
    expect.equal(read(cash, "name", "cash"), "GBP cash", what='Cash("GBP", 40000.0).name')
    expect.equal(read(cash, "currency", "cash"), "GBP", what='Cash("GBP", 40000.0).currency')
    expect.close(value(cash, "cash"), 40_000.0, what='Cash("GBP", 40000.0).market_value()')


@check(
    "All four are Instruments, and the parent keeps their name and currency",
    concept="py.inheritance",
    feedback=CALL_SUPER,
)
def family(s):
    base = player_class(s, "Instrument")
    for name, args, label in [("Equity", EQUITY, "equity"), ("Bond", BOND, "bond"), ("Fund", FUND, "fund")]:
        holding = build(s, name, *args)
        expect.true(isinstance(holding, base), f"`{name}` should inherit from `Instrument`: `class {name}(Instrument)`.")
        expect.equal(read(holding, "name", label), args[0], what=f"{label}.name")
        expect.equal(read(holding, "currency", label), args[1], what=f"{label}.currency")
    expect.true(isinstance(build(s, "Cash", *CASH), base), "`Cash` should inherit from `Instrument`.")


@check(
    "Instrument is abstract, and so is a subclass that cannot value itself",
    category="edge",
    concept="py.inheritance",
    feedback="Inherit from `ABC` and mark `market_value` with `@abstractmethod`. Python then refuses, "
    "with a TypeError, to create an `Instrument` or any subclass that has not defined `market_value`. "
    "A parent method that merely returns nothing or zero would let a forgotten instrument be valued.",
)
def abstract(s):
    base = player_class(s, "Instrument")
    refused(s, "Instrument", "Mystery", "USD", error=TypeError)

    class Unvalued(base):
        pass

    try:
        Unvalued("Mystery", "USD")
    except TypeError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Creating a subclass with no `market_value` raised {type(exc).__name__}, not TypeError."
        ) from None
    else:
        raise CheckFailed(
            "A subclass of `Instrument` that never defines `market_value` could be created. It should be "
            "refused with a TypeError."
        )

    class Valued(base):
        def market_value(self):
            return 1.0

    try:
        Valued("Sample", "USD")
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"A subclass that defines only `market_value` should be creatable, but it raised "
            f"{type(exc).__name__}: {exc}. `market_value` should be the only abstract method."
        ) from None


@check(
    "The currency is checked by the parent for every subclass, and cannot be reassigned",
    concept="py.encapsulation",
    feedback="Check the currency once, in `Instrument.__init__`, and every subclass that calls "
    "`super().__init__` inherits the rule. Keep the value in `self._currency` behind a `@property` with "
    "no setter: Python then raises AttributeError on assignment for you.",
)
def currency_guarded(s):
    refused(s, "Equity", "Nikkara Rail", "JPY", 1000, 12.0)
    refused(s, "Bond", "Nikkara Rail 3% 2030", "JPY", 100_000, 99.0, 0.03, 10)
    refused(s, "Fund", "Calder Asia Fund", "JPY", 100, 10.0)
    refused(s, "Cash", "JPY", 1_000_000.0)
    equity = build(s, "Equity", *EQUITY)
    try:
        equity.currency = "EUR"
    except AttributeError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f'`equity.currency = "EUR"` should raise AttributeError, but it raised {type(exc).__name__}: {exc}'
        ) from None
    else:
        raise CheckFailed('`equity.currency = "EUR"` should raise AttributeError, but the assignment was accepted.')
    expect.equal(read(equity, "currency", "equity"), "GBP", what="equity.currency after the refused assignment")


@check(
    "return_since is written once and gives the simple return of any instrument",
    concept="py.methods",
    feedback="The simple return is (value now - value then) / value then, as a decimal. Write it in "
    "`Instrument` using `self.market_value()`: the call runs whichever version belongs to the object, "
    "so one method serves every subclass and a bond's return includes its accrued interest.",
)
def return_once(s):
    base = player_class(s, "Instrument")
    expect.true(
        "return_since" in vars(base), "`return_since` should be defined in `Instrument`, so that every instrument inherits it."
    )
    for name in ("Equity", "Bond", "Fund", "Cash"):
        expect.true(
            "return_since" not in vars(player_class(s, name)),
            f"`{name}` defines its own `return_since`. Write it once, in `Instrument`; the subclass inherits it.",
        )
    expect.close(call(build(s, "Equity", *EQUITY), "return_since", 120_000.0, what="equity"), 0.0525, tol=1e-9, what="equity.return_since(120000.0)")
    expect.close(call(build(s, "Bond", *BOND), "return_since", 195_000.0, what="bond"), 3_600.0 / 195_000.0, tol=1e-9, what="bond.return_since(195000.0)")
    expect.close(call(build(s, "Fund", *FUND), "return_since", 320_000.0, what="fund"), -0.0625, tol=1e-9, what="fund.return_since(320000.0)")
    expect.close(call(build(s, "Cash", *CASH), "return_since", 40_000.0, what="cash"), 0.0, tol=1e-9, what="cash.return_since(40000.0)")


@check(
    "return_since refuses a previous value that is not above zero",
    category="edge",
    concept="py.exceptions",
    feedback="A return measured from zero is a division by zero, and one measured from a negative value "
    "has the wrong sign. Raise `ValueError` yourself, with a message, before dividing: a "
    "ZeroDivisionError from deep inside the method tells the caller nothing about what was wrong.",
)
def return_refuses(s):
    equity = build(s, "Equity", *EQUITY)
    method = read(equity, "return_since", "equity")
    expect.raises(ValueError, method, 0.0, what="equity.return_since(0.0)")
    expect.raises(ValueError, method, -120_000.0, what="equity.return_since(-120000.0)")


@check(
    "total_value adds a mixed list through one interface",
    concept="py.polymorphism",
    feedback="The total should be the sum of what the four holdings each report from `market_value()`. "
    "Ask each holding for its value and add the answers; the function should contain no test of what "
    "kind of holding it has been given.",
)
def total_mixed(s):
    holdings = [build(s, "Equity", *EQUITY), build(s, "Bond", *BOND), build(s, "Fund", *FUND), build(s, "Cash", *CASH)]
    fn = s.fn("total_value")
    try:
        total = fn(holdings)
        nothing = fn([])
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`total_value(holdings)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    own_values = sum(value(holding, label) for holding, label in zip(holdings, ["equity", "bond", "fund", "cash"]))
    expect.close(total, own_values, tol=1e-6, what="total_value([equity, bond, fund, cash])")
    expect.close(nothing, 0.0, what="total_value([])")


@check(
    "A kind of holding written after your code needs no change to it",
    concept="py.polymorphism",
    feedback="This check values a new subclass of `Instrument`, and an object from another system that "
    "has a `market_value()` but no ancestor in your family. If `total_value` asks what kind of thing each "
    "holding is, with `isinstance`, `type` or a list of known classes, every new holding means an edit. "
    "Ask the holding to value itself and accept the answer.",
)
def sixth_instrument(s):
    base = player_class(s, "Instrument")

    class Gold(base):
        def __init__(self, name, currency, ounces, price_per_ounce):
            super().__init__(name, currency)
            self.ounces = ounces
            self.price_per_ounce = price_per_ounce

        def market_value(self):
            return self.ounces * self.price_per_ounce

    class SurveyedProperty:
        def __init__(self, currency, valuation):
            self.currency = currency
            self.valuation = valuation

        def market_value(self):
            return self.valuation

    try:
        gold = Gold("Gold bullion", "GBP", 100, 1_850.00)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Creating a new subclass of `Instrument` that calls `super().__init__(name, currency)` raised "
            f"{type(exc).__name__}: {exc}"
        ) from None
    fn = s.fn("total_value")
    try:
        total = fn([gold, build(s, "Cash", *CASH)])
        with_house = fn([gold, SurveyedProperty("GBP", 750_000.0)])
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`total_value` raised {type(exc).__name__}: {exc} when given a kind of holding it had not seen.",
            raised=type(exc).__name__,
        ) from None
    expect.close(total, 225_000.0, tol=1e-6, what="total_value([gold, cash])")
    expect.close(with_house, 935_000.0, tol=1e-6, what="total_value([gold, surveyed_property])")
    expect.close(call(gold, "return_since", 180_000.0, what="gold"), 5_000.0 / 180_000.0, tol=1e-9, what="gold.return_since(180000.0)")
