from qcheck import CheckFailed, check, expect

HELIX = ("HLX", "Helix Therapeutics", "USD")
ORBIS = ("ORB", "Orbis Freight", "GBP")
HELIX_CALL = 'Security("HLX", "Helix Therapeutics", "USD")'

STORE_ON_SELF = (
    "`__init__` receives the new object as `self`. An argument becomes an attribute only when you assign "
    "it: `self.ticker = ticker`. A name that is not stored on `self` is gone when `__init__` returns."
)
AT_THE_DOOR = (
    "An invariant is enforced where the object is made. Test the argument inside `__init__` and "
    "`raise ValueError(...)` before anything is stored, so that an impossible object never exists."
)
REPR_RETURNS_TEXT = (
    "`__repr__` must return a string. Build it with an f-string that starts with the class name, and use "
    "`!r` on each attribute so that text keeps its quotes: `{self.ticker!r}` gives `'HLX'`."
)


def player_class(s, name):
    """The player's class, with a message written for someone who has only just met classes."""
    if name not in s.ns:
        raise CheckFailed(
            f"I could not find a class called `{name}`. Check the spelling (Python is case-sensitive) "
            f"and that it is defined with `class {name}` at the top level of your file."
        )
    found = s.ns[name]
    if not isinstance(found, type):
        raise CheckFailed(f"`{name}` exists but is a {type(found).__name__}, not a class.")
    return found


def build(s, name, *args, what):
    """Create an instance of a player's class. `what` is the call as the player would type it."""
    klass = player_class(s, name)
    try:
        return klass(*args)
    except Exception as exc:  # noqa: BLE001 - any failure in player code becomes a readable message
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refused(s, name, *args, what):
    """The constructor must raise ValueError for these arguments."""
    klass = player_class(s, name)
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
    """Read an attribute of a player's object."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise CheckFailed(
            f"`{what}.{name}` does not exist. Attributes are created by assigning to `self` inside "
            f"`__init__`: `self.{name} = ...`.",
            raised="AttributeError",
        ) from None


def value_of(position, what):
    """Call market_value() on a player's position."""
    method = read(position, "market_value", what)
    if not callable(method):
        raise CheckFailed(
            f"`{what}.market_value` is a {type(method).__name__}, not a method. In this challenge "
            "`market_value` is called with brackets: `position.market_value()`."
        )
    try:
        return method()
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}.market_value()` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def shown(obj, what):
    """repr() of a player's object."""
    try:
        return repr(obj)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`repr({what})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def helix_security(s):
    return build(s, "Security", *HELIX, what=HELIX_CALL)


@check("Security keeps its ticker, name and currency", concept="py.classes", feedback=STORE_ON_SELF)
def security_fields(s):
    security = helix_security(s)
    expect.equal(read(security, "ticker", "security"), "HLX", what="security.ticker")
    expect.equal(read(security, "name", "security"), "Helix Therapeutics", what="security.name")
    expect.equal(read(security, "currency", "security"), "USD", what="security.currency")


@check("repr(security) reads like the call that built it", concept="py.dunder_methods", feedback=REPR_RETURNS_TEXT)
def security_repr(s):
    expect.equal(
        shown(helix_security(s), "security"), "Security('HLX', 'Helix Therapeutics', 'USD')", what="repr(security)"
    )


@check(
    "A currency the firm does not deal in is refused",
    category="edge",
    concept="py.validation",
    feedback="The four currencies are a class attribute, shared by every Security: `self.CURRENCIES` or "
    "`Security.CURRENCIES`. Test membership with `not in` and raise before storing anything.",
)
def security_currency(s):
    refused(s, "Security", "NKR", "Nikkara Rail", "JPY", what='Security("NKR", "Nikkara Rail", "JPY")')
    for currency in ("USD", "GBP", "EUR", "ZAR"):
        build(s, "Security", "HLX", "Helix Therapeutics", currency, what=f'Security("HLX", "Helix Therapeutics", "{currency}")')


@check("Position keeps its security, quantity and price", concept="py.classes", feedback=STORE_ON_SELF)
def position_fields(s):
    security = helix_security(s)
    position = build(s, "Position", security, 1500, 84.20, what="Position(security, 1500, 84.20)")
    expect.true(
        read(position, "security", "position") is security,
        "`position.security` should be the very Security object the position was given.",
    )
    expect.equal(read(position, "quantity", "position"), 1500, what="position.quantity")
    expect.close(read(position, "price", "position"), 84.20, what="position.price")
    expect.equal(
        read(read(position, "security", "position"), "currency", "position.security"),
        "USD",
        what="position.security.currency",
    )


@check(
    "market_value() is quantity times price",
    concept="py.methods",
    feedback="A method reaches the object's own data through `self`: `self.quantity` and `self.price`. "
    "It must `return` the product; a method with no `return` gives None.",
)
def position_value(s):
    position = build(s, "Position", helix_security(s), 1500, 84.20, what="Position(security, 1500, 84.20)")
    expect.close(value_of(position, "position"), 126_300.0, tol=1e-6, what="Position(security, 1500, 84.20).market_value()")
    units = build(s, "Position", helix_security(s), 250.5, 12.40, what="Position(security, 250.5, 12.40)")
    expect.close(value_of(units, "position"), 3_106.2, tol=1e-6, what="Position(security, 250.5, 12.40).market_value()")


