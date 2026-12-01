from qcheck import CheckFailed, check, expect

ORBIS = 'Position("ORB", 4000, 31.50)'

ONE_RULE = (
    "A property runs your code on every assignment. Put the test in the setter, raise before the new "
    "value is stored, and have `__init__` assign `self.price = price` so that creation uses the same rule."
)
TEST_THEN_CHANGE = (
    "Two rules: the size of a trade must be above zero, so a size of zero is refused as well as a "
    "negative one, and a sale cannot exceed the quantity held. Make every test before the first change. "
    "If a method alters the quantity or the list of trades and only then discovers the trade is "
    "impossible, the position is left half-updated."
)


def player_class(s, name="Position"):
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


def build(s, *args, what):
    """Create a Position. `what` is the call as the player would type it."""
    klass = player_class(s)
    try:
        return klass(*args)
    except Exception as exc:  # noqa: BLE001 - any failure in player code becomes a readable message
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def orbis(s):
    return build(s, "ORB", 4000, 31.50, what=ORBIS)


def refused(s, *args, what):
    """The constructor must raise ValueError for these arguments."""
    klass = player_class(s)
    try:
        klass(*args)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but the position was created without complaint.")


def read(obj, name, what="position"):
    """Read an attribute or property of a player's object."""
    try:
        return getattr(obj, name)
    except AttributeError as exc:
        raise CheckFailed(f"Reading `{what}.{name}` raised AttributeError: {exc}", raised="AttributeError") from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Reading `{what}.{name}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def figure(obj, name, what="position"):
    """Read something the specification says is a figure, not a call."""
    value = read(obj, name, what)
    if callable(value):
        raise CheckFailed(
            f"`{what}.{name}` is a method here, so it would need brackets. The specification asks for a "
            "figure that is read like an attribute: decorate the method with `@property`."
        )
    return value


def amount(obj, name, what="position"):
    """Like figure, but forgiving: only the first check insists that a figure is not a method."""
    value = read(obj, name, what)
    if callable(value):
        try:
            return value()
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"`{what}.{name}()` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
            ) from None
    return value


def assign(obj, name, value, what):
    try:
        setattr(obj, name, value)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def assign_refused(obj, name, value, what, error=ValueError):
    try:
        setattr(obj, name, value)
    except error:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise {error.__name__}, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise {error.__name__}, but the assignment was accepted.")


def trade(obj, name, size, what):
    """Call buy or sell."""
    method = read(obj, name)
    try:
        return method(size)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def trade_refused(obj, name, size, what):
    method = read(obj, name)
    try:
        method(size)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but the trade went through.")


def same(first, second, what):
    """Evaluate first == second on player objects."""
    try:
        result = first == second
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, bool):
        raise CheckFailed(f"`{what}` should be True or False, but it gave {result!r}.")
    return result


def shown(obj, what):
    try:
        return repr(obj)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`repr({what})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


@check(
    "A position reads back its ticker, quantity, price and market value",
    concept="py.classes",
    feedback="`ticker` can be a plain attribute. `quantity`, `price` and `market_value` are properties: "
    "methods decorated with `@property`, read without brackets.",
)
def reads_back(s):
    position = orbis(s)
    expect.equal(read(position, "ticker"), "ORB", what="position.ticker")
    expect.equal(figure(position, "quantity"), 4000, what="position.quantity")
    expect.close(figure(position, "price"), 31.50, what="position.price")
    expect.close(figure(position, "market_value"), 126_000.0, tol=1e-6, what="position.market_value")


@check(
    "A position cannot be created with a negative quantity or price; zero is allowed",
    category="edge",
    concept="py.validation",
    feedback="The rules are 'not negative', which is `< 0`. Test the quantity in `__init__`, and let the "
    "price reach its setter by assigning `self.price = price`.",
)
def creation_rules(s):
    refused(s, "ORB", 4000, -31.50, what='Position("ORB", 4000, -31.50)')
    refused(s, "ORB", -1000, 31.50, what='Position("ORB", -1000, 31.50)')
    empty = build(s, "ORB", 0, 31.50, what='Position("ORB", 0, 31.50)')
    expect.close(amount(empty, "market_value"), 0.0, what='Position("ORB", 0, 31.50).market_value')
    written_off = build(s, "ORB", 4000, 0.0, what='Position("ORB", 4000, 0.0)')
    expect.close(amount(written_off, "market_value"), 0.0, what='Position("ORB", 4000, 0.0).market_value')


