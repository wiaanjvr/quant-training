from datetime import date

from pydantic import BaseModel, ValidationError

from qcheck import CheckFailed, check, expect, short

SOUND = {
    "account": "VH-1042",
    "ticker": "HLX",
    "quantity": "250",
    "price": "41.50",
    "currency": "USD",
    "as_of": "2026-03-13",
}


def the_model(s):
    """The player's CustodianPosition, which must be a Pydantic model."""
    if not s.has("CustodianPosition"):
        raise CheckFailed(
            "I could not find a class called `CustodianPosition`. Check the spelling and that it is defined "
            "at the top level of your file."
        )
    found = s.ns["CustodianPosition"]
    if not (isinstance(found, type) and issubclass(found, BaseModel)):
        raise CheckFailed("`CustodianPosition` should be a Pydantic model: a class that inherits from `BaseModel`.")
    return found


def label(changes):
    """How the player would write the call, showing only the values that differ from the sound row."""
    if not changes:
        return "CustodianPosition.model_validate(sound_row)"
    inner = ", ".join(f'"{name}": {value!r}' for name, value in changes.items()).replace("'", '"')
    return f"CustodianPosition.model_validate({{..., {inner}}})"


def faults_of(error):
    return sorted({str(fault["loc"][0]) if fault["loc"] else "(the whole row)" for fault in error.errors()})


def accept(s, **changes):
    """Validate the sound row with some values changed; it must be accepted."""
    model = the_model(s)
    what = label(changes)
    try:
        return model.model_validate({**SOUND, **changes})
    except ValidationError as error:
        first = error.errors()[0]
        where = str(first["loc"][0]) if first["loc"] else "the row"
        raise CheckFailed(
            f"With the rest of the row sound, `{what}` should be accepted, but it was refused: "
            f"{where}: {first['msg']}."
        ) from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refuse(s, fields=None, drop=None, **changes):
    """Validate the sound row with some values changed; it must raise ValidationError."""
    model = the_model(s)
    what = label(changes) if drop is None else f'CustodianPosition.model_validate(a row with no "{drop}")'
    data = {**SOUND, **changes}
    if drop is not None:
        del data[drop]
    try:
        result = model.model_validate(data)
    except ValidationError as error:
        if fields is not None:
            expect.equal(faults_of(error), sorted(fields), what=f"the fields at fault in {what}")
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"With the rest of the row sound, `{what}` should raise ValidationError, but it raised "
            f"{type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(
        f"With the rest of the row sound, `{what}` should raise ValidationError, but the row was accepted "
        f"as {short(result)}."
    )


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`. Is `{name}` declared on the model?")
    return getattr(record, name)


@check("A sound row of text is accepted and converted to typed values", concept="py.pydantic_models")
def clean_row_coerced(s):
    position = accept(s)
    what = "CustodianPosition.model_validate(sound_row)"
    expect.equal(read(position, "account", what), "VH-1042", what=f"{what}.account")
    expect.equal(read(position, "ticker", what), "HLX", what=f"{what}.ticker")
    quantity = read(position, "quantity", what)
    expect.is_type(quantity, int, what=f"{what}.quantity")
    expect.equal(quantity, 250, what=f"{what}.quantity")
    price = read(position, "price", what)
    expect.is_type(price, float, what=f"{what}.price")
    expect.close(price, 41.5, what=f"{what}.price")
    expect.equal(read(position, "currency", what), "USD", what=f"{what}.currency")
    as_of = read(position, "as_of", what)
    expect.is_type(as_of, date, what=f"{what}.as_of")
    expect.equal(as_of, date(2026, 3, 13), what=f"{what}.as_of")


@check(
    "A quantity or price that is zero, negative or not a number is refused",
    concept="py.pydantic_validators",
    feedback="A constraint is declared with the field: `quantity: int = Field(gt=0)`. The type does the "
    "rest, so text that is not a number, and a number of shares with a fractional part, are refused "
    "without any code of yours.",
)
def numeric_rules(s):
    accept(s)
    refuse(s, quantity="-4000")
    refuse(s, quantity="0")
    refuse(s, quantity="250.5")
    refuse(s, quantity="many")
    refuse(s, price="n/a")
    refuse(s, price="0")
    refuse(s, price="-1.50")


@check(
    "Currency and ticker are tidied, and an unknown currency is refused",
    concept="py.pydantic_validators",
    feedback="`Literal[\"USD\", \"GBP\", \"EUR\", \"ZAR\"]` refuses everything else, including `\"usd\"`. A "
    "`field_validator` with `mode=\"before\"` runs ahead of that check and can hand it the tidied value. "
    "In the default after mode the validator would never get the chance.",
)
def codes_tidied(s):
    expect.equal(read(accept(s, currency="usd"), "currency", "the position"), "USD", what=f'{label({"currency": "usd"})}.currency')
    expect.equal(read(accept(s, currency="zar "), "currency", "the position"), "ZAR", what=f'{label({"currency": "zar "})}.currency')
    expect.equal(read(accept(s, currency=" Gbp"), "currency", "the position"), "GBP", what=f'{label({"currency": " Gbp"})}.currency')
    expect.equal(read(accept(s, ticker=" orb "), "ticker", "the position"), "ORB", what=f'{label({"ticker": " orb "})}.ticker')
    refuse(s, fields=["currency"], currency="JPY")