@check(
    "Every position has its own state, and market_value() reads it when called",
    concept="py.methods",
    feedback="Attributes belong to `self`, one set per object. And a figure that can be worked out from "
    "the object's state should be worked out when it is asked for. A total stored in `__init__` is out of "
    "date the moment the quantity or the price changes.",
)
def own_state(s):
    helix = build(s, "Position", helix_security(s), 1500, 84.20, what="Position(helix, 1500, 84.20)")
    orbis = build(s, "Position", build(s, "Security", *ORBIS, what='Security("ORB", "Orbis Freight", "GBP")'), 4000, 31.50, what="Position(orbis, 4000, 31.50)")
    expect.close(value_of(helix, "helix_position"), 126_300.0, tol=1e-6, what="helix_position.market_value()")
    expect.close(value_of(orbis, "orbis_position"), 126_000.0, tol=1e-6, what="orbis_position.market_value()")
    try:
        helix.quantity = 1000
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`helix_position.quantity = 1000` raised {type(exc).__name__}: {exc}. In this challenge "
            "`quantity` is a plain attribute."
        ) from None
    expect.close(
        value_of(helix, "helix_position"),
        84_200.0,
        tol=1e-6,
        what="helix_position.market_value() after helix_position.quantity = 1000",
    )
    expect.close(
        value_of(orbis, "orbis_position"),
        126_000.0,
        tol=1e-6,
        what="orbis_position.market_value() after changing only the Helix position",
    )


@check("A negative quantity or a negative price is refused", category="edge", concept="py.validation", feedback=AT_THE_DOOR)
def refuses_negative(s):
    security = helix_security(s)
    refused(s, "Position", security, 1500, -84.20, what="Position(security, 1500, -84.20)")
    refused(s, "Position", security, -800, 84.20, what="Position(security, -800, 84.20)")


@check(
    "Zero is allowed: a sold-out line and a written-off holding are both real",
    category="edge",
    concept="py.validation",
    feedback="The rule is 'not negative', which is `< 0`. Testing `<= 0` would refuse a line that has "
    "been sold out and a holding that has been written down to nothing, and both happen.",
)
def accepts_zero(s):
    security = helix_security(s)
    sold_out = build(s, "Position", security, 0, 84.20, what="Position(security, 0, 84.20)")
    expect.close(value_of(sold_out, "position"), 0.0, what="Position(security, 0, 84.20).market_value()")
    written_off = build(s, "Position", security, 1500, 0.0, what="Position(security, 1500, 0.0)")
    expect.close(value_of(written_off, "position"), 0.0, what="Position(security, 1500, 0.0).market_value()")


@check("repr(position) shows the security, the quantity and the price", concept="py.dunder_methods", feedback=REPR_RETURNS_TEXT)
def position_repr(s):
    position = build(s, "Position", helix_security(s), 1500, 84.20, what="Position(security, 1500, 84.20)")
    expect.equal(
        shown(position, "position"),
        "Position(Security('HLX', 'Helix Therapeutics', 'USD'), 1500, 84.2)",
        what="repr(position)",
    )


@check(
    "position_from_row builds a Position from a dict row, and lets the classes refuse a bad one",
    concept="py.dicts",
    feedback="Read each field from the row by its key, build a Security from three of them and a "
    "Position from that security and the other two. The function needs no `if` of its own, and it must "
    "not catch the ValueError the classes raise: a bad row should stop the load, loudly.",
)
def from_row(s):
    position_class = player_class(s, "Position")
    row = {"ticker": "ORB", "name": "Orbis Freight", "currency": "GBP", "quantity": 4000, "price": 31.5}
    position = s.call("position_from_row", row)
    expect.true(
        isinstance(position, position_class),
        f"`position_from_row(row)` should return a Position, but it returned a value of type {type(position).__name__}.",
    )
    security = read(position, "security", "position_from_row(row)")
    expect.equal(read(security, "ticker", "position_from_row(row).security"), "ORB", what="position_from_row(row).security.ticker")
    expect.equal(read(security, "name", "position_from_row(row).security"), "Orbis Freight", what="position_from_row(row).security.name")
    expect.equal(read(security, "currency", "position_from_row(row).security"), "GBP", what="position_from_row(row).security.currency")
    expect.equal(read(position, "quantity", "position_from_row(row)"), 4000, what="position_from_row(row).quantity")
    expect.close(value_of(position, "position_from_row(row)"), 126_000.0, tol=1e-6, what="position_from_row(row).market_value()")
    negative_price = dict(row, price=-31.5)
    expect.raises(ValueError, s.fn("position_from_row"), negative_price, what="position_from_row(row_with_a_price_of_minus_31.5)")
    unknown_currency = dict(row, currency="JPY")
    expect.raises(ValueError, s.fn("position_from_row"), unknown_currency, what='position_from_row(row_with_currency_"JPY")')
