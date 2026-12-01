import json
import time

from qcheck import CheckFailed, check, expect, short

RATES = {"GBP": 1.27, "EUR": 1.08, "ZAR": 0.055}  # US dollars per one unit of each currency

NEVER_GUESS = (
    "Amounts in different currencies are never added without a rate. `rates` maps a currency to the "
    "number of base-currency units one unit of it buys; the base currency is worth exactly one of itself "
    "and needs no entry; a currency with no rate is a KeyError, never a silent 1.0."
)
THROUGH_THE_INTERFACE = (
    "A portfolio values a position by asking it for its market value and its currency. It should not "
    "need to know what kind of instrument is inside."
)
STREAM = (
    "A stream produces one item at a time, on demand. A generator function does this naturally: nothing "
    "runs until the first item is asked for, and it pauses at each `yield`. Building a list first and "
    "returning it reads everything before the caller has seen anything."
)


# ---- helpers ------------------------------------------------------------------------------


def lookup(s, name):
    if not s.has(name):
        raise CheckFailed(
            f"I could not find `{name}`. The specification names it exactly, and it must be defined at "
            "the top level of your file."
        )
    return s.ns[name]


def call_text(name, fields):
    return f"{name}({', '.join(f'{key}={short(value)}' for key, value in fields.items())})"


