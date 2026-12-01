from qcheck import CheckFailed, check, expect

HELIX = ("HLX", 1500, 84.20)   # 126,300.00
ORBIS = ("ORB", 4000, 31.50)   # 126,000.00
KADER = ("KDR", 800, 12.25)    #   9,800.00
ESTATE = "Lindqvist Estate"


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


def build(s, name, *args, what=None):
    """Create an instance of a player's class. `what` is the call as the player would type it."""
    klass = player_class(s, name)
    what = what or call_text(name, args)
    try:
        return klass(*args)
    except Exception as exc:  # noqa: BLE001 - any failure in player code becomes a readable message
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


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
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Reading `{what}.{name}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def figure(obj, name, what):
    """Read something the specification says is a figure, not a call."""
    value = read(obj, name, what)
    if callable(value):
        raise CheckFailed(
            f"`{what}.{name}` is a method here, so it would need brackets. The specification asks for a "
            "figure that is read like an attribute: a property."
        )
    return value


def amount(obj, name, what):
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


def call(obj, name, *args, what, owner="book"):
    """Call a method of a player's object. `what` is the call as the player would type it."""
    method = read(obj, name, owner)
    if not callable(method):
        raise CheckFailed(f"`{what}` cannot be called: `{name}` is a {type(method).__name__}, not a method.")
    try:
        return method(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def call_refused(obj, name, *args, what, owner="book"):
    method = read(obj, name, owner)
    try:
        method(*args)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but it returned without complaint.")


def assign(obj, name, value, what):
    try:
        setattr(obj, name, value)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def assign_refused(obj, name, value, what):
    try:
        setattr(obj, name, value)
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise ValueError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise ValueError, but the assignment was accepted.")


def compare(operation, what):
    """Evaluate a comparison between player objects, which must give True or False."""
    try:
        result = operation()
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


def book_of(s, client, *lines):
    """A book holding one position per line, added in the order given."""
    book = build(s, "Book", client)
    for line in lines:
        position = build(s, "Position", *line)
        try:
            read(book, "add", "book")(position)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(
                f"`book.add({call_text('Position', line)})` on a new book raised {type(exc).__name__}: {exc}. "
                "A new book starts empty. If it already holds positions from another book, they are being "
                "kept on the class instead of on the instance.",
                raised=type(exc).__name__,
            ) from None
    return book


def tickers(positions, what):
    """The tickers of a list of player positions, in order."""
    if not isinstance(positions, list):
        raise CheckFailed(f"`{what}` should be a list of positions, but it is a {type(positions).__name__}.")
    return [read(position, "ticker", f"{what}[{index}]") for index, position in enumerate(positions)]


def prices_by_ticker(book):
    return {read(p, "ticker", "position"): amount(p, "price", "position") for p in call(book, "positions", what="book.positions()")}


@check(
    "A Position reads back its fields, and market_value follows the current price",
    concept="py.classes",
    feedback="`market_value` is a property computed from the quantity and the current price each time it "
    "is read. `__repr__` returns an f-string with `!r` on each field.",
)
def position_basics(s):
    position = build(s, "Position", *HELIX)
    expect.equal(read(position, "ticker", "position"), "HLX", what="position.ticker")
    expect.equal(figure(position, "quantity", "position"), 1500, what="position.quantity")
    expect.close(figure(position, "price", "position"), 84.20, what="position.price")
    expect.close(figure(position, "market_value", "position"), 126_300.0, tol=1e-6, what="position.market_value")
    assign(position, "price", 80.00, "position.price = 80.00")
    expect.close(
        figure(position, "market_value", "position"), 120_000.0, tol=1e-6, what="position.market_value after position.price = 80.00"
    )
    expect.equal(shown(build(s, "Position", *HELIX), "position"), "Position('HLX', 1500, 84.2)", what="repr(position)")


@check(
    "A Position cannot be created with, or later given, an impossible quantity or price",
    category="edge",
    concept="py.validation",
    feedback="Two rules, with two different boundaries: the quantity must be above zero, the price must "
    "not be negative. The price rule has to hold on assignment as well as at creation, which is what a "
    "property setter is for, and `__init__` should assign through it.",
)
def position_rules(s):
    refused(s, "Position", "KSC", 0, 164.90)
    refused(s, "Position", "ORB", -800, 31.50)
    refused(s, "Position", "ORB", 4000, -31.50)
    written_off = build(s, "Position", "ORB", 4000, 0.0)
    expect.close(amount(written_off, "market_value", "position"), 0.0, what='Position("ORB", 4000, 0.0).market_value')
    position = build(s, "Position", *ORBIS)
    assign_refused(position, "price", -31.50, "position.price = -31.50")
    expect.close(amount(position, "price", "position"), 31.50, what="position.price after the refused assignment")


@check(
    "Positions are equal on their three fields and order by market value",
    concept="py.dunder_methods",
    feedback="`==` calls `__eq__`; `sorted`, `min` and `max` compare with `<`, which calls `__lt__`. "
    "Without `__eq__` two identical positions are unequal, and without `__lt__` sorting them is a "
    "TypeError. Equality looks at ticker, quantity and price; the order looks at market value only.",
)
def position_compare(s):
    helix, orbis, kader = build(s, "Position", *HELIX), build(s, "Position", *ORBIS), build(s, "Position", *KADER)
    twin = build(s, "Position", *HELIX)
    expect.true(
        compare(lambda: helix == twin, "Position('HLX', 1500, 84.2) == Position('HLX', 1500, 84.2)"),
        "Two positions with the same ticker, quantity and price should be equal.",
    )
    expect.true(
        not compare(lambda: helix == build(s, "Position", "HLX", 1400, 84.20), "Position('HLX', 1500, 84.2) == Position('HLX', 1400, 84.2)"),
        "Positions with different quantities should not be equal.",
    )
    expect.true(compare(lambda: kader < orbis, "kader < orbis"), "`kader < orbis` should be True: 9,800 is less than 126,000.")
    expect.true(not compare(lambda: helix < orbis, "helix < orbis"), "`helix < orbis` should be False: 126,300 is not less than 126,000.")
    try:
        ordered = sorted([helix, kader, orbis])
        largest = max([kader, helix, orbis])
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Sorting three positions raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None
    expect.equal(tickers(ordered, "sorted([helix, kader, orbis])"), ["KDR", "ORB", "HLX"], what="the tickers of sorted([helix, kader, orbis])")
    expect.true(largest is helix, "`max([kader, helix, orbis])` should be the Helix position, the largest by market value.")


@check(
    "A Book takes one position per ticker and lists them largest first",
    concept="py.methods",
    feedback="Keep the positions in a container created inside `__init__` and reached only through the "
    "book's methods. A dict keyed by ticker makes the duplicate test a single `in`; raise before "
    "storing, so that the line already in the book is untouched.",
)
def book_positions(s):
    book = book_of(s, ESTATE, KADER, ORBIS, HELIX)
    expect.equal(read(book, "client", "book"), ESTATE, what="book.client")
    listed = call(book, "positions", what="book.positions()")
    expect.equal(tickers(listed, "book.positions()"), ["HLX", "ORB", "KDR"], what="the tickers of book.positions()")
    second_helix = build(s, "Position", "HLX", 200, 90.00)
    call_refused(book, "add", second_helix, what='book.add(Position("HLX", 200, 90.00)) when HLX is already held')
    listed = call(book, "positions", what="book.positions()")
    expect.equal(len(listed), 3, what="len(book.positions()) after the refused add")
    expect.equal(amount(listed[0], "quantity", "the Helix position"), 1500, what="the Helix quantity after the refused add")
    expect.equal(tickers(call(build(s, "Book", "Okafor Family Trust"), "positions", what="Book(...).positions()"), "positions()"), [], what="the positions of an empty book")


@check(
    "value() and weights() describe the book at current prices",
    concept="fin.portfolio_weights",
    feedback="A weight is a position's market value divided by the value of the whole book, as a "
    "decimal, so the weights of a book add up to 1. A book worth nothing has no weights: test for a "
    "total of zero before dividing.",
)
def book_value_weights(s):
    book = book_of(s, ESTATE, HELIX, ORBIS, KADER)
    expect.close(call(book, "value", what="book.value()"), 262_100.0, tol=1e-6, what="book.value()")
    weights = call(book, "weights", what="book.weights()")
    expect.is_type(weights, dict, what="book.weights()")
    expect.equal(sorted(weights), ["HLX", "KDR", "ORB"], what="the tickers in book.weights()")
    expect.close(weights["HLX"], 126_300.0 / 262_100.0, tol=1e-9, what='book.weights()["HLX"]')
    expect.close(weights["KDR"], 9_800.0 / 262_100.0, tol=1e-9, what='book.weights()["KDR"]')
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="sum(book.weights().values())")
    empty = build(s, "Book", ESTATE)
    expect.close(call(empty, "value", what="Book(...).value()"), 0.0, what="the value of an empty book")
    expect.equal(call(empty, "weights", what="Book(...).weights()"), {}, what="the weights of an empty book")


@check(
    "reprice applies the vendor's prices to the tickers the book holds",
    concept="py.dicts",
    feedback="The file is a dict of ticker to price covering the whole market. Apply an entry only if "
    "its ticker is in the book, and assign through the position's `price`, so that its rule still runs.",
)
def book_reprice(s):
    book = book_of(s, ESTATE, HELIX, ORBIS, KADER)
    call(book, "reprice", {"ORB": 33.10, "TMS": 19.99, "HLX": 80.00}, what='book.reprice({"ORB": 33.10, "TMS": 19.99, "HLX": 80.00})')
    prices = prices_by_ticker(book)
    expect.close(prices.get("ORB", 0.0), 33.10, what="the Orbis price after reprice")
    expect.close(prices.get("HLX", 0.0), 80.00, what="the Helix price after reprice")
    expect.close(prices.get("KDR", 0.0), 12.25, what="the Kader price, which was not in the file")
    expect.equal(len(prices), 3, what="the number of positions after reprice (TMS is not held)")
    expect.close(call(book, "value", what="book.value()"), 262_200.0, tol=1e-6, what="book.value() after reprice")
    listed = call(book, "positions", what="book.positions()")
    expect.equal(tickers(listed, "book.positions()"), ["ORB", "HLX", "KDR"], what="the tickers of book.positions() after reprice")


@check(
    "Books are equal when client and positions match, in any order; repr names the client",
    concept="py.dunder_methods",
    feedback="Order of insertion must not matter. Two dicts compare equal when they have the same keys "
    "with equal values, whatever order they were filled in, and the values are compared with your "
    "`Position.__eq__`. Two lists compare in order, which is not what Dev's reconciliation needs.",
)
def book_equality_repr(s):
    ours = book_of(s, ESTATE, HELIX, ORBIS, KADER)
    theirs = book_of(s, ESTATE, KADER, HELIX, ORBIS)
    expect.true(
        compare(lambda: ours == theirs, "ours == theirs"),
        "Two books for the same client holding equal positions should be equal, whatever order the positions were added in.",
    )
    other_client = book_of(s, "Okafor Family Trust", HELIX, ORBIS, KADER)
    expect.true(not compare(lambda: ours == other_client, "ours == other_client"), "Books for different clients should not be equal.")
    stale = book_of(s, ESTATE, HELIX, ("ORB", 4000, 31.40), KADER)
    expect.true(not compare(lambda: ours == stale, "ours == stale"), "Books whose Orbis prices differ should not be equal.")
    shorter = book_of(s, ESTATE, HELIX, ORBIS)
    expect.true(not compare(lambda: ours == shorter, "ours == shorter"), "A book with a position missing should not be equal.")
    expect.equal(shown(ours, "book"), "Book('Lindqvist Estate', positions=3)", what="repr(book)")


@check(
    "Two books share nothing",
    concept="py.classes",
    feedback="A dict or list assigned in the class body is one object shared by every Book. Whatever "
    "holds the positions must be created inside `__init__`, on `self`.",
)
def books_share_nothing(s):
    first = build(s, "Book", ESTATE)
    second = build(s, "Book", "Okafor Family Trust")
    call(first, "add", build(s, "Position", *HELIX), what="lindqvist.add(Position('HLX', 1500, 84.2))")
    expect.equal(
        tickers(call(second, "positions", what="okafor.positions()"), "okafor.positions()"),
        [],
        what="the tickers of okafor.positions() after adding Helix to the Lindqvist book only",
    )
    expect.close(call(second, "value", what="okafor.value()"), 0.0, what="okafor.value()")
    call(second, "add", build(s, "Position", "HLX", 300, 84.20), what="okafor.add(Position('HLX', 300, 84.2))")
    expect.close(call(first, "value", what="lindqvist.value()"), 126_300.0, tol=1e-6, what="lindqvist.value()")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case sends a price file in which one line meant for the book is impossible and "
    "the others are fine. Every position must end with the price it started with, including those "
    "listed before the bad line. Either test every price before changing any, or remember the old "
    "prices and put them back when an assignment is refused. An impossible price for a ticker the book "
    "does not hold is not the book's concern and must not stop the update.",
)
def reprice_all_or_nothing(s):
    lines = [("HLX", 1500, 84.20), ("ORB", 4000, 31.50), ("KDR", 800, 12.25), ("VHG", 600, 240.00)]
    book = book_of(s, ESTATE, *lines)
    before = prices_by_ticker(book)
    call_refused(
        book, "reprice", {"HLX": 85.00, "ORB": 32.00, "KDR": -12.25, "VHG": 241.00}, what="book.reprice(...)"
    )
    after = prices_by_ticker(book)
    for ticker, price in before.items():
        expect.close(after[ticker], price, what="a price after the refused file")
    expect.close(call(book, "value", what="book.value()"), 406_100.0, tol=1e-6, what="the value after the refused file")
    call(book, "reprice", {"TMS": -19.99, "ORB": 32.00}, what="book.reprice(...)")
    expect.close(prices_by_ticker(book)["ORB"], 32.00, what="a price after a file whose only bad line is for a ticker not held")
    call(book, "reprice", {}, what="book.reprice({})")
    expect.close(call(book, "value", what="book.value()"), 408_100.0, tol=1e-6, what="the value")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.dunder_methods",
    feedback="A hidden case does the awkward things real callers do. It empties and extends the list "
    "that `positions()` returned, which must leave the book as it was: hand out a new list each time. "
    "It compares a position and a book with objects of other kinds, which should give False and not an "
    "error: return `NotImplemented` from `__eq__` when `other` is not your class. It compares two "
    "different positions of equal market value, which are neither less than one another nor equal. And "
    "it asks for the weights of a book whose holdings have all been written off to zero.",
)
def awkward_callers(s):
    book = book_of(s, ESTATE, HELIX, ORBIS, KADER)
    handed_out = call(book, "positions", what="book.positions()")
    handed_out.clear()
    handed_out.append("not a position")
    expect.equal(len(call(book, "positions", what="book.positions()")), 3, what="the number of positions")
    expect.close(call(book, "value", what="book.value()"), 262_100.0, tol=1e-6, what="the value")

    position = build(s, "Position", *HELIX)
    expect.true(not compare(lambda: position == "HLX", "position == text"), "A position is not equal to a string.")
    expect.true(not compare(lambda: position == HELIX, "position == tuple"), "A position is not equal to a tuple.")
    expect.true(not compare(lambda: book == [position], "book == list"), "A book is not equal to a list.")
    expect.true(not compare(lambda: book == position, "book == position"), "A book is not equal to a position.")

    first = build(s, "Position", "TMS", 100, 10.00)
    second = build(s, "Position", "SLT", 50, 20.00)
    expect.true(not compare(lambda: first < second, "first < second"), "Equal market values: neither is less.")
    expect.true(not compare(lambda: second < first, "second < first"), "Equal market values: neither is less.")
    expect.true(not compare(lambda: first == second, "first == second"), "Different tickers: not equal.")

    worthless = book_of(s, ESTATE, ("PYR", 100, 0.0), ("SLT", 50, 0.0))
    expect.close(call(worthless, "value", what="book.value()"), 0.0, what="the value")
    expect.equal(call(worthless, "weights", what="book.weights()"), {}, what="the weights")
    call(worthless, "reprice", {"PYR": 3.00, "SLT": 2.00}, what="book.reprice(...)")
    weights = call(worthless, "weights", what="book.weights()")
    expect.close(weights["PYR"], 0.75, tol=1e-9, what="a weight after repricing")
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="the sum of the weights")
