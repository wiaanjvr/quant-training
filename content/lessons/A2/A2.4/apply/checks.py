import json
from datetime import date

from pydantic import BaseModel, ValidationError

from qcheck import CheckFailed, check, expect, short

SOUND = {
    "trade_id": "HS-88121",
    "ticker": "hlx",
    "side": "buy",
    "quantity": 500,
    "price": 41.5,
    "fees": 62.25,
    "currency": "USD",
    "trade_date": "2026-03-12",
    "settle_date": "2026-03-16",
}
SALE = {
    "trade_id": "HS-88140",
    "ticker": "ORB",
    "side": "Sell",
    "quantity": 300,
    "price": 18.2,
    "fees": 27.3,
    "currency": "GBP",
    "trade_date": "2026-03-12",
    "settle_date": "2026-03-13",
}


def document(base=None, drop=(), **changes):
    """One confirmation as JSON text: a sound one with some values changed or left out."""
    data = {**(SOUND if base is None else base), **changes}
    for name in drop:
        del data[name]
    return json.dumps(data)


def label(changes):
    if not changes:
        return "Confirmation.model_validate_json(sound_document)"
    inner = ", ".join(f'"{name}": {json.dumps(value)}' for name, value in changes.items())
    return f"Confirmation.model_validate_json('{{..., {inner}}}')"


def the_model(s):
    """The player's Confirmation, which must be a Pydantic model."""
    if not s.has("Confirmation"):
        raise CheckFailed(
            "I could not find a class called `Confirmation`. Check the spelling and that it is defined at "
            "the top level of your file."
        )
    found = s.ns["Confirmation"]
    if not (isinstance(found, type) and issubclass(found, BaseModel)):
        raise CheckFailed("`Confirmation` should be a Pydantic model: a class that inherits from `BaseModel`.")
    return found


