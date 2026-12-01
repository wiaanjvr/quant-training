from qcheck import CheckFailed, check, expect

RATES = {"USD": 0.80, "EUR": 0.85}      # pounds bought by one dollar, one euro
FAMILY_OFFICE = "Marchetti Family Office"
BOOK_VALUE = 594_640.0                   # 101,040 + 198,600 + 255,000 + 40,000, in GBP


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


def build(s, name, *args, what):
    """Create an instance of a player's class. `what` is the call as the player would type it."""
    klass = player_class(s, name)
    try:
        return klass(*args)
    except Exception as exc:  # noqa: BLE001 - any failure in player code becomes a readable message
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def read(obj, name, what):
    """Read an attribute or property of a player's object."""
    try:
        return getattr(obj, name)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Reading `{what}.{name}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None


def call(obj, name, *args, what, owner="portfolio"):
    """Call a method of a player's object. `what` is the call as the player would type it."""
    method = read(obj, name, owner)
    if not callable(method):
        raise CheckFailed(f"`{what}` cannot be called: `{name}` is a {type(method).__name__}, not a method.")
    try:
        return method(*args)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def call_refused(obj, name, *args, what, error, owner="portfolio"):
    """The call must raise `error` (or a subclass of it)."""
    method = read(obj, name, owner)
    try:
        method(*args)
    except error:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise {error.__name__}, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise {error.__name__}, but it returned without complaint.")


def read_only(obj, name, new_value, what):
    """Assignment must be refused with AttributeError."""
    try:
        setattr(obj, name, new_value)
    except AttributeError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`{what}` should raise AttributeError, but it raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(f"`{what}` should raise AttributeError, but the assignment was accepted.")


def rates_table(s, base="GBP", rates=None):
    rates = dict(RATES) if rates is None else rates
    return build(s, "FxRates", base, rates, what=f'FxRates("{base}", {rates!r})')


def portfolio(s, client=FAMILY_OFFICE, fx=None):
    fx = rates_table(s) if fx is None else fx
    return build(s, "Portfolio", client, fx, what=f'Portfolio("{client}", fx)')


def marchetti_holdings():
    lib = library()
    return [
        lib.Equity("Helix Therapeutics", "USD", 1500, 84.20),                   # 126,300 USD = 101,040 GBP
        lib.Bond("Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 73),     # 198,600 GBP
        lib.Fund("Calder European Bond Fund", "EUR", 12_000, 25.00),            # 300,000 EUR = 255,000 GBP
        lib.Cash("GBP", 40_000.0),                                              # 40,000 GBP
    ]


def marchetti(s):
    """The Marchetti book in sterling, and the four holdings that went into it."""
    book = portfolio(s)
    holdings = marchetti_holdings()
    labels = ["helix_shares", "garrowby_bond", "calder_fund", "sterling_cash"]
    for holding, label in zip(holdings, labels):
        call(book, "add", holding, what=f"portfolio.add({label})")
    return book, holdings


def market_value(book, what="portfolio.market_value()"):
    return call(book, "market_value", what=what)


def held(book, what="portfolio.holdings"):
    """The holdings a portfolio reports, which the specification says is a tuple."""
    holdings = read(book, "holdings", "portfolio")
    if callable(holdings):
        raise CheckFailed(
            f"`{what}` is a method here, so it would need brackets. The specification asks for it to be "
            "read like an attribute: a property."
        )
    expect.is_type(holdings, tuple, what=what)
    return holdings


class SurveyedProperty:
    """A valuation from the surveyors' system. Deliberately not an Instrument."""

    def __init__(self, currency, valuation):
        self.currency = currency
        self.valuation = valuation

    def market_value(self):
        return self.valuation


class Unvalued:
    """Has a currency and nothing else."""

    currency = "GBP"


@check(
    "FxRates converts into its base currency, and the base cannot be reassigned",
    concept="py.encapsulation",
    feedback="A rate is the number of units of the base currency that one unit of the other currency "
    "buys, so converting is a multiplication. The base currency converts at 1 whether or not it is in "
    "the table. Keep the base in an internal attribute behind a `@property` with no setter.",
)
def fx_convert(s):
    fx = rates_table(s)
    expect.close(call(fx, "convert", 126_300.0, "USD", what='fx.convert(126300.0, "USD")', owner="fx"), 101_040.0, tol=1e-6, what='fx.convert(126300.0, "USD")')
    expect.close(call(fx, "convert", 300_000.0, "EUR", what='fx.convert(300000.0, "EUR")', owner="fx"), 255_000.0, tol=1e-6, what='fx.convert(300000.0, "EUR")')
    expect.close(call(fx, "convert", 40_000.0, "GBP", what='fx.convert(40000.0, "GBP")', owner="fx"), 40_000.0, tol=1e-6, what='fx.convert(40000.0, "GBP") on a table whose base is GBP')
    expect.equal(read(fx, "base", "fx"), "GBP", what="fx.base")
    read_only(fx, "base", "USD", 'fx.base = "USD"')


@check(
    "A currency with no rate raises MissingRate, which is a kind of ValueError",
    category="edge",
    concept="py.inheritance",
    feedback="`class MissingRate(ValueError)` makes every `MissingRate` a `ValueError` as well, so code "
    "that already catches `ValueError` catches it without being changed. Raise it yourself when the "
    "currency is not in the table: a bare dict lookup would raise KeyError, which Dev's run does not catch.",
)
def missing_rate(s):
    error = player_class(s, "MissingRate")
    expect.true(issubclass(error, ValueError), "`MissingRate` should inherit from `ValueError`: `class MissingRate(ValueError)`.")
    expect.true(error is not ValueError, "`MissingRate` should be a class of its own, not another name for `ValueError`.")
    fx = rates_table(s)
    call_refused(fx, "convert", 1_000_000.0, "ZAR", what='fx.convert(1000000.0, "ZAR")', error=error, owner="fx")


@check(
    "A portfolio values a mixture of holdings in its own currency",
    concept="py.composition",
    feedback="A portfolio has holdings and has a rate table, and does its work by asking them. Ask each "
    "holding for its `market_value()` and its `currency`, convert through the rate table the portfolio "
    "was given, and add the results. The portfolio should not know or ask what kind of holding it has.",
)
def values_in_base(s):
    book, _ = marchetti(s)
    expect.equal(read(book, "client", "portfolio"), FAMILY_OFFICE, what="portfolio.client")
    expect.close(market_value(book), BOOK_VALUE, tol=1e-6, what="portfolio.market_value()")
    expect.close(market_value(portfolio(s), "Portfolio(client, fx).market_value()"), 0.0, what="the market value of an empty portfolio")


@check(
    "currency and holdings are read-only views, and a portfolio is not a list",
    concept="py.encapsulation",
    feedback="Keep the list of holdings and the rate table in internal attributes. Expose `holdings` as "
    "a property that returns `tuple(...)`, and `currency` as a property that returns the rate table's "
    "base. A property with no setter cannot be assigned. A portfolio has a list; it does not inherit "
    "from one.",
)
def read_only_views(s):
    book, holdings = marchetti(s)
    reported = held(book)
    expect.equal(len(reported), 4, what="len(portfolio.holdings)")
    expect.true(
        all(mine is theirs for mine, theirs in zip(reported, holdings)),
        "`portfolio.holdings` should contain the very objects that were added, in the order they were added.",
    )
    read_only(book, "holdings", [], "portfolio.holdings = []")
    expect.equal(read(book, "currency", "portfolio"), "GBP", what="portfolio.currency")
    read_only(book, "currency", "USD", 'portfolio.currency = "USD"')
    expect.true(
        not isinstance(book, (list, tuple, dict, set)),
        "`Portfolio` inherits from a built-in container. A portfolio has holdings; it is not a list of them. "
        "Everything a list can do would become a way round `add`.",
    )


@check(
    "add refuses what cannot be valued or converted, and adds nothing when it refuses",
    category="edge",
    concept="py.exceptions",
    feedback="Test before you append. A holding must have a `currency` and a `market_value`: "
    "`hasattr` asks, and `TypeError` is the error for an object of the wrong kind. Then convert its "
    "value once, which raises `MissingRate` if the table has no rate for its currency. Only a holding "
    "that passes both is appended.",
)
def refuses_at_the_door(s):
    book, _ = marchetti(s)
    old_row = {"ticker": "HLX", "currency": "USD", "quantity": 1500, "price": 84.2}
    call_refused(book, "add", old_row, what="portfolio.add(a_dict_row_from_the_old_book)", error=TypeError)
    call_refused(book, "add", Unvalued(), what="portfolio.add(an_object_with_a_currency_but_no_market_value)", error=TypeError)
    rand_cash = library().Cash("ZAR", 1_000_000.0)
    call_refused(book, "add", rand_cash, what='portfolio.add(Cash("ZAR", 1000000.0)) with no ZAR rate', error=player_class(s, "MissingRate"))
    expect.equal(len(held(book)), 4, what="len(portfolio.holdings) after three refused holdings")
    expect.close(market_value(book), BOOK_VALUE, tol=1e-6, what="portfolio.market_value() after three refused holdings")


@check(
    "weights_by_currency gives each currency's share of the portfolio",
    concept="py.polymorphism",
    feedback="A weight is a converted value divided by the portfolio's total, as a decimal. Several "
    "holdings can share a currency, so accumulate under each currency, and return an empty dict when "
    "the total is zero instead of dividing by it.",
)
def currency_weights(s):
    book, _ = marchetti(s)
    weights = call(book, "weights_by_currency", what="portfolio.weights_by_currency()")
    expect.is_type(weights, dict, what="portfolio.weights_by_currency()")
    expect.equal(sorted(weights), ["EUR", "GBP", "USD"], what="the currencies in portfolio.weights_by_currency()")
    expect.close(weights["USD"], 101_040.0 / BOOK_VALUE, tol=1e-9, what='portfolio.weights_by_currency()["USD"]')
    expect.close(weights["GBP"], 238_600.0 / BOOK_VALUE, tol=1e-9, what='portfolio.weights_by_currency()["GBP"]')
    expect.close(weights["EUR"], 255_000.0 / BOOK_VALUE, tol=1e-9, what='portfolio.weights_by_currency()["EUR"]')
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="sum(portfolio.weights_by_currency().values())")
    expect.equal(
        call(portfolio(s), "weights_by_currency", what="Portfolio(client, fx).weights_by_currency()"),
        {},
        what="the weights of an empty portfolio",
    )


@check(
    "return_since is the simple return of the whole book",
    concept="fin.simple_return",
    feedback="(value now - value then) / value then, as a decimal, with both values in the portfolio's "
    "currency. An earlier value that is not above zero cannot be the base of a return: raise ValueError "
    "before dividing.",
)
def book_return(s):
    book, _ = marchetti(s)
    expect.close(call(book, "return_since", 580_000.0, what="portfolio.return_since(580000.0)"), 14_640.0 / 580_000.0, tol=1e-9, what="portfolio.return_since(580000.0)")
    expect.close(call(book, "return_since", 600_000.0, what="portfolio.return_since(600000.0)"), -5_360.0 / 600_000.0, tol=1e-9, what="portfolio.return_since(600000.0)")
    call_refused(book, "return_since", 0.0, what="portfolio.return_since(0.0)", error=ValueError)
    call_refused(book, "return_since", -580_000.0, what="portfolio.return_since(-580000.0)", error=ValueError)


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.polymorphism",
    feedback="A hidden case adds holdings your code has never seen: a new subclass of `Instrument`, and "
    "an object from another system that has a `currency` and a `market_value()` but no ancestor in the "
    "library. A portfolio that tests ancestry with `isinstance` refuses the second. One that asks what "
    "the object can do accepts both, and values them like anything else.",
)
def outsiders(s):
    lib = library()

    class Gold(lib.Instrument):
        def __init__(self, name, currency, ounces, price_per_ounce):
            super().__init__(name, currency)
            self.ounces = ounces
            self.price_per_ounce = price_per_ounce

        def market_value(self):
            return self.ounces * self.price_per_ounce

    book, _ = marchetti(s)
    call(book, "add", Gold("Gold bullion", "USD", 100, 2_000.00), what="portfolio.add(...)")
    call(book, "add", SurveyedProperty("GBP", 750_000.0), what="portfolio.add(...)")
    call(book, "add", SurveyedProperty("EUR", 400_000.0), what="portfolio.add(...)")
    expect.equal(len(held(book)), 7, what="the number of holdings")
    expect.close(market_value(book), BOOK_VALUE + 160_000.0 + 750_000.0 + 340_000.0, tol=1e-6, what="the market value")
    weights = call(book, "weights_by_currency", what="portfolio.weights_by_currency()")
    expect.close(sum(weights.values()), 1.0, tol=1e-9, what="the sum of the weights")
    expect.close(weights["EUR"], 595_000.0 / 1_844_640.0, tol=1e-9, what="a weight")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.composition",
    feedback="A hidden case places one portfolio inside another that has a different base currency. A "
    "portfolio has a `currency` and a `market_value()`, so it is itself a valid holding: the outer book "
    "converts the inner book's value at its own rate and needs no code that knows it is a portfolio. The "
    "outer book holds the inner book itself, not a figure copied from it, so a later change to the inner "
    "book shows in the outer total. An inner book in a currency the outer table cannot convert is "
    "refused like any other holding.",
)
def book_of_books(s):
    lib = library()
    trust = portfolio(s, "Marchetti US Trust", rates_table(s, "USD", {"GBP": 1.25, "EUR": 1.0625}))
    call(trust, "add", lib.Equity("Helix Therapeutics", "USD", 1500, 84.20), what="trust.add(...)")
    call(trust, "add", lib.Cash("GBP", 40_000.0), what="trust.add(...)")
    expect.equal(read(trust, "currency", "trust"), "USD", what="the currency of the inner portfolio")
    expect.close(market_value(trust, "trust.market_value()"), 176_300.0, tol=1e-6, what="the value of the inner portfolio")

    family = portfolio(s, "Marchetti family")
    call(family, "add", trust, what="family.add(trust)")
    call(family, "add", lib.Cash("GBP", 100_000.0), what="family.add(...)")
    expect.close(market_value(family, "family.market_value()"), 241_040.0, tol=1e-6, what="the value of the outer portfolio")
    weights = call(family, "weights_by_currency", what="family.weights_by_currency()")
    expect.close(weights["USD"], 141_040.0 / 241_040.0, tol=1e-9, what="a weight in the outer portfolio")

    call(trust, "add", lib.Cash("USD", 10_000.0), what="trust.add(...)")
    expect.close(market_value(family, "family.market_value()"), 249_040.0, tol=1e-6, what="the outer value after the inner portfolio changed")
    expect.close(call(family, "return_since", 241_040.0, what="family.return_since(...)"), 8_000.0 / 241_040.0, tol=1e-9, what="the return of the outer portfolio")

    rand_book = portfolio(s, "Marchetti Cape Town account", rates_table(s, "ZAR", {}))
    call_refused(family, "add", rand_book, what="family.add(...)", error=player_class(s, "MissingRate"))
    expect.equal(len(held(family)), 2, what="the number of holdings in the outer portfolio")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.encapsulation",
    feedback="A hidden case tests what your objects share and what they hand out. Two portfolios built "
    "on one rate table must each have their own holdings: create the list inside `__init__`. The rate "
    "table must keep a copy of the dict it was given (`dict(rates)`), so that a caller who later edits "
    "their dict does not silently revalue every book. A tuple of holdings taken earlier must not grow "
    "when something is added later. And a portfolio whose holdings are all worth nothing has no weights.",
)
def shared_and_leaked(s):
    lib = library()
    callers_rates = {"USD": 0.80, "EUR": 0.85}
    fx = rates_table(s, "GBP", callers_rates)
    first = portfolio(s, "Lindqvist Estate", fx)
    second = portfolio(s, "Okafor Family Trust", fx)
    call(first, "add", lib.Cash("USD", 50_000.0), what="first.add(...)")
    expect.equal(len(held(second)), 0, what="the holdings of a second portfolio")
    expect.close(market_value(second), 0.0, what="the value of a second portfolio")

    earlier = held(first)
    call(first, "add", lib.Cash("EUR", 20_000.0), what="first.add(...)")
    expect.equal(len(earlier), 1, what="the length of a tuple of holdings taken before a later add")
    expect.equal(len(held(first)), 2, what="the number of holdings")

    callers_rates["USD"] = 80.0
    del callers_rates["EUR"]
    expect.close(market_value(first), 57_000.0, tol=1e-6, what="the value after the caller changed their own dict of rates")

    worthless = portfolio(s, "Hartwell Family Office")
    call(worthless, "add", lib.Cash("USD", 0.0), what="portfolio.add(...)")
    call(worthless, "add", lib.Cash("GBP", 0.0), what="portfolio.add(...)")
    expect.equal(call(worthless, "weights_by_currency", what="portfolio.weights_by_currency()"), {}, what="the weights")
    expect.close(market_value(worthless), 0.0, what="the value")

    with_base_listed = rates_table(s, "GBP", {"GBP": 1.0, "USD": 0.80})
    expect.close(call(with_base_listed, "convert", 500.0, "GBP", what="fx.convert(...)", owner="fx"), 500.0, tol=1e-9, what="a conversion of the base currency")