def build(s, class_name, /, **fields):
    """Construct one of the player's classes, turning any failure into a readable message."""
    target = lookup(s, class_name)
    try:
        return target(**fields)
    except CheckFailed:
        raise
    except Exception as exc:
        raise CheckFailed(
            f"`{call_text(class_name, fields)}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def member(obj, name):
    """Read an attribute or property the specification promises."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise CheckFailed(f"A `{type(obj).__name__}` has no `{name}`. The specification promises one.") from None
    except Exception as exc:
        raise CheckFailed(
            f"Reading `{name}` of a `{type(obj).__name__}` raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None


def invoke(obj, method, *args, **kwargs):
    """Call a method the specification promises, turning any failure into a readable message."""
    bound = member(obj, method)
    parts = [short(a) for a in args] + [f"{key}={short(value)}" for key, value in kwargs.items()]
    label = f"portfolio.{method}({', '.join(parts)})"
    try:
        return bound(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def must_raise(expected, why, label, function, *args, **kwargs):
    try:
        result = function(*args, **kwargs)
    except expected:
        return
    except Exception as exc:
        raise CheckFailed(
            f"`{label}` should raise {expected.__name__} because {why}, but it raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(f"`{label}` should raise {expected.__name__} because {why}, but it returned {short(result)}.")


def identifiers(positions):
    return [member(member(position, "instrument"), "identifier") for position in positions]


def expect_values(actual, expected, what):
    expect.is_type(actual, dict, what=what)
    expect.equal(sorted(actual), sorted(expected), what=f"the keys of {what}")
    for key, value in expected.items():
        expect.close(actual[key], value, tol=1e-6, what=f"{what}[{key!r}]")


BULLION = {"identifier": "XAU-VAULT", "currency": "USD", "asset_class": "commodity", "unit_value": 2_650.0}


def _constant(value):
    return property(lambda self: value)


def with_unseen_instrument(base, scenario):
    """Run `scenario` with vaulted gold, an instrument written after the library.

    The specification does not say how `Instrument` is built, so the new type is offered in each of
    the ways a colleague might reasonably write it. The library passes if it can value any one of them.
    """

    def registered():
        bullion = type("Bullion", (), dict(BULLION))
        if hasattr(base, "register"):
            base.register(bullion)
        return bullion()

    def subclass_with_four_members():
        return type("Bullion", (base,), {name: _constant(value) for name, value in BULLION.items()})()

    def subclass_built_with_identity():
        derived = {name: _constant(BULLION[name]) for name in ("asset_class", "unit_value")}
        return type("Bullion", (base,), derived)(identifier=BULLION["identifier"], currency=BULLION["currency"])

    first_failure = None
    for make in (registered, subclass_with_four_members, subclass_built_with_identity):
        try:
            scenario(make())
            return
        except CheckFailed as failure:
            first_failure = first_failure or failure
        except Exception as exc:
            first_failure = first_failure or CheckFailed(
                f"A new instrument type could not be used: {type(exc).__name__}: {exc}", raised=type(exc).__name__
            )
    raise first_failure


def equity(s, identifier, currency, price, quantity):
    share = build(s, "Equity", identifier=identifier, currency=currency, price=price)
    return build(s, "Position", instrument=share, quantity=quantity)


def cash(s, currency, balance):
    return build(s, "Position", instrument=build(s, "Cash", currency=currency), quantity=balance)


def house_fund(s):
    """A USD fund: 10,000 JNF at 132.57 plus 250,000 cash, with 100,000 units in issue."""
    holdings = [equity(s, "JNF", "USD", 132.57, 10_000), cash(s, "USD", 250_000.0)]
    return build(s, "Fund", identifier="VHGEF", currency="USD", units_in_issue=100_000, holdings=holdings)


def okafor_positions(s):
    """The seven positions of okafor_positions.jsonl. In US dollars at RATES they are worth 2,833,371.50."""
    sterling_bond = build(
        s, "Bond", identifier="ALD-4.25-2031", currency="GBP", clean_price=98.75, coupon_rate=0.0425, days_accrued=73
    )
    rand_bond = build(
        s, "Bond", identifier="DVR-8.875-2035", currency="ZAR", clean_price=91.20, coupon_rate=0.08875, days_accrued=146
    )
    return [
        equity(s, "ALD", "USD", 66.43, 12_000),  # 797,160.00 USD
        equity(s, "BWS", "GBP", 10.59, 45_000),  # 476,550.00 GBP = 605,218.50 USD
        build(s, "Position", instrument=sterling_bond, quantity=400_000),  # 398,400.00 GBP = 505,968.00 USD
        build(s, "Position", instrument=rand_bond, quantity=6_000_000),  # 5,685,000.00 ZAR = 312,675.00 USD
        cash(s, "USD", 185_000.0),
        cash(s, "EUR", -42_000.0),  # an overdraft: -45,360.00 USD
        build(s, "Position", instrument=house_fund(s), quantity=30_000),  # 472,710.00 USD
    ]


def okafor(s, base_currency="USD"):
    return build(
        s, "Portfolio", name="Okafor Family Trust", base_currency=base_currency, positions=okafor_positions(s)
    )


OKAFOR_USD = 2_833_371.50


# ---- visible checks ---------------------------------------------------------------------------


@check(
    "A portfolio holds positions in the order they were added",
    concept="py.classes",
    feedback="A portfolio is a container with a name and a base currency. `len()` counts its positions, "
    "iterating gives them back in the order added, as many times as asked, and `add` appends one.",
)
def portfolio_container(s):
    empty = build(s, "Portfolio", name="New client", base_currency="GBP")
    expect.equal(member(empty, "name"), "New client", what="Portfolio(...).name")
    expect.equal(member(empty, "base_currency"), "GBP", what="Portfolio(...).base_currency")
    expect.equal(len(empty), 0, what="len(Portfolio(...)) with no positions")
    expect.close(invoke(empty, "value", {}), 0.0, what="value({}) of an empty portfolio")

    positions = okafor_positions(s)
    for position in positions[:3]:
        invoke(empty, "add", position)
    expect.equal(len(empty), 3, what="len(portfolio) after three calls to add")
    expect.equal(identifiers(empty), ["ALD", "BWS", "ALD-4.25-2031"], what="identifiers in the order added")
    expect.equal(identifiers(empty), ["ALD", "BWS", "ALD-4.25-2031"], what="identifiers on a second pass")
    another = build(s, "Portfolio", name="Another client", base_currency="GBP")
    expect.true(
        len(another) == 0,
        f"A brand-new portfolio already holds {len(another)} positions: the ones just added to a different "
        "portfolio. Each portfolio needs a list of its own, created when it is built.",
    )

    full = okafor(s)
    expect.equal(len(full), 7, what="len(Portfolio(..., positions=[seven positions]))")
    expect.equal(
        identifiers(full),
        ["ALD", "BWS", "ALD-4.25-2031", "DVR-8.875-2035", "CASH.USD", "CASH.EUR", "VHGEF"],
        what="identifiers of a portfolio built from a list of positions",
    )
    must_raise(
        ValueError, "CHF is not one of the firm's four currencies", 'Portfolio(name="X", base_currency="CHF")',
        lookup(s, "Portfolio"), name="X", base_currency="CHF",
    )


@check(
    "value converts every position into the base currency",
    category="numerical",
    concept="py.polymorphism",
    feedback=NEVER_GUESS + " " + THROUGH_THE_INTERFACE,
)
def value_in_base(s):
    expect.close(invoke(okafor(s), "value", RATES), OKAFOR_USD, tol=1e-6, what="value(rates) in USD")
    # The same holdings for a sterling client: pounds per dollar, per euro and per rand.
    sterling = invoke(okafor(s, base_currency="GBP"), "value", {"USD": 0.79, "EUR": 0.85, "ZAR": 0.043})
    expect.close(sterling, 2_233_052.30, tol=1e-6, what="value(rates) of the same holdings with a GBP base")
    dollars_only = build(
        s, "Portfolio", name="Dollar book", base_currency="USD",
        positions=[equity(s, "ALD", "USD", 66.43, 12_000), cash(s, "USD", 185_000.0)],
    )
    expect.close(
        invoke(dollars_only, "value", {}), 982_160.0, tol=1e-6,
        what="value({}) of a portfolio held entirely in its base currency",
    )


@check("A missing exchange rate is an error, never a guess", category="edge", concept="py.validation", feedback=NEVER_GUESS)
def missing_rate(s):
    portfolio = okafor(s)
    must_raise(
        KeyError, "the portfolio holds EUR and ZAR positions and no rate was given for either",
        'portfolio.value({"GBP": 1.27})', member(portfolio, "value"), {"GBP": 1.27},
    )
    must_raise(
        KeyError, "the portfolio holds GBP positions and no GBP rate was given",
        'portfolio.weights({"EUR": 1.08})', member(portfolio, "weights"), {"EUR": 1.08},
    )


@check(
    "exposure groups base-currency value by asset class or by currency",
    concept="py.composition",
    feedback="Exposure is the portfolio's value split into groups, so the groups must add up to "
    "`value(rates)`. Each position contributes its base-currency value to exactly one group, chosen by "
    "its instrument's asset class or by its own currency.",
)
def exposure_groups(s):
    portfolio = okafor(s)
    expect_values(
        invoke(portfolio, "exposure", RATES),
        {"equity": 1_402_378.50, "bond": 818_643.00, "cash": 139_640.00, "fund": 472_710.00},
        "exposure(rates)",
    )
    expect_values(
        invoke(portfolio, "exposure", RATES, by="currency"),
        {"USD": 1_454_870.00, "GBP": 1_111_186.50, "ZAR": 312_675.00, "EUR": -45_360.00},
        'exposure(rates, by="currency")',
    )
    must_raise(
        ValueError, "exposure is reported by asset class or by currency only",
        'portfolio.exposure(rates, by="sector")', member(portfolio, "exposure"), RATES, by="sector",
    )


@check(
    "weights are shares of total value and sum to one",
    concept="fin.portfolio_weights",
    feedback="A weight is a position's base-currency value divided by the portfolio's total, as a "
    "decimal. Positions in the same instrument are one line of the answer. An overdraft has a negative "
    "weight, and the others then sum to more than one, so that the whole still sums to exactly one. "
    "When the total is zero no weight is defined, and the honest answer is an error.",
)
def weights_sum_to_one(s):
    portfolio = okafor(s)
    invoke(portfolio, "add", equity(s, "ALD", "USD", 66.43, 3_000))  # the same share in a second account
    total = OKAFOR_USD + 199_290.00
    weights = invoke(portfolio, "weights", RATES)
    expect_values(
        weights,
        {
            "ALD": 996_450.00 / total,
            "BWS": 605_218.50 / total,
            "ALD-4.25-2031": 505_968.00 / total,
            "DVR-8.875-2035": 312_675.00 / total,
            "CASH.USD": 185_000.00 / total,
            "CASH.EUR": -45_360.00 / total,
            "VHGEF": 472_710.00 / total,
        },
        "weights(rates)",
    )
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="sum(weights(rates).values())")
    empty = build(s, "Portfolio", name="New client", base_currency="USD")
    must_raise(
        ValueError, "a portfolio worth nothing has no weights",
        "Portfolio(...).weights(rates) with no positions", member(empty, "weights"), RATES,
    )


@check(
    "look_through replaces a fund with the client's share of its holdings",
    concept="py.generators",
    feedback="Holding 30,000 of a fund's 100,000 units is holding 30% of everything the fund holds. "
    "`look_through` yields each ordinary position as it is, and for a fund position yields a position "
    "in each of the fund's holdings, scaled by that share, in the fund's place. " + STREAM,
)
def look_through_funds(s):
    portfolio = build(
        s, "Portfolio", name="Okafor Family Trust", base_currency="USD",
        positions=[
            equity(s, "ALD", "USD", 66.43, 12_000),
            build(s, "Position", instrument=house_fund(s), quantity=30_000),
            cash(s, "EUR", -42_000.0),
        ],
    )
    stream = invoke(portfolio, "look_through")
    expect.true(
        iter(stream) is stream,
        f"`look_through()` should return an iterator that produces positions one at a time, but it "
        f"returned a {type(stream).__name__}.",
    )
    seen = list(stream)
    expect.equal(identifiers(seen), ["ALD", "JNF", "CASH.USD", "CASH.EUR"], what="identifiers from look_through()")
    expect.seq_close(
        [member(position, "quantity") for position in seen],
        [12_000.0, 3_000.0, 75_000.0, -42_000.0],
        tol=1e-6,
        what="quantities from look_through()",
    )
    expect.equal(len(portfolio), 3, what="len(portfolio) after look_through()")
    expect.equal(identifiers(portfolio), ["ALD", "VHGEF", "CASH.EUR"], what="the portfolio's own positions afterwards")
    expect_values(
        invoke(okafor(s), "exposure", RATES, look_through=True),
        {"equity": 1_800_088.50, "bond": 818_643.00, "cash": 214_640.00},
        "exposure(rates, look_through=True)",
    )


GOOD_LINES = [
    '{"kind": "equity", "identifier": "ALD", "currency": "USD", "price": 66.43, "quantity": 12000}',
    '{"kind": "cash", "currency": "gbp", "quantity": "-1500.25"}',
    "",
    '{"kind": "equity", "identifier": " bws ", "currency": "GBP", "price": "10.59", "quantity": 45000}',
]
BAD_LINE = '{"kind": "equity", "identifier": "NGB", "currency": "USD", "price": "n/a", "quantity": 500}'
LAST_LINE = '{"kind": "cash", "currency": "ZAR", "quantity": 90000}'


def write_feed(name, lines):
    with open(name, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return name


@check(
    "stream_positions reads a custodian file one record at a time",
    concept="py.generators",
    feedback=STREAM + " When a record cannot be trusted, the error should say which line of the file it "
    "is on, and the positions before it should already have been delivered.",
)
def stream_lazily(s):
    clean = write_feed("check_feed_clean.jsonl", GOOD_LINES + [LAST_LINE])
    stream = s.call("stream_positions", clean)
    expect.true(
        iter(stream) is stream,
        f"`stream_positions(path)` should return an iterator that produces positions one at a time, but "
        f"it returned a {type(stream).__name__}.",
    )
    positions = list(stream)
    expect.equal(identifiers(positions), ["ALD", "CASH.GBP", "BWS", "CASH.ZAR"], what="identifiers from the stream")
    expect.close(member(positions[1], "market_value"), -1_500.25, what="market_value of the cash record")

    broken = write_feed("check_feed_broken.jsonl", GOOD_LINES + [BAD_LINE, LAST_LINE])
    function = s.fn("stream_positions")
    try:
        stream = function(broken)
        first_three = [next(stream), next(stream), next(stream)]
    except Exception as exc:
        raise CheckFailed(
            "The bad record is on line 5, but the stream failed before delivering the three positions "
            f"that come before it ({type(exc).__name__}: {exc}). A stream must not read ahead."
        ) from None
    expect.equal(identifiers(first_three), ["ALD", "CASH.GBP", "BWS"], what="identifiers before the bad line")
    try:
        after = next(stream)
    except ValueError as exc:
        expect.true(
            "line 5" in str(exc),
            f"The error for the bad record should say `line 5`, its line in the file, but it says: {exc}",
        )
    except Exception as exc:
        raise CheckFailed(
            f"Reaching the bad record should raise ValueError, but it raised {type(exc).__name__}: {exc}"
        ) from None
    else:
        raise CheckFailed(
            f"The record on line 5 has a price of 'n/a', but the stream delivered {short(after)} instead of "
            "raising ValueError."
        )


@check(
    "weights are computed in one pass over the positions",
    category="efficiency",
    concept="py.optimisation",
    feedback="The portfolio's total does not change while you loop over its positions. Work it out once, "
    "before the loop. Recomputing it for every position makes the work grow with the square of the "
    "number of positions: unnoticeable for six, minutes for the nightly run.",
)
def weights_scale(s):
    currencies = ["USD", "GBP", "EUR", "ZAR"]
    positions = [
        equity(s, f"EQ{index:04d}", currencies[index % 4], 10.0 + index % 97, 100 + index) for index in range(1_200)
    ]
    portfolio = build(s, "Portfolio", name="Nightly run", base_currency="USD", positions=positions)
    budget = 0.03  # seconds; one pass over 1,200 positions takes well under a millisecond
    started = time.perf_counter()
    weights = invoke(portfolio, "weights", RATES)
    elapsed = time.perf_counter() - started
    if elapsed >= budget:  # give a slow first call one more chance before judging it
        started = time.perf_counter()
        invoke(portfolio, "weights", RATES)
        elapsed = min(elapsed, time.perf_counter() - started)
    expect.equal(len(weights), 1_200, what="len(weights(rates)) for 1,200 different shares")
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="sum(weights(rates).values())")
    expect.true(
        elapsed < budget,
        f"`weights(rates)` took {elapsed * 1000:.0f} milliseconds for 1,200 positions. One pass over the "
        "positions takes about one millisecond.",
    )


# ---- hidden checks ----------------------------------------------------------------------------


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.classes",
    feedback="Hidden cases ask whether each portfolio owns its own positions. Two portfolios are built "
    "and one is added to; a portfolio is built from a generator and then valued twice; a list is "
    "changed after a portfolio was built from it. State that belongs to one object must be created "
    "for that object, when it is built: not shared through a default argument or a class attribute, "
    "and not borrowed from the caller.",
)
def independent_portfolios(s):
    first = build(s, "Portfolio", name="First", base_currency="USD")
    second = build(s, "Portfolio", name="Second", base_currency="USD")
    invoke(first, "add", equity(s, "ALD", "USD", 66.43, 100))
    expect.equal(len(second), 0, what="len(second)")
    expect.equal(len(first), 1, what="len(first)")

    def produce():
        yield equity(s, "ALD", "USD", 66.43, 100)
        yield cash(s, "USD", 357.0)

    streamed = build(s, "Portfolio", name="Streamed", base_currency="USD", positions=produce())
    expect.close(invoke(streamed, "value", RATES), 7_000.0, tol=1e-6, what="value")
    expect.close(invoke(streamed, "value", RATES), 7_000.0, tol=1e-6, what="value")
    expect.equal(len(streamed), 2, what="len")
    expect.equal(identifiers(streamed), ["ALD", "CASH.USD"], what="identifiers")

    supplied = [equity(s, "ALD", "USD", 66.43, 100)]
    built = build(s, "Portfolio", name="Built", base_currency="USD", positions=supplied)
    supplied.append(cash(s, "USD", 1_000_000.0))
    expect.equal(len(built), 1, what="len")
    expect.close(invoke(built, "value", RATES), 6_643.0, tol=1e-6, what="value")


@check(
    "Hidden check",
    hidden=True,
    concept="py.polymorphism",
    feedback="Hidden cases go one level deeper and one type wider: a fund that holds units of another "
    "fund is looked through all the way down; a kind of instrument the library has never seen sits in a "
    "portfolio and must be valued, grouped under its own asset class, weighted, and left alone by "
    "`look_through`; and a custodian file contains lines of spaces and a line that is not JSON at all, "
    "which must be reported with its line number like any other bad record.",
)
def deep_and_unseen(s):
    inner = house_fund(s)
    outer = build(
        s, "Fund", identifier="VHMAF", currency="USD", units_in_issue=500_000,
        holdings=[build(s, "Position", instrument=inner, quantity=40_000), equity(s, "NGB", "USD", 202.85, 5_000)],
    )
    stake = build(s, "Position", instrument=outer, quantity=25_000)
    portfolio = build(s, "Portfolio", name="Layered", base_currency="GBP", positions=[stake])
    seen = list(invoke(portfolio, "look_through"))
    expect.equal(identifiers(seen), ["JNF", "CASH.USD", "NGB"], what="identifiers")
    expect.seq_close([member(p, "quantity") for p in seen], [200.0, 5_000.0, 250.0], tol=1e-6, what="quantities")
    pounds_per_dollar = {"USD": 0.79}
    expect.close(invoke(portfolio, "value", pounds_per_dollar), 82_226.5 * 0.79, tol=1e-6, what="value")
    expect_values(
        invoke(portfolio, "exposure", pounds_per_dollar, look_through=True),
        {"equity": (26_514.0 + 50_712.5) * 0.79, "cash": 5_000.0 * 0.79},
        "exposure",
    )

    def scenario(gold):
        vault = build(s, "Position", instrument=gold, quantity=40)
        book = build(
            s, "Portfolio", name="Vault", base_currency="USD", positions=[vault, equity(s, "BWS", "GBP", 10.59, 10_000)]
        )
        expect.close(invoke(book, "value", RATES), 240_493.0, tol=1e-6, what="value")
        expect_values(invoke(book, "exposure", RATES), {"commodity": 106_000.0, "equity": 134_493.0}, "exposure")
        expect_values(
            invoke(book, "weights", RATES),
            {"XAU-VAULT": 106_000.0 / 240_493.0, "BWS": 134_493.0 / 240_493.0},
            "weights",
        )
        expect.equal(identifiers(list(invoke(book, "look_through"))), ["XAU-VAULT", "BWS"], what="identifiers")

    with_unseen_instrument(lookup(s, "Instrument"), scenario)

    messy = write_feed("check_feed_messy.jsonl", ["   ", GOOD_LINES[0], "\t", "", "this line is not JSON", LAST_LINE])
    stream = s.fn("stream_positions")(messy)
    expect.equal(identifiers([next(stream)]), ["ALD"], what="identifiers")
    try:
        next(stream)
    except ValueError as exc:
        expect.true("line 5" in str(exc), "the error should name the line")
    else:
        raise CheckFailed("a line that is not JSON should raise ValueError")