def accept(s, base=None, drop=(), **changes):
    model = the_model(s)
    what = label(changes)
    try:
        return model.model_validate_json(document(base, drop, **changes))
    except ValidationError as error:
        first = error.errors()[0]
        where = str(first["loc"][0]) if first["loc"] else "the confirmation"
        raise CheckFailed(
            f"With the rest of the document sound, `{what}` should be accepted, but it was refused: "
            f"{where}: {first['msg']}."
        ) from None
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refuse(s, **changes):
    model = the_model(s)
    what = label(changes)
    try:
        result = model.model_validate_json(document(**changes))
    except ValidationError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"With the rest of the document sound, `{what}` should raise ValidationError, but it raised "
            f"{type(exc).__name__}: {exc}",
            raised=type(exc).__name__,
        ) from None
    raise CheckFailed(
        f"With the rest of the document sound, `{what}` should raise ValidationError, but it was accepted "
        f"as {short(result)}."
    )


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`. Is `{name}` declared on the model?")
    return getattr(record, name)


def fault_fields(s, text, what):
    """Call problems(text) and return the field named by each "field: message" string."""
    result = s.call("problems", text)
    expect.is_type(result, list, what=what)
    fields = []
    for item in result:
        expect.true(
            isinstance(item, str) and ": " in item and item.split(": ", 1)[1].strip() != "",
            f"Each item of `{what}` should be a string of the form \"field: message\", but one of them is {item!r}.",
        )
        fields.append(item.split(": ", 1)[0])
    return fields


@check("The sound example is accepted, tidied and typed", concept="py.pydantic_models")
def sound_confirmation(s):
    what = "Confirmation.model_validate_json(sound_document)"
    confirmation = accept(s)
    expect.equal(read(confirmation, "trade_id", what), "HS-88121", what=f"{what}.trade_id")
    expect.equal(read(confirmation, "ticker", what), "HLX", what=f"{what}.ticker")
    expect.equal(read(confirmation, "side", what), "BUY", what=f"{what}.side")
    expect.equal(read(confirmation, "quantity", what), 500, what=f"{what}.quantity")
    expect.close(read(confirmation, "fees", what), 62.25, what=f"{what}.fees")
    expect.equal(read(confirmation, "trade_date", what), date(2026, 3, 12), what=f"{what}.trade_date")
    expect.equal(read(confirmation, "settle_date", what), date(2026, 3, 16), what=f"{what}.settle_date")
    without_fees = accept(s, drop=("fees",))
    expect.close(read(without_fees, "fees", "the confirmation"), 0.0, what="the fees of a confirmation with no fees field")


@check(
    "net_amount adds fees to a purchase and subtracts them from a sale",
    concept="py.pydantic_models",
    feedback="Fees always work against the client. A purchase costs the value of the shares plus the "
    "fees; a sale brings in the value of the shares less the fees. A property on a model is written "
    "exactly as on any other class.",
)
def net_amount(s):
    purchase = read(accept(s), "net_amount", "the confirmation")
    expect.true(not callable(purchase), "`confirmation.net_amount` should be read like a field, without brackets. Make it a property.")
    expect.close(purchase, 20_812.25, tol=1e-6, what="the net amount of buying 500 shares at 41.50 with fees of 62.25")
    sale = read(accept(s, base=SALE), "net_amount", "the confirmation")
    expect.close(sale, 5_432.70, tol=1e-6, what="the net amount of selling 300 shares at 18.20 with fees of 27.30")


@check(
    "A fault in a single field is refused",
    concept="py.pydantic_validators",
    feedback="Each of these is a rule about one field, and each can be declared with the field: "
    "`Field(gt=0)`, `Field(default=0.0, ge=0)` and `Literal[...]`. Only `side` needs tidying first.",
)
def single_field_rules(s):
    accept(s)
    refuse(s, fees=-12.5)
    refuse(s, quantity=0)
    refuse(s, quantity=-500)
    refuse(s, price=0)
    refuse(s, side="hold")
    refuse(s, currency="JPY")
    accept(s, side="sElL")
    accept(s, fees=0)


@check(
    "A trade cannot settle before it is traded, but may settle the same day",
    concept="py.pydantic_validators",
    feedback="A rule that compares two fields cannot live on either of them. A `model_validator` with "
    "`mode=\"after\"` runs once every field has passed, sees the finished object, and returns `self`. "
    "`date` objects compare with `<`.",
)
def settlement_order(s):
    refuse(s, settle_date="2026-03-10")
    refuse(s, trade_date="2026-03-17")
    accept(s, settle_date="2026-03-12")
    accept(s, trade_date="2026-02-27", settle_date="2026-03-03")


@check("problems returns an empty list for a sound confirmation", concept="py.exceptions")
def problems_sound(s):
    expect.equal(s.call("problems", document()), [], what="problems(sound_document)")
    expect.equal(s.call("problems", document(SALE)), [], what="problems(sound_sale_document)")


@check(
    "problems reports every fault, each under its field",
    concept="py.pydantic_validators",
    feedback="`error.errors()` is a list with one dict per fault. The field name is the first item of the "
    "fault's `loc` tuple and the text is its `msg`. Loop over all of them: Pydantic has already found "
    "every fault in the document.",
)
def problems_per_fault(s):
    what = 'problems(a document with fees of -12.5, a quantity of 0 and the currency "JPY")'
    fields = fault_fields(s, document(fees=-12.5, quantity=0, currency="JPY"), what)
    expect.equal(sorted(fields), ["currency", "fees", "quantity"], what=f"the fields named by {what}")
    what = 'problems(a document with the side "hold")'
    fields = fault_fields(s, document(side="hold"), what)
    expect.equal(fields, ["side"], what=f"the fields named by {what}")


@check(
    "Dates that contradict each other are reported under confirmation",
    category="edge",
    concept="py.pydantic_validators",
    feedback="An error raised by a model validator has an empty `loc`: no single field is to blame, so "
    "there is no first item to read. Test for the empty tuple before you index it.",
)
def problems_cross_field(s):
    what = "problems(a document that settles before its trade date)"
    fields = fault_fields(s, document(settle_date="2026-03-10"), what)
    expect.equal(fields, ["confirmation"], what=f"the fields named by {what}")


