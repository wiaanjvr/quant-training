from pydantic import BaseModel, ValidationError

from qcheck import CheckFailed, check, expect, short


def the_model(s):
    if not s.has("Quote"):
        raise CheckFailed("I could not find a class called `Quote`. Check the spelling and that it is defined at the top level of your file.")
    found = s.ns["Quote"]
    if not (isinstance(found, type) and issubclass(found, BaseModel)):
        raise CheckFailed("`Quote` should be a Pydantic model: a class that inherits from `BaseModel`.")
    return found


def label(ticker, bid, ask):
    return f'Quote.model_validate({{"ticker": "{ticker}", "bid": {bid!r}, "ask": {ask!r}}})'.replace("'", '"')


def accept(s, ticker, bid, ask):
    what = label(ticker, bid, ask)
    try:
        return the_model(s).model_validate({"ticker": ticker, "bid": bid, "ask": ask})
    except ValidationError as error:
        first = error.errors()[0]
        where = str(first["loc"][0]) if first["loc"] else "the quote"
        raise CheckFailed(f"`{what}` should be accepted, but it was refused: {where}: {first['msg']}.") from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refuse(s, ticker, bid, ask):
    what = label(ticker, bid, ask)
    try:
        result = the_model(s).model_validate({"ticker": ticker, "bid": bid, "ask": ask})
    except ValidationError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` should raise ValidationError, but it raised {type(exc).__name__}: {exc}") from None
    raise CheckFailed(f"`{what}` should raise ValidationError, but it was accepted as {short(result)}.")


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`. Is `{name}` declared on the model?")
    return getattr(record, name)


@check("A quote of text values is accepted, converted and tidied", concept="py.pydantic_models")
def accepts_text(s):
    what = label("kst", "99.90", "100.10")
    quote = accept(s, "kst", "99.90", "100.10")
    expect.equal(read(quote, "ticker", what), "KST", what=f"{what}.ticker")
    bid = read(quote, "bid", what)
    expect.is_type(bid, float, what=f"{what}.bid")
    expect.close(bid, 99.9, what=f"{what}.bid")
    expect.close(read(quote, "ask", what), 100.1, what=f"{what}.ask")


@check(
    "A bid or ask that is not above zero is refused",
    concept="py.pydantic_validators",
    feedback="A rule about one field is declared with the field: `bid: float = Field(gt=0)`.",
)
def positive_prices(s):
    accept(s, "KST", "99.90", "100.10")
    refuse(s, "KST", "0", "100.10")
    refuse(s, "KST", "-99.90", "100.10")
    refuse(s, "KST", "99.90", "n/a")


@check(
    "A crossed quote is refused",
    concept="py.pydantic_validators",
    feedback="Neither price is wrong on its own, so the rule cannot sit on `bid` or on `ask`. A "
    "`model_validator` with `mode=\"after\"` runs once both have passed, compares them, and either "
    "raises `ValueError` or returns `self`.",
)
def crossed(s):
    accept(s, "KST", "99.90", "100.10")
    refuse(s, "KST", "100.10", "99.90")
    refuse(s, "ORB", 18.21, 18.2)


@check(
    "An ask equal to the bid is accepted",
    category="edge",
    concept="py.pydantic_validators",
    feedback="A quote is crossed only when the ask is below the bid. Equal prices are a locked market: "
    "rare, but real. Compare with `<`, not `<=`.",
)
def locked(s):
    quote = accept(s, "HLX", "41.50", "41.50")
    expect.close(read(quote, "spread_bps", "the quote"), 0.0, what="the spread_bps of a quote whose bid and ask are equal")


@check(
    "spread_bps is the spread over the mid price, in basis points",
    category="numerical",
    concept="py.pydantic_models",
    feedback="The mid price is the average of bid and ask. The spread as a fraction of it is a decimal; "
    "one basis point is 0.0001, so multiply by 10,000. Dividing by the bid or by the ask gives a slightly "
    "different number.",
)
def spread(s):
    what = f'{label("KST", "99.90", "100.10")}.spread_bps'
    value = read(accept(s, "KST", "99.90", "100.10"), "spread_bps", "the quote")
    expect.true(not callable(value), "`quote.spread_bps` should be read like a field, without brackets. Make it a property.")
    expect.close(value, 20.0, tol=1e-6, what=what)
    wide = read(accept(s, "ORB", 18.0, 18.5), "spread_bps", "the quote")
    expect.close(wide, 0.5 / 18.25 * 10_000, tol=1e-6, what=f'{label("ORB", 18.0, 18.5)}.spread_bps')
