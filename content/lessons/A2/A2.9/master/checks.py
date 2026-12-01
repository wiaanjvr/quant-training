import tracemalloc

from qcheck import CheckFailed, check, expect

SHARE_IMMUTABLE = (
    "An object that cannot change is safe to share, so a scenario should place the base book's own "
    "`Position` objects in its list wherever the price is unchanged, and create a new object only where it "
    "differs."
)

ROWS = [
    ("Okafor", "HLX", 1_200.0, 104.25),
    ("Okafor", "ORB", 800.0, 41.50),
    ("Hartwell", "HLX", 300.0, 104.25),
    ("Hartwell", "VHG", 2_000.0, 12.00),
    ("Adeyemi", "KDR", 150.0, 310.00),
]


def run(s, what, name, *args):
    """Call the player's code on these exact objects (no defensive copy), so identity can be examined."""
    function = s.fn(name)
    try:
        return function(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def make_book(s, rows=ROWS):
    return [run(s, f"Position{row!r}", "Position", *row) for row in rows]


def values_of(position, what):
    try:
        return (position.client, position.ticker, position.quantity, position.price)
    except AttributeError:
        raise CheckFailed(f"`{what}` should be a `Position`, but it is {position!r}.") from None


def rows_of(book, what):
    expect.is_type(book, list, what=what)
    return [values_of(position, f"{what}[{index}]") for index, position in enumerate(book)]


def traced(build):
    """(peak bytes, result) of build(), measured with tracemalloc regardless of what the player left running."""
    if tracemalloc.is_tracing():
        tracemalloc.stop()
    tracemalloc.start()
    try:
        result = build()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return peak, result


def big_rows(count):
    """A deterministic book: `count` positions spread over 100 tickers and 300 clients."""
    return [
        (
            f"Client {(number * 13) % 300:03d}",
            f"T{(number * 37) % 100:03d}",
            100.0 + number % 50,
            20.0 + ((number * 37) % 100) * 1.5,
        )
        for number in range(count)
    ]


def value_of_rows(rows, new_prices):
    """What a scenario is worth, worked out from the raw rows without any of the player's code."""
    total = 0.0
    for _, ticker, quantity, price in rows:
        total += quantity * new_prices.get(ticker, price)
    return total


@check("Position holds four values, reports its market value and compares by value", concept="py.classes")
def position_record(s):
    what = 'Position("Okafor", "HLX", 1200.0, 104.25)'
    position = run(s, what, "Position", "Okafor", "HLX", 1_200.0, 104.25)
    expect.equal(values_of(position, what), ("Okafor", "HLX", 1_200.0, 104.25), what="the four attributes of " + what)
    expect.true(hasattr(position, "market_value"), f"`{what}` has no `market_value` method.")
    try:
        value = position.market_value()
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}.market_value()` raised {type(exc).__name__}: {exc}") from None
    expect.close(value, 125_100.0, tol=1e-9, what=f"{what}.market_value()")
    twin = run(s, what, "Position", "Okafor", "HLX", 1_200.0, 104.25)
    other = run(s, what, "Position", "Okafor", "HLX", 1_200.0, 99.00)
    expect.true(position == twin, "Two positions created with the same four values are not equal.")
    expect.true(position != other, "Two positions with different prices compare as equal.")


@check(
    "Position cannot be changed after it is created, and carries no __dict__",
    concept="py.slots",
    feedback="`@dataclass(frozen=True, slots=True)` gives both properties. Frozen is what makes a position "
    "safe to share between scenarios; slots is what makes thousands of them affordable.",
)
def position_frozen_and_slotted(s):
    what = 'Position("Okafor", "HLX", 1200.0, 104.25)'
    position = run(s, what, "Position", "Okafor", "HLX", 1_200.0, 104.25)
    try:
        position.price = 1.0
    except AttributeError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Assigning `position.price = 1.0` raised {type(exc).__name__}; the specification asks for AttributeError."
        ) from None
    else:
        raise CheckFailed(
            "`position.price = 1.0` succeeded. If a position can be changed, a scenario can overwrite the "
            "base book, which is what happened in June."
        )
    expect.true(
        not hasattr(position, "__dict__"),
        f"`{what}` has a `__dict__`: every position is carrying its own dictionary.",
    )


@check("reprice: new prices where asked, everything else as it was, and the base book untouched", concept="py.references")
def reprice_applies(s):
    book = make_book(s)
    before = rows_of(book, "book")
    originals = list(book)
    scenario = run(s, "reprice(book, new_prices)", "reprice", book, {"HLX": 90.0, "VHG": 10.5})
    expected = [
        ("Okafor", "HLX", 1_200.0, 90.0),
        ("Okafor", "ORB", 800.0, 41.50),
        ("Hartwell", "HLX", 300.0, 90.0),
        ("Hartwell", "VHG", 2_000.0, 10.5),
        ("Adeyemi", "KDR", 150.0, 310.00),
    ]
    expect.equal(rows_of(scenario, "reprice(book, new_prices)"), expected, what="the positions in reprice(book, new_prices)")
    expect.true(scenario is not book, "`reprice` returned the book it was given instead of a new list.")
    expect.true(
        len(book) == len(originals) and all(now is then for now, then in zip(book, originals)),
        "`reprice` changed the list it was given. The base book must hold the same objects, in the same order, "
        "after the call.",
    )
    expect.equal(rows_of(book, "book"), before, what="the base book after reprice(book, new_prices)")


@check(
    "reprice: a position the scenario does not touch is the very same object as in the base book",
    concept="py.references",
    feedback=SHARE_IMMUTABLE,
)
def reprice_shares_untouched(s):
    book = make_book(s)
    scenario = run(s, "reprice(book, new_prices)", "reprice", book, {"HLX": 90.0})
    rows_of(scenario, "reprice(book, new_prices)")
    expect.equal(len(scenario), len(book), what="len(reprice(book, new_prices))")
    for index in (1, 3, 4):
        expect.true(
            scenario[index] is book[index],
            f"`reprice(book, {{\"HLX\": 90.0}})[{index}]` is a copy of the base position ({book[index].ticker} was "
            "not repriced). An untouched position should be the same object, not an equal one.",
        )
    for index in (0, 2):
        expect.true(
            scenario[index] is not book[index],
            f"`reprice(book, {{\"HLX\": 90.0}})[{index}]` is the base book's own object, yet its price was meant to change.",
        )


@check("book_value: the sum of quantity times price", category="numerical", concept="py.generators")
def book_value_total(s):
    book = make_book(s)
    expected = 1_200.0 * 104.25 + 800.0 * 41.50 + 300.0 * 104.25 + 2_000.0 * 12.00 + 150.0 * 310.00
    expect.close(run(s, "book_value(book)", "book_value", book), expected, tol=1e-6, what="book_value(book)")
    expect.close(run(s, "book_value([])", "book_value", []), 0.0, tol=1e-9, what="book_value([])")


@check(
    "worst_scenario: the lowest value, the first of a tie, None for no shocks",
    category="edge",
    concept="py.memory_model",
    feedback="Carry the lowest value so far and its name through the loop, and replace them only when a "
    "scenario is strictly lower. That keeps the first of a tie and needs no list of scenarios.",
)
def worst_basic(s):
    book = make_book(s)
    base = 1_200.0 * 104.25 + 800.0 * 41.50 + 300.0 * 104.25 + 2_000.0 * 12.00 + 150.0 * 310.00
    shocks = {
        "Rates up": {"ORB": 40.00},
        "Miners down": {"KDR": 250.00},
        "Industrials down": {"HLX": 98.25},
        "Industrials again": {"HLX": 98.25},
    }
    result = run(s, "worst_scenario(book, shocks)", "worst_scenario", book, shocks)
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`worst_scenario(book, shocks)` should give a `(name, value)` tuple, but it gave {result!r}.",
    )
    # Miners down and Industrials down both take 9,000 off the book; Miners down is listed first.
    expect.equal(result[0], "Miners down", what="worst_scenario(book, shocks)[0]")
    expect.close(result[1], base - 9_000.0, tol=1e-6, what="worst_scenario(book, shocks)[1]")
    nothing = run(s, "worst_scenario(book, {})", "worst_scenario", book, {})
    expect.true(nothing is None, f"`worst_scenario(book, {{}})` should give None, but it gave {nothing!r}.")


@check(
    "One scenario costs less than a third of the memory of a full copy of the book",
    category="efficiency",
    concept="py.slots",
    feedback=SHARE_IMMUTABLE + " The check reprices two tickers out of a hundred in a 2,000-position book "
    "and compares what `tracemalloc` reports with the cost of creating every position again.",
)
def scenario_is_cheap(s):
    rows = big_rows(2_000)
    book = make_book(s, rows)
    position_class = s.fn("Position")
    reprice = s.fn("reprice")
    new_prices = {"T007": 11.0, "T042": 55.5}
    full_peak, _ = traced(lambda: [position_class(p.client, p.ticker, p.quantity, p.price) for p in book])
    try:
        scenario_peak, scenario = traced(lambda: reprice(book, new_prices))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`reprice(book, new_prices)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expected = [(client, ticker, quantity, new_prices.get(ticker, price)) for client, ticker, quantity, price in rows]
    expect.true(
        rows_of(scenario, "reprice(book, new_prices)") == expected,
        "On a 2,000-position book, `reprice` did not return the repriced positions in their original order.",
    )
    share = scenario_peak / full_peak
    expect.true(
        share < 1 / 3,
        f"Building one scenario over a 2,000-position book allocated {scenario_peak:,} bytes; copying every "
        f"position allocates {full_peak:,}. That is {share:.0%} of a full copy, and the specification asks "
        "for less than a third.",
    )


@check(
    "worst_scenario over 120 scenarios peaks below a tenth of the memory needed to keep them all",
    category="efficiency",
    concept="py.memory_model",
    feedback="An object is freed when the last reference to it goes. A list, a dict or a sorted collection "
    "of scenarios keeps every one of them alive until the end. Only the lowest value so far and its name "
    "need to survive from one scenario to the next.",
)
def worst_streams(s):
    rows = big_rows(2_000)
    book = make_book(s, rows)
    shocks = {
        f"Scenario {number:03d}": {
            f"T{(number * 7) % 100:03d}": 5.0 + number % 9,
            f"T{(number * 11 + 3) % 100:03d}": 400.0 - number,
        }
        for number in range(120)
    }
    values = {name: value_of_rows(rows, new_prices) for name, new_prices in shocks.items()}
    expected_name = min(values, key=values.get)
    position_class = s.fn("Position")
    reprice = s.fn("reprice")
    worst_scenario = s.fn("worst_scenario")
    first_shock = next(iter(shocks.values()))
    try:
        full_peak, _ = traced(lambda: [position_class(p.client, p.ticker, p.quantity, p.price) for p in book])
        one_peak, _ = traced(lambda: reprice(book, first_shock))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`reprice(book, new_prices)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        one_peak < full_peak / 3,
        "Each scenario is still close to a full copy of the book, so this measurement would say little. "
        "Make one scenario cheap first (the previous check), then come back to how many are alive at once.",
    )
    all_peak = one_peak * len(shocks)  # what 120 scenarios cost if every one of them is kept
    try:
        stream_peak, result = traced(lambda: worst_scenario(book, shocks))
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`worst_scenario(book, shocks)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        isinstance(result, tuple) and len(result) == 2,
        f"`worst_scenario(book, shocks)` should give a `(name, value)` tuple, but it gave {result!r}.",
    )
    expect.equal(result[0], expected_name, what="worst_scenario(book, shocks)[0]")
    expect.close(result[1], values[expected_name], rel=1e-9, tol=1e-6, what="worst_scenario(book, shocks)[1]")
    share = stream_peak / all_peak
    expect.true(
        share < 0.10,
        f"`worst_scenario` peaked at {stream_peak:,} bytes over 120 scenarios; holding all 120 scenarios at "
        f"once takes {all_peak:,}. That is {share:.0%}, and the specification asks for less than 10%.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.references",
    feedback="A hidden case asks for a scenario that changes nothing, or names tickers the book does not "
    "hold, and then edits the scenario's list. Sharing the positions is safe because they cannot change. "
    "Sharing the list is not, because a list can: every call must return a new one.",
)
def unchanged_scenario_is_a_new_list(s):
    book = make_book(s)
    for new_prices in ({}, {"TMS": 9.99}):
        scenario = run(s, "reprice(book, new_prices)", "reprice", book, new_prices)
        expect.equal(rows_of(scenario, "the scenario"), list(ROWS), what="the scenario")
        expect.true(scenario is not book, "the scenario is the base book's own list")
        expect.true(all(now is then for now, then in zip(scenario, book)), "untouched positions were duplicated")
        scenario.append(book[0])
        scenario.reverse()
        expect.true(len(book) == len(ROWS) and rows_of(book, "the book") == list(ROWS), "editing the scenario changed the base book")
    expect.equal(run(s, "reprice([], new_prices)", "reprice", [], {"HLX": 1.0}), [], what="a scenario of an empty book")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.memory_model",
    feedback="A hidden case builds a scenario on top of another scenario, and then asks for the worst of "
    "several. Each layer must leave the layers beneath it exactly as they were, and positions that no layer "
    "repriced must still be the base book's own objects, however many layers there are.",
)
def scenario_of_a_scenario(s):
    book = make_book(s)
    first = run(s, "reprice(book, new_prices)", "reprice", book, {"HLX": 90.0})
    first_rows = rows_of(first, "the first scenario")
    second = run(s, "reprice(scenario, new_prices)", "reprice", first, {"KDR": 280.0, "HLX": 85.0})
    expect.equal(
        rows_of(second, "the second scenario"),
        [
            ("Okafor", "HLX", 1_200.0, 85.0),
            ("Okafor", "ORB", 800.0, 41.50),
            ("Hartwell", "HLX", 300.0, 85.0),
            ("Hartwell", "VHG", 2_000.0, 12.00),
            ("Adeyemi", "KDR", 150.0, 280.0),
        ],
        what="the second scenario",
    )
    expect.equal(rows_of(first, "the first scenario"), first_rows, what="the first scenario afterwards")
    expect.equal(rows_of(book, "the book"), list(ROWS), what="the base book afterwards")
    expect.true(second[1] is book[1] and second[3] is book[3], "untouched positions were duplicated")
    expect.true(first[4] is book[4], "untouched positions were duplicated")
    shocks = {"Mild": {"HLX": 100.0}, "Severe": {"HLX": 60.0, "ORB": 30.0}, "Rally": {"VHG": 15.0}}
    result = run(s, "worst_scenario(book, shocks)", "worst_scenario", book, shocks)
    expect.true(isinstance(result, tuple) and len(result) == 2, "the result is not a (name, value) pair")
    expect.equal(result[0], "Severe", what="the name of the worst scenario")
    expect.close(result[1], value_of_rows(ROWS, shocks["Severe"]), tol=1e-6, what="the value of the worst scenario")
    expect.equal(rows_of(book, "the book"), list(ROWS), what="the base book afterwards")