@check(
    "Assigning a price runs the rule: a negative price is refused and the old one stays",
    concept="py.methods",
    feedback=ONE_RULE,
)
def price_setter(s):
    position = orbis(s)
    assign(position, "price", 33.10, "position.price = 33.10")
    expect.close(amount(position, "price"), 33.10, what="position.price after position.price = 33.10")
    expect.close(
        amount(position, "market_value"), 132_400.0, tol=1e-6, what="position.market_value after position.price = 33.10"
    )
    assign_refused(position, "price", -31.50, "position.price = -31.50")
    expect.close(amount(position, "price"), 33.10, what="position.price after the refused assignment")
    assign(position, "price", 0.0, "position.price = 0.0")
    expect.close(amount(position, "market_value"), 0.0, what="position.market_value after position.price = 0.0")


@check(
    "quantity and market_value can be read but not assigned",
    concept="py.methods",
    feedback="A property that has a getter and no setter is read-only: Python raises AttributeError on "
    "assignment without any code from you. Keep the real quantity in `self._quantity`.",
)
def read_only(s):
    position = orbis(s)
    assign_refused(position, "quantity", 9, "position.quantity = 9", error=AttributeError)
    expect.equal(amount(position, "quantity"), 4000, what="position.quantity after the refused assignment")
    assign_refused(position, "market_value", 1.0, "position.market_value = 1.0", error=AttributeError)
    expect.close(amount(position, "market_value"), 126_000.0, tol=1e-6, what="position.market_value")


@check(
    "buy and sell change the quantity and record signed trades in order",
    concept="py.methods",
    feedback="A method changes the object's state through `self`. `buy` adds to the internal quantity and "
    "appends the size to `self.trades`; `sell` subtracts and appends the size with a minus sign.",
)
def trading(s):
    position = orbis(s)
    expect.equal(read(position, "trades"), [], what="position.trades on a new position")
    trade(position, "buy", 500, "position.buy(500)")
    expect.equal(amount(position, "quantity"), 4500, what="position.quantity after position.buy(500)")
    trade(position, "sell", 1500, "position.sell(1500)")
    expect.equal(amount(position, "quantity"), 3000, what="position.quantity after buying 500 and selling 1500")
    expect.close(amount(position, "market_value"), 94_500.0, tol=1e-6, what="position.market_value after the two trades")
    expect.equal(read(position, "trades"), [500, -1500], what="position.trades after buying 500 and selling 1500")


@check(
    "A refused trade raises ValueError and changes nothing",
    category="edge",
    concept="py.validation",
    feedback=TEST_THEN_CHANGE,
)
def refused_trades(s):
    position = orbis(s)
    trade_refused(position, "sell", 5000, "position.sell(5000) with 4000 held")
    trade_refused(position, "sell", 0, "position.sell(0)")
    trade_refused(position, "buy", 0, "position.buy(0)")
    trade_refused(position, "buy", -500, "position.buy(-500)")
    trade_refused(position, "sell", -500, "position.sell(-500)")
    expect.equal(amount(position, "quantity"), 4000, what="position.quantity after five refused trades")
    expect.equal(read(position, "trades"), [], what="position.trades after five refused trades")


@check(
    "Every position has its own list of trades",
    concept="py.classes",
    feedback="A list assigned in the class body is one list shared by every position. State that belongs "
    "to one object is created inside `__init__`: `self.trades = []`.",
)
def own_trades(s):
    first = orbis(s)
    second = build(s, "HLX", 1500, 84.20, what='Position("HLX", 1500, 84.20)')
    trade(first, "buy", 250, "orbis.buy(250)")
    expect.equal(read(second, "trades", "helix"), [], what="helix.trades after a trade in Orbis only")
    expect.equal(read(first, "trades", "orbis"), [250], what="orbis.trades")
    expect.equal(amount(second, "quantity", "helix"), 1500, what="helix.quantity after a trade in Orbis only")