@check(
    "Both date formats give the same date",
    concept="py.pydantic_validators",
    feedback="Pydantic already turns `2026-03-13` into a `date`. A before-validator on `as_of` only has to "
    "rearrange the day-first text into that form, using the string methods of A1.2, and hand it on.",
)
def both_date_formats(s):
    iso = read(accept(s, as_of="2026-03-13"), "as_of", "the position")
    day_first = read(accept(s, as_of="13/03/2026"), "as_of", "the position")
    expect.equal(iso, date(2026, 3, 13), what=f'{label({"as_of": "2026-03-13"})}.as_of')
    expect.equal(day_first, date(2026, 3, 13), what=f'{label({"as_of": "13/03/2026"})}.as_of')
    december = read(accept(s, as_of="01/12/2025"), "as_of", "the position")
    expect.equal(december, date(2025, 12, 1), what=f'{label({"as_of": "01/12/2025"})}.as_of')


@check(
    "A date that cannot exist is refused",
    category="edge",
    concept="py.pydantic_validators",
    feedback="Once a day-first date has been rearranged, let Pydantic decide whether it is a real date: "
    "it knows that February has no 31st and that there is no thirteenth month. Any `ValueError` raised "
    "inside a validator is reported as a `ValidationError` for that field.",
)
def impossible_dates(s):
    accept(s)
    refuse(s, fields=["as_of"], as_of="31/02/2026")
    refuse(s, fields=["as_of"], as_of="03/13/2026")
    refuse(s, fields=["as_of"], as_of="tomorrow")
    refuse(s, fields=["as_of"], as_of="")


@check(
    "A missing or strange value is refused with ValidationError, never a crash",
    category="edge",
    concept="py.exceptions",
    feedback="A `mode=\"before\"` validator receives the raw input, which may be `None`, a number or "
    "anything else, and calling `.strip()` on those raises an error that is not a `ValidationError`. "
    "Touch the value only if `isinstance(value, str)`; otherwise return it unchanged and let the field's "
    "type do the refusing.",
)
def never_crashes(s):
    accept(s)
    refuse(s, fields=["currency"], currency=None)
    refuse(s, fields=["currency"], currency=840)
    refuse(s, fields=["ticker"], ticker=None)
    refuse(s, fields=["as_of"], as_of=None)
    refuse(s, fields=["as_of"], as_of=20260313)
    refuse(s, fields=["price"], drop="price")


@check(
    "The error names exactly the fields at fault",
    concept="py.pydantic_models",
    feedback="Pydantic checks every field before it raises, and the error lists each fault under its "
    "field. Harmless variation that a validator tidies must not appear in that list: in Dev's second row "
    "the lower-case currency, the padded ticker and the day-first date are all repairable, and only the "
    "quantity is wrong.",
)
def faults_located(s):
    refuse(s, fields=["quantity"], ticker=" orb ", quantity="-4000", price="18.20", currency="usd", as_of="13/03/2026")
    refuse(s, fields=["price"], account="VH-2210", ticker="KDR", quantity="1200", price="n/a", currency="zar ")
    refuse(s, fields=["currency", "price", "quantity"], quantity="-5", price="n/a", currency="JPY")


@check("market_value is quantity times price, read like a field", concept="py.pydantic_models")
def market_value(s):
    what = "CustodianPosition.model_validate(sound_row).market_value"
    value = read(accept(s), "market_value", "CustodianPosition.model_validate(sound_row)")
    expect.true(not callable(value), "`position.market_value` should be read like a field, without brackets. Make it a property.")
    expect.close(value, 10_375.0, tol=1e-6, what=what)
    rand = read(accept(s, quantity="1200", price="7.35", currency="zar"), "market_value", "the position")
    expect.close(rand, 8_820.0, tol=1e-6, what="the market value of 1,200 shares at 7.35")


@check("value_by_currency totals market value per currency", concept="py.pydantic_models")
def totals_by_currency(s):
    positions = [
        accept(s),
        accept(s, ticker="ORB", quantity="4000", price="18.20", currency="usd"),
        accept(s, account="VH-2210", ticker="KDR", quantity="1200", price="7.35", currency="zar "),
    ]
    what = "value_by_currency(positions)"
    result = s.call("value_by_currency", positions)
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["USD", "ZAR"], what=f"the keys of {what}")
    expect.close(result["USD"], 83_175.0, tol=1e-6, what=f'{what}["USD"]')
    expect.close(result["ZAR"], 8_820.0, tol=1e-6, what=f'{what}["ZAR"]')
    expect.equal(s.call("value_by_currency", []), {}, what="value_by_currency([])")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pydantic_validators",
    feedback="A hidden case sends a ticker made only of spaces, an empty account, and a row whose numbers "
    "arrive as numbers and not as text. Text has to be tidied before the length rule is applied: a "
    "before-validator runs ahead of the `Field` constraints, whereas an after-validator runs once they "
    "have already passed. And raw input is not always text, so a validator must not assume that it is.",
)
def tidy_before_judging(s):
    refuse(s, fields=["ticker"], ticker="   ")
    refuse(s, fields=["account"], account="")
    typed = accept(s, quantity=250, price=41.5, ticker="hlx", currency="eur")
    expect.equal(read(typed, "quantity", "the position"), 250, what="the quantity")
    expect.close(read(typed, "price", "the position"), 41.5, what="the price")
    expect.equal(read(typed, "ticker", "the position"), "HLX", what="the ticker")
    expect.equal(read(typed, "currency", "the position"), "EUR", what="the currency")
    padded = accept(s, ticker="  kdr", currency=" ZAR ", as_of="02/01/2026")
    expect.equal(read(padded, "ticker", "the position"), "KDR", what="the ticker")
    expect.equal(read(padded, "as_of", "the position"), date(2026, 1, 2), what="the date")
