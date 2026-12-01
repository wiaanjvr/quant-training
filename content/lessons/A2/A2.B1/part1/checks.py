import ast

from qcheck import CheckFailed, check, expect, short

INTERFACE = (
    "Every instrument answers the same four questions: `identifier`, `currency`, `asset_class` and "
    "`unit_value`, the value of ONE unit of quantity in the instrument's own currency. A position is "
    "worth its quantity times that unit value, whatever the instrument is."
)
INVARIANT = (
    "An instrument or position that breaks a rule of the specification must not exist. Refuse it where "
    "it is built, with a ValueError that says which rule, so that no code downstream has to check again."
)
BOUNDARY = (
    "The boundary turns what the custodian sent into what the library trusts: text cleaned, numbers "
    "converted, and anything that cannot be understood refused with a ValueError. KeyError and "
    "TypeError are what unvalidated data looks like when it gets further than it should."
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


def rejects(s, class_name, why, /, **fields):
    """The construction must be refused with a ValueError."""
    name = class_name
    target = lookup(s, name)
    try:
        made = target(**fields)
    except ValueError:
        return
    except Exception as exc:
        raise CheckFailed(
            f"`{call_text(name, fields)}` should raise ValueError because {why}, "
            f"but it raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(
        f"`{call_text(name, fields)}` should raise ValueError because {why}, but it built {short(made)}."
    )


def member(obj, name):
    """Read an attribute or property the specification promises."""
    try:
        return getattr(obj, name)
    except AttributeError:
        raise CheckFailed(
            f"A `{type(obj).__name__}` has no `{name}`. The specification promises one."
        ) from None
    except Exception as exc:
        raise CheckFailed(
            f"Reading `{name}` of a `{type(obj).__name__}` raised {type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None


def from_record(s, record):
    return s.call("position_from_record", record)


def record_rejected(s, record, why):
    function = s.fn("position_from_record")
    try:
        made = function(dict(record))
    except ValueError:
        return
    except Exception as exc:
        raise CheckFailed(
            f"`position_from_record({short(record)})` should raise ValueError because {why}, "
            f"but it raised {type(exc).__name__}: {exc}"
        ) from None
    raise CheckFailed(
        f"`position_from_record({short(record)})` should raise ValueError because {why}, "
        f"but it returned {short(made)}."
    )


def untyped(source):
    """Public functions and methods whose signature is missing a type hint."""
    problems = []

    def visit(body, prefix):
        for node in body:
            if isinstance(node, ast.ClassDef):
                visit(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_") and node.name != "__init__":
                    continue
                arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
                arguments += [extra for extra in (node.args.vararg, node.args.kwarg) if extra is not None]
                bare = [a.arg for a in arguments if a.annotation is None and a.arg not in ("self", "cls")]
                if bare:
                    problems.append(f"`{prefix}{node.name}` (parameter {', '.join(bare)})")
                if node.returns is None and node.name != "__init__":
                    problems.append(f"`{prefix}{node.name}` (return type)")

    visit(ast.parse(source).body, "")
    return problems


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


def ald(s):
    return build(s, "Equity", identifier="ALD", currency="USD", price=66.43)


def ald_bond(s):
    return build(
        s, "Bond", identifier="ALD-4.25-2031", currency="GBP", clean_price=98.75, coupon_rate=0.0425, days_accrued=73
    )


def house_fund(s):
    """A USD fund: 10,000 JNF at 132.57 plus 250,000 cash, with 100,000 units in issue."""
    jnf = build(s, "Equity", identifier="JNF", currency="USD", price=132.57)
    holdings = [
        build(s, "Position", instrument=jnf, quantity=10_000),
        build(s, "Position", instrument=build(s, "Cash", currency="USD"), quantity=250_000.0),
    ]
    return build(s, "Fund", identifier="VHGEF", currency="USD", units_in_issue=100_000, holdings=holdings)


# ---- visible checks ---------------------------------------------------------------------------


@check(
    "Instrument is abstract; shares and cash implement it",
    concept="py.polymorphism",
    feedback=INTERFACE + " `Instrument` itself describes the interface and must refuse to be instantiated.",
)
def interface_shares_and_cash(s):
    base = lookup(s, "Instrument")
    try:
        base()
    except TypeError:
        pass
    except Exception as exc:
        raise CheckFailed(
            f"`Instrument()` should raise TypeError, as an abstract class does, but it raised "
            f"{type(exc).__name__}: {exc}"
        ) from None
    else:
        raise CheckFailed(
            "`Instrument()` built an object. An instrument with no unit value is not an instrument: make "
            "the base class abstract so that only complete subclasses can be instantiated."
        )
    share = ald(s)
    expect.true(isinstance(share, base), "An `Equity` should be an `Instrument`.")
    expect.equal(member(share, "identifier"), "ALD", what="Equity(...).identifier")
    expect.equal(member(share, "currency"), "USD", what="Equity(...).currency")
    expect.equal(member(share, "asset_class"), "equity", what="Equity(...).asset_class")
    expect.close(member(share, "unit_value"), 66.43, what="Equity(price=66.43).unit_value")
    position = build(s, "Position", instrument=share, quantity=12_000)
    expect.close(member(position, "market_value"), 797_160.0, tol=1e-6, what="Position(ALD, 12000).market_value")
    expect.equal(member(position, "currency"), "USD", what="Position(ALD, 12000).currency")

    cash = build(s, "Cash", currency="EUR")
    expect.true(isinstance(cash, base), "`Cash` should be an `Instrument`.")
    expect.equal(member(cash, "identifier"), "CASH.EUR", what='Cash(currency="EUR").identifier')
    expect.equal(member(cash, "asset_class"), "cash", what='Cash(currency="EUR").asset_class')
    expect.close(member(cash, "unit_value"), 1.0, what='Cash(currency="EUR").unit_value')
    overdraft = build(s, "Position", instrument=cash, quantity=-42_000.0)
    expect.close(member(overdraft, "market_value"), -42_000.0, what="Position(Cash EUR, -42000.0).market_value")


@check(
    "A bond is valued at its dirty price, per 100 of nominal",
    category="numerical",
    concept="py.encapsulation",
    feedback="Bond prices are quoted per 100 of nominal. The clean price leaves out the interest earned "
    "since the last coupon; the dirty price adds it back: accrued = 100 x coupon_rate x days_accrued / "
    "365. One unit of quantity is 1 of nominal, so the unit value is the dirty price divided by 100.",
)
def bond_prices(s):
    bond = ald_bond(s)
    expect.equal(member(bond, "asset_class"), "bond", what="Bond(...).asset_class")
    expect.close(member(bond, "accrued_interest"), 0.85, tol=1e-9, what="Bond(...).accrued_interest")
    expect.close(member(bond, "dirty_price"), 99.60, tol=1e-9, what="Bond(...).dirty_price")
    expect.close(member(bond, "unit_value"), 0.9960, tol=1e-9, what="Bond(...).unit_value")
    position = build(s, "Position", instrument=bond, quantity=400_000)
    expect.close(
        member(position, "market_value"), 398_400.0, tol=1e-6, what="Position(bond, 400000 nominal).market_value"
    )


@check(
    "A fund unit is worth its share of what the fund holds",
    concept="py.composition",
    feedback="A fund is an instrument that has holdings. Its net asset value is the sum of its holdings' "
    "market values, and one unit is worth that divided by the units in issue. The fund should ask each "
    "holding for its market value, not work the value out itself.",
)
def fund_nav(s):
    fund = house_fund(s)
    expect.true(isinstance(fund, lookup(s, "Instrument")), "A `Fund` should be an `Instrument`.")
    expect.equal(member(fund, "asset_class"), "fund", what="Fund(...).asset_class")
    expect.close(member(fund, "net_asset_value"), 1_575_700.0, tol=1e-6, what="Fund(...).net_asset_value")
    expect.close(member(fund, "unit_value"), 15.757, tol=1e-9, what="Fund(...).unit_value")
    stake = build(s, "Position", instrument=fund, quantity=30_000)
    expect.close(member(stake, "market_value"), 472_710.0, tol=1e-6, what="Position(fund, 30000 units).market_value")
    holdings = member(fund, "holdings")
    expect.is_type(holdings, tuple, what="Fund(...).holdings")
    expect.equal(len(holdings), 2, what="len(Fund(...).holdings)")


@check("Values that break the rules cannot be built", category="edge", concept="py.dataclasses", feedback=INVARIANT)
def invalid_values(s):
    rejects(s, "Equity", "a price must be positive", identifier="ALD", currency="USD", price=-66.43)
    rejects(s, "Equity", "a price must be positive", identifier="ALD", currency="USD", price=0.0)
    rejects(s, "Equity", "CHF is not one of the firm's four currencies", identifier="ALD", currency="CHF", price=66.43)
    rejects(s, "Equity", "an identifier must not be empty", identifier="", currency="USD", price=66.43)
    rejects(s, "Cash", "JPY is not one of the firm's four currencies", currency="JPY")
    rejects(
        s, "Bond", "a clean price must be positive",
        identifier="ALD-4.25-2031", currency="GBP", clean_price=0.0, coupon_rate=0.0425, days_accrued=73,
    )
    rejects(
        s, "Bond", "a coupon rate cannot be negative",
        identifier="ALD-4.25-2031", currency="GBP", clean_price=98.75, coupon_rate=-0.01, days_accrued=73,
    )
    rejects(s, "Position", "only a cash balance may be zero or negative", instrument=ald(s), quantity=-100)
    gbp_holding = build(
        s, "Position", instrument=build(s, "Equity", identifier="BWS", currency="GBP", price=10.59), quantity=5_000
    )
    rejects(
        s, "Fund", "a USD fund cannot add up a holding priced in GBP",
        identifier="VHGEF", currency="USD", units_in_issue=100_000, holdings=[gbp_holding],
    )
    rejects(
        s, "Fund", "units in issue must be positive",
        identifier="VHGEF", currency="USD", units_in_issue=0, holdings=[],
    )


@check(
    "Instruments and positions are values: equal by content, and unchangeable",
    concept="py.immutability",
    feedback="A price on a valuation date is a fact. Two desks that build the same holding must get "
    "objects that compare equal, and nobody may edit one after it has been built: a correction is a new "
    "object. Frozen records give you both.",
)
def values_not_variables(s):
    first, second = ald(s), ald(s)
    expect.true(first == second, "Two `Equity` objects built from the same values should compare equal.")
    dearer = build(s, "Equity", identifier="ALD", currency="USD", price=67.00)
    expect.true(first != dearer, "Two `Equity` objects with different prices should not compare equal.")
    expect.true(
        build(s, "Position", instrument=first, quantity=500) == build(s, "Position", instrument=second, quantity=500),
        "Two `Position` objects holding equal instruments in equal quantity should compare equal.",
    )
    expect.true(ald_bond(s) == ald_bond(s), "Two `Bond` objects built from the same values should compare equal.")
    for target, name, value in [
        (first, "price", 1.0),
        (ald_bond(s), "clean_price", 50.0),
        (build(s, "Position", instrument=first, quantity=500), "quantity", 5_000),
    ]:
        before = member(target, name)
        try:
            setattr(target, name, value)
        except Exception:
            pass
        expect.true(
            member(target, name) == before,
            f"Assigning to `{name}` changed the `{type(target).__name__}` it belongs to after it had been "
            "built. It should refuse.",
        )


@check(
    "position_from_record cleans a raw custodian record",
    concept="py.pydantic_models",
    feedback=BOUNDARY,
)
def records_cleaned(s):
    position = from_record(
        s, {"kind": "equity", "identifier": " ald ", "currency": "usd", "price": "66.43", "quantity": "12000"}
    )
    expected = build(s, "Position", instrument=ald(s), quantity=12_000.0)
    expect.true(
        position == expected,
        f"A messy equity record should give the same position as clean values do, but it gave {short(position)}.",
    )
    bond = from_record(
        s,
        {"kind": " Bond", "identifier": "ald-4.25-2031", "currency": " gbp ", "clean_price": 98.75,
         "coupon_rate": "0.0425", "days_accrued": "73", "quantity": 400_000},
    )
    expect.equal(member(member(bond, "instrument"), "identifier"), "ALD-4.25-2031", what="bond identifier")
    expect.close(member(bond, "market_value"), 398_400.0, tol=1e-6, what="market_value of the bond record")
    cash = from_record(s, {"kind": "cash", "currency": "zar", "quantity": "-125000.50"})
    expect.equal(member(member(cash, "instrument"), "identifier"), "CASH.ZAR", what="cash identifier")
    expect.close(member(cash, "market_value"), -125_000.50, tol=1e-9, what="market_value of the cash record")


@check("position_from_record refuses what it cannot trust", category="edge", concept="py.pydantic_models", feedback=BOUNDARY)
def records_rejected(s):
    good = {"kind": "equity", "identifier": "ALD", "currency": "USD", "price": 66.43, "quantity": 12_000}
    record_rejected(s, {**good, "kind": "warrant"}, "the library does not know that kind of holding")
    record_rejected(s, {**good, "price": "n/a"}, "the price is not a number")
    record_rejected(s, {**good, "price": -66.43}, "the price is negative")
    record_rejected(s, {**good, "currency": "chf"}, "CHF is not one of the firm's four currencies")
    record_rejected(s, {**good, "quantity": 0}, "a holding of nothing is not a holding")
    missing = dict(good)
    del missing["price"]
    record_rejected(s, missing, "the price is missing")
    record_rejected(s, {"identifier": "ALD", "currency": "USD", "price": 66.43, "quantity": 100}, "the kind is missing")


@check(
    "The public interface carries type hints",
    category="quality",
    concept="py.type_hints",
    feedback="Three desks will call this library without reading its source. Every public function, "
    "method and property should say what it accepts and what it returns.",
)
def typed_interface(s):
    problems = untyped(s.source)
    expect.true(not problems, "These are missing type hints: " + "; ".join(problems[:6]) + ".")


# ---- hidden checks ----------------------------------------------------------------------------


@check(
    "Hidden check",
    hidden=True,
    concept="py.polymorphism",
    feedback="A hidden case hands the library a kind of instrument it has never seen: an object that is "
    "an `Instrument` and offers `identifier`, `currency`, `asset_class` and `unit_value`, and nothing "
    "else. It is held in a position and inside a fund. Code that asks which class an instrument is, or "
    "reads an attribute the interface does not promise (such as `price`), cannot value it.",
)
def unseen_instrument(s):
    def scenario(gold):
        position = build(s, "Position", instrument=gold, quantity=40)
        expect.close(member(position, "market_value"), 106_000.0, tol=1e-6, what="market_value")
        expect.equal(member(position, "currency"), "USD", what="currency")
        rejects(s, "Position", "only cash may be held in a zero or negative quantity", instrument=gold, quantity=-1)
        cash = build(s, "Position", instrument=build(s, "Cash", currency="USD"), quantity=94_000.0)
        fund = build(s, "Fund", identifier="VHRAF", currency="USD", units_in_issue=20_000, holdings=[position, cash])
        expect.close(member(fund, "net_asset_value"), 200_000.0, tol=1e-6, what="net_asset_value")
        expect.close(member(fund, "unit_value"), 10.0, tol=1e-9, what="unit_value")

    with_unseen_instrument(lookup(s, "Instrument"), scenario)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.composition",
    feedback="Hidden cases press on the fund and on the edges of the rules: a fund that holds units of "
    "another fund, a fund record whose holdings are themselves raw records, a list of holdings that is "
    "changed after the fund was built, a bond with no accrued interest, and a cash balance of exactly "
    "zero. A fund should value whatever it holds through the same interface, and should keep its own "
    "copy of its holdings.",
)
def funds_and_edges(s):
    inner = house_fund(s)
    ngb = build(s, "Equity", identifier="NGB", currency="USD", price=202.85)
    holdings = [
        build(s, "Position", instrument=inner, quantity=40_000),
        build(s, "Position", instrument=ngb, quantity=5_000),
    ]
    outer = build(s, "Fund", identifier="VHMAF", currency="USD", units_in_issue=500_000, holdings=holdings)
    expect.close(member(outer, "net_asset_value"), 1_644_530.0, tol=1e-6, what="net_asset_value")
    holdings.append(build(s, "Position", instrument=ngb, quantity=1_000_000))
    expect.close(member(outer, "net_asset_value"), 1_644_530.0, tol=1e-6, what="net_asset_value")
    stake = build(s, "Position", instrument=outer, quantity=25_000)
    expect.close(member(stake, "market_value"), 82_226.5, tol=1e-6, what="market_value")

    parsed = from_record(
        s,
        {
            "kind": "fund", "identifier": " vhgef", "currency": "usd", "units_in_issue": "100000", "quantity": 30_000,
            "holdings": [
                {"kind": "equity", "identifier": "jnf ", "currency": "USD", "price": "132.57", "quantity": 10_000},
                {"kind": "cash", "currency": " usd", "quantity": 250_000.0},
            ],
        },
    )
    expect.close(member(parsed, "market_value"), 472_710.0, tol=1e-6, what="market_value")
    expect.equal(member(member(parsed, "instrument"), "identifier"), "VHGEF", what="identifier")
    record_rejected(
        s,
        {
            "kind": "fund", "identifier": "VHGEF", "currency": "USD", "units_in_issue": 100_000, "quantity": 30_000,
            "holdings": [{"kind": "equity", "identifier": "BWS", "currency": "GBP", "price": 10.59, "quantity": 500}],
        },
        "a fund cannot add up a holding in another currency",
    )

    zero_coupon = build(
        s, "Bond", identifier="DVR-0-2030", currency="ZAR", clean_price=71.20, coupon_rate=0.0, days_accrued=200
    )
    expect.close(member(zero_coupon, "dirty_price"), 71.20, tol=1e-9, what="dirty_price")
    fresh = build(
        s, "Bond", identifier="DVR-8.875-2035", currency="ZAR", clean_price=91.20, coupon_rate=0.08875, days_accrued=0
    )
    expect.close(member(fresh, "unit_value"), 0.9120, tol=1e-9, what="unit_value")
    rejects(
        s, "Bond", "days accrued cannot be negative",
        identifier="DVR-8.875-2035", currency="ZAR", clean_price=91.20, coupon_rate=0.08875, days_accrued=-3,
    )
    empty = build(s, "Position", instrument=build(s, "Cash", currency="GBP"), quantity=0.0)
    expect.close(member(empty, "market_value"), 0.0, what="market_value")
    rejects(s, "Position", "a holding of no shares is not a holding", instrument=ngb, quantity=0)
