from qcheck import check, expect

BOOK = {"HLX": 420_000, "ORB": 310_000, "VEX": 150_000, "KST": 90_000, "MRN": 30_000}
SECTORS = ["Industrials", "Energy", "Industrials", "Health Care", "Energy"]

DECIMAL = "A weight is a share of the whole book, written as a decimal: 42% of the book is 0.42."


@check("A position of 1,500 shares at 84.5 is worth 126,750", concept="py.tuples")
def value_basic(s):
    s.expect_call("position_value", ("HLX", 1_500, 65.0, 84.5), returns=126750.0)


@check(
    "Bought at 65.0 and now 84.5 is a return of 0.30",
    concept="py.tuples",
    feedback="The return on a position is measured against what was paid for it, exactly as in your first "
    "ticket: the change from cost price to current price, divided by cost price. Check which item of the "
    "tuple is which.",
)
def return_basic(s):
    s.expect_call("position_return", ("HLX", 1_500, 65.0, 84.5), returns=0.30, tol=1e-12)


@check("total_value adds up every position", concept="py.dicts")
def total_basic(s):
    s.expect_call("total_value", BOOK, returns=1_000_000)


@check("An empty book is worth 0", category="edge", concept="py.dicts")
def total_empty(s):
    s.expect_call("total_value", {}, returns=0)


@check("HLX is 0.42 of the book", concept="fin.portfolio_weights", feedback=DECIMAL)
def weight_basic(s):
    s.expect_call("weight_of", BOOK, "HLX", returns=0.42, tol=1e-12)


@check(
    "A ticker that is not held has a weight of 0.0",
    category="edge",
    concept="py.dicts",
    feedback="Square brackets raise a KeyError when the key is missing. `.get(key, default)` returns the "
    "default instead, which is the right behaviour when absence is an ordinary answer.",
)
def weight_absent(s):
    s.expect_call("weight_of", BOOK, "TRN", returns=0.0, tol=1e-12)


@check(
    "The weights of all the holdings sum to one",
    category="numerical",
    concept="fin.portfolio_weights",
    feedback="Every weight must be measured against the same total: the value of the whole book.",
)
def weights_sum(s):
    running = 0.0
    for ticker in BOOK:
        weight = s.call("weight_of", BOOK, ticker)
        expect.is_type(weight, (int, float), what=f"weight_of(book, {ticker!r})")
        running += weight
    expect.close(running, 1.0, tol=1e-12, what="the sum of weight_of(book, ticker) over every ticker")


@check(
    "unique_sectors gives the distinct names in alphabetical order",
    concept="py.sets",
    feedback="A set removes the repeats but has no order of its own. `sorted()` accepts a set and returns "
    "a list in alphabetical order.",
)
def sectors_basic(s):
    s.expect_call("unique_sectors", SECTORS, returns=["Energy", "Health Care", "Industrials"])


@check(
    "Your functions leave their inputs unchanged",
    category="quality",
    concept="py.lists",
    feedback="`sectors.sort()` reorders the caller's own list. `sorted(sectors)` returns a new one and "
    "leaves the original alone.",
)
def inputs_unchanged(s):
    s.expect_no_mutation("unique_sectors", list(SECTORS))
    s.expect_no_mutation("weight_of", dict(BOOK), "HLX")
    s.expect_no_mutation("total_value", dict(BOOK))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.tuples",
    feedback="A hidden case uses a book with a single position, a fund position with fractional units and "
    "a loss since purchase, market values that are floats, and a sector list with one distinct name. None "
    "of these needs special handling if each function asks its container the general question.",
)
def hidden_cases(s):
    s.expect_call("weight_of", {"GLB": 55_000.0}, "GLB", returns=1.0, tol=1e-12)
    s.expect_call("position_value", ("GLB", 1250.5, 16.0, 12.0), returns=15006.0, tol=1e-9)
    s.expect_call("position_return", ("GLB", 1250.5, 16.0, 12.0), returns=-0.25, tol=1e-12)
    s.expect_call("unique_sectors", ["Energy", "Energy", "Energy"], returns=["Energy"])
    s.expect_call("total_value", {"HLX": 126_750.0, "ORB": 98_400.5}, returns=225150.5, tol=1e-9)