@check(
    "== compares ticker, quantity and price, and repr reads like the constructor call",
    concept="py.dunder_methods",
    feedback="Without `__eq__`, `==` asks whether two names refer to the same object. Define `__eq__` to "
    "compare the three fields, and begin it with `if not isinstance(other, Position): return "
    "NotImplemented`, so that a comparison with something else is False instead of an AttributeError. "
    "`__repr__` returns an f-string with `!r` on each field.",
)
def equality_and_repr(s):
    ours = orbis(s)
    theirs = orbis(s)
    expect.true(same(ours, theirs, f"{ORBIS} == {ORBIS}"), f"`{ORBIS} == {ORBIS}` should be True: the three fields match.")
    for args, text in [
        (("ORC", 4000, 31.50), 'Position("ORC", 4000, 31.50)'),
        (("ORB", 4001, 31.50), 'Position("ORB", 4001, 31.50)'),
        (("ORB", 4000, 31.51), 'Position("ORB", 4000, 31.51)'),
    ]:
        other = build(s, *args, what=text)
        expect.true(not same(ours, other, f"{ORBIS} == {text}"), f"`{ORBIS} == {text}` should be False.")
    expect.true(
        not same(ours, ("ORB", 4000, 31.50), 'position == ("ORB", 4000, 31.50)'),
        '`position == ("ORB", 4000, 31.50)` should be False: a tuple is not a Position.',
    )
    expect.true(not same(ours, "ORB", 'position == "ORB"'), '`position == "ORB"` should be False.')
    expect.equal(shown(ours, "position"), "Position('ORB', 4000, 31.5)", what="repr(position)")


@check(
    "The class, buy, sell and each property carry a docstring",
    category="quality",
    concept="py.functions",
    feedback="A docstring is the first statement in the body: one line saying what the method returns or "
    "does, and in what units. A property's docstring goes on its getter, the method under `@property`.",
)
def docstrings(s):
    klass = player_class(s)
    expect.true(bool(klass.__doc__), "`Position` has no docstring. Say in one line what a Position is.")
    for name in ("buy", "sell", "quantity", "price", "market_value"):
        member = getattr(klass, name, None)
        expect.true(member is not None, f"`Position.{name}` should be a method or a property defined in the class body.")
        expect.true(bool(getattr(member, "__doc__", None)), f"`{name}` has no docstring.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.dunder_methods",
    feedback="A hidden case trades a position and then compares it. Equality is about what the position "
    "holds now, not how it got there: after buying and selling the same amount it equals an untouched "
    "twin, and after a price change it no longer does. Selling the whole holding is a legitimate trade "
    "that leaves a quantity of zero, `!=` must agree with `==`, and quantities need not be whole "
    "numbers: fund units are held in fractions.",
)
def state_not_history(s):
    traded = build(s, "KDR", 800, 12.25, what="Position(...)")
    untouched = build(s, "KDR", 800, 12.25, what="Position(...)")
    trade(traded, "buy", 200, "position.buy(...)")
    trade(traded, "sell", 200, "position.sell(...)")
    expect.true(same(traded, untouched, "first == second"), "Two positions holding the same things should be equal.")
    try:
        differs = traded != untouched
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`!=` raised {type(exc).__name__}", raised=type(exc).__name__) from None
    expect.true(differs is False, "`!=` should be False for equal positions.")
    assign(traded, "price", 12.30, "position.price = ...")
    expect.true(not same(traded, untouched, "first == second"), "A different price should make them unequal.")
    trade(untouched, "sell", 800, "position.sell(...)")
    expect.equal(amount(untouched, "quantity"), 0, what="the quantity after selling everything")
    expect.equal(read(untouched, "trades"), [-800], what="the trades")
    units = build(s, "VHG", 250.5, 12.40, what="Position(...)")
    trade(units, "sell", 0.5, "position.sell(...)")
    expect.close(amount(units, "market_value"), 3_100.0, tol=1e-6, what="the market value")