@check(
    "Unreadable JSON is reported under confirmation, not raised",
    category="edge",
    concept="py.csv_json",
    feedback="`Model.model_validate_json(text)` parses and validates in one step, and reports text that "
    "is not valid JSON as a `ValidationError` like any other fault, with an empty `loc`. `json.loads` "
    "raises an error of its own instead, which would escape an `except ValidationError`.",
)
def problems_unreadable(s):
    what = "problems(a document cut off halfway)"
    fields = fault_fields(s, document()[:57], what)
    expect.equal(fields, ["confirmation"], what=f"the fields named by {what}")
    what = 'problems("")'
    fields = fault_fields(s, "", what)
    expect.equal(fields, ["confirmation"], what=f"the fields named by {what}")


@check(
    "ledger_row returns plain data that json.dumps accepts",
    concept="py.csv_json",
    feedback="`json.dumps` cannot write a `date`. `model.model_dump(mode=\"json\")` returns the fields as "
    "JSON-ready values, with dates as text. A property is not a field, so `net_amount` has to be added to "
    "the dict.",
)
def ledger_row_is_json_ready(s):
    what = "ledger_row(confirmation)"
    row = s.call("ledger_row", accept(s))
    expect.is_type(row, dict, what=what)
    try:
        json.dumps(row)
    except TypeError as exc:
        raise CheckFailed(f"`json.dumps({what})` raised TypeError: {exc}") from None
    expected = {
        "trade_id": "HS-88121",
        "ticker": "HLX",
        "side": "BUY",
        "quantity": 500,
        "currency": "USD",
        "trade_date": "2026-03-12",
        "settle_date": "2026-03-16",
    }
    for name, value in expected.items():
        expect.true(name in row, f"`{what}` has no entry for `{name}`. Its keys are: {', '.join(sorted(row))}.")
        expect.equal(row[name], value, what=f'{what}["{name}"]')
    for name, value in {"price": 41.5, "fees": 62.25, "net_amount": 20_812.25}.items():
        expect.true(name in row, f"`{what}` has no entry for `{name}`. Its keys are: {', '.join(sorted(row))}.")
        expect.close(row[name], value, tol=1e-6, what=f'{what}["{name}"]')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pydantic_models",
    feedback="A hidden case sends a confirmation with most of its fields missing, JSON that is valid but "
    "is not an object, and a sale whose fees were left out. A missing field is a fault of that field and "
    "is reported under its own name. Anything with no field to blame is reported under `confirmation`. A "
    "sale with no fees brings in exactly quantity times price, and its ledger row still carries `fees` "
    "of 0.0.",
)
def gaps_and_non_objects(s):
    fields = fault_fields(s, json.dumps({"trade_id": "HS-90001", "fees": 4.0}), "problems(...)")
    expect.equal(
        sorted(fields),
        ["currency", "price", "quantity", "settle_date", "side", "ticker", "trade_date"],
        what="the fields named for a document with fields missing",
    )
    expect.equal(fault_fields(s, "[1, 2, 3]", "problems(...)"), ["confirmation"], what="the fields named for a JSON list")
    expect.equal(fault_fields(s, '"HS-88121"', "problems(...)"), ["confirmation"], what="the fields named for a JSON string")
    sale = accept(s, base=SALE, drop=("fees",))
    expect.close(read(sale, "net_amount", "the sale"), 5_460.0, tol=1e-6, what="the net amount of a sale with no fees")
    row = s.call("ledger_row", sale)
    expect.is_type(row, dict, what="the ledger row")
    json.dumps(row)
    expect.close(row.get("fees"), 0.0, what="the fees in the ledger row")
    expect.equal(row.get("side"), "SELL", what="the side in the ledger row")
    expect.close(row.get("net_amount"), 5_460.0, tol=1e-6, what="the net amount in the ledger row")
