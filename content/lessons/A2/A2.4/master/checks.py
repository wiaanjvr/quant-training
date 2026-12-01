import json
from datetime import date

from pydantic import BaseModel

from qcheck import CheckFailed, check, expect, short

WITHDRAWAL = {
    "instruction_id": "CI-2001",
    "client": "Okafor Family Trust",
    "kind": "withdrawal",
    "amount": 25000,
    "currency": "gbp",
    "value_date": "2026-03-16",
    "requested_by": "C. Laurent",
    "approved_by": "E. Vale",
}
DEPOSIT = {
    "instruction_id": "CI-2002",
    "client": "Hartwell Family Office",
    "kind": " Deposit ",
    "amount": 180000.0,
    "currency": "USD ",
    "value_date": "2026-03-17",
    "requested_by": "C. Laurent",
}


REASONS = []  # the reasons of the rejects returned by the latest run_intake, in order


def changed(base, drop=(), **changes):
    data = {**base, **changes}
    for name in drop:
        del data[name]
    return data


def read(record, name, what):
    if not hasattr(record, name):
        raise CheckFailed(f"`{what}` has no attribute called `{name}`.")
    return getattr(record, name)


def run_intake(s, rows, what="intake(json_text)"):
    """Call intake on a JSON array and return (accepted, [(row, field_name), ...])."""
    result = s.call("intake", json.dumps(rows))
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return two lists, `(accepted, rejects)`, but it returned {short(result)}.",
    )
    accepted, rejects = result
    expect.is_type(accepted, list, what=f"the accepted list of {what}")
    expect.is_type(rejects, list, what=f"the rejects list of {what}")
    for item in accepted:
        expect.true(
            isinstance(item, BaseModel) and type(item).__name__ == "CashInstruction",
            f"Every accepted item should be a `CashInstruction`, a Pydantic model, but one of them is {short(item)}.",
        )
    found = []
    REASONS.clear()
    for item in rejects:
        row = read(item, "row", "a Reject")
        field_name = read(item, "field_name", "a Reject")
        reason = read(item, "reason", "a Reject")
        expect.true(
            isinstance(reason, str) and reason.strip() != "",
            f"Every Reject needs a `reason` a person can act on, but one of them has {reason!r}.",
        )
        found.append((row, field_name))
        REASONS.append(reason)
    return accepted, found


def first_reject(found):
    """Describe the first reject of the latest intake, for a message about an unexpected refusal."""
    row, field_name = found[0]
    text = f"row {row} was rejected under `{field_name}` ({REASONS[0]})."
    if field_name == "instruction_id":
        text += " Nothing in this file repeats an id: is `intake` remembering ids from an earlier call?"
    return text


def ids(accepted):
    return [read(item, "instruction_id", "an accepted instruction") for item in accepted]


def faults_of(s, row, description):
    """The field names under which a single-row file is rejected. The row must not be accepted."""
    what = f"intake(a file holding {description})"
    accepted, found = run_intake(s, [row], what)
    expect.true(accepted == [], f"`{what}` should accept nothing, but it accepted {short(accepted)}.")
    expect.true(found != [], f"`{what}` should report a Reject, but the rejects list is empty.")
    expect.true(all(row_number == 1 for row_number, _ in found), f"The only row in `{what}` is row 1, but the rejects name rows {[n for n, _ in found]}.")
    return sorted(field_name for _, field_name in found)


def accepted_one(s, row, description):
    what = f"intake(a file holding {description})"
    accepted, found = run_intake(s, [row], what)
    if found:
        raise CheckFailed(f"`{what}` should accept the instruction, but {first_reject(found)}")
    expect.equal(len(accepted), 1, what=f"the number of instructions accepted by {what}")
    return accepted[0]


@check("A sound file is accepted in full, tidied and typed", concept="py.pydantic_models")
def sound_file(s):
    what = "intake(a file holding one sound withdrawal and one sound deposit)"
    accepted, found = run_intake(s, [WITHDRAWAL, DEPOSIT], what)
    if found:
        raise CheckFailed(f"`{what}` should reject nothing, but {first_reject(found)}")
    expect.equal(ids(accepted), ["CI-2001", "CI-2002"], what=f"the instruction ids accepted by {what}")
    withdrawal, deposit = accepted
    expect.equal(read(withdrawal, "kind", "the withdrawal"), "WITHDRAWAL", what='the kind stored for "withdrawal"')
    expect.equal(read(withdrawal, "currency", "the withdrawal"), "GBP", what='the currency stored for "gbp"')
    amount = read(withdrawal, "amount", "the withdrawal")
    expect.is_type(amount, float, what="the amount stored for the JSON number 25000")
    expect.close(amount, 25_000.0, what="the amount stored for the JSON number 25000")
    expect.equal(read(withdrawal, "value_date", "the withdrawal"), date(2026, 3, 16), what='the value_date stored for "2026-03-16"')
    expect.equal(read(withdrawal, "approved_by", "the withdrawal"), "E. Vale", what="the withdrawal's approved_by")
    expect.equal(read(deposit, "kind", "the deposit"), "DEPOSIT", what='the kind stored for " Deposit "')
    expect.equal(read(deposit, "currency", "the deposit"), "USD", what='the currency stored for "USD "')
    expect.equal(read(deposit, "approved_by", "the deposit"), None, what="the approved_by of a deposit that has none")


@check(
    "An amount must arrive as a number above zero",
    concept="py.pydantic_models",
    feedback="In lax mode a float field converts text that looks like a number, and reads `\"25.000\"` as "
    "twenty-five. `Field(strict=True)` switches conversion off for that one field. Switching it off for "
    "the whole model would also refuse a date that arrives as text.",
)
def amount_is_a_number(s):
    accepted_one(s, WITHDRAWAL, "a sound withdrawal")
    expect.equal(faults_of(s, changed(WITHDRAWAL, amount="25000"), 'an amount of "25000", as text'), ["amount"], what='the fields rejected for an amount of "25000", as text')
    expect.equal(faults_of(s, changed(WITHDRAWAL, amount="25.000"), 'an amount of "25.000", as text'), ["amount"], what='the fields rejected for an amount of "25.000", as text')
    expect.equal(faults_of(s, changed(WITHDRAWAL, amount=0), "an amount of 0"), ["amount"], what="the fields rejected for an amount of 0")
    expect.equal(faults_of(s, changed(DEPOSIT, amount=-500.0), "an amount of -500.0"), ["amount"], what="the fields rejected for an amount of -500.0")


@check(
    "A withdrawal needs approval from someone other than its requester",
    concept="py.pydantic_validators",
    feedback="This rule involves three fields, so it cannot be attached to any one of them. A "
    "`model_validator` with `mode=\"after\"` sees the finished instruction. Its error has an empty `loc`, "
    "which is why the reject is filed under `instruction`.",
)
def second_pair_of_eyes(s):
    unapproved = changed(WITHDRAWAL, drop=("approved_by",))
    expect.equal(faults_of(s, unapproved, "a withdrawal with no approved_by"), ["instruction"], what="the fields rejected for a withdrawal with no approved_by")
    null_approval = changed(WITHDRAWAL, approved_by=None)
    expect.equal(faults_of(s, null_approval, "a withdrawal whose approved_by is null"), ["instruction"], what="the fields rejected for a withdrawal whose approved_by is null")
    self_approved = changed(WITHDRAWAL, approved_by="C. Laurent")
    expect.equal(faults_of(s, self_approved, "a withdrawal approved by its requester"), ["instruction"], what="the fields rejected for a withdrawal approved by its requester")
    accepted_one(s, DEPOSIT, "a deposit with no approved_by")
    accepted_one(s, changed(DEPOSIT, approved_by="E. Vale"), "a deposit that happens to be approved")


@check(
    "Every fault in every row is reported, under the right row and field",
    concept="py.pydantic_validators",
    feedback="Pydantic finds every fault in a row before it raises: loop over all of `error.errors()` and "
    "file each one under the first item of its `loc`. A field the model does not declare is ignored "
    "unless the model's configuration forbids extras. Rows are counted from 1, and a bad row must not "
    "stop the rows after it from being read.",
)
def every_fault_reported(s):
    several = changed(WITHDRAWAL, instruction_id="CI-2003", amount=-5, currency="JPY", beneficiary_override="GB29 0000")
    unknown_kind = changed(DEPOSIT, instruction_id="CI-2004", kind="transfer")
    what = "intake(a file whose rows 2 and 4 are faulty)"
    accepted, found = run_intake(s, [DEPOSIT, several, WITHDRAWAL, unknown_kind], what)
    expect.equal(ids(accepted), ["CI-2002", "CI-2001"], what=f"the instruction ids accepted by {what}")
    expect.equal(
        sorted(found),
        [(2, "amount"), (2, "beneficiary_override"), (2, "currency"), (4, "kind")],
        what=f"the (row, field_name) pairs rejected by {what}",
    )


@check(
    "Rejects and accepted instructions cannot be altered",
    category="quality",
    concept="py.dataclasses",
    feedback="An accepted instruction is frozen through the model's configuration, "
    "`ConfigDict(frozen=True)`. A `Reject` is built by your own code from values it has already examined, "
    "so it needs no validation: a frozen dataclass with three annotated fields is the right size of tool.",
)
def records_are_immutable(s):
    accepted, found = run_intake(s, [WITHDRAWAL, changed(DEPOSIT, amount=-1)])
    expect.equal(found, [(2, "amount")], what="the (row, field_name) pairs rejected")
    result = s.call("intake", json.dumps([WITHDRAWAL, changed(DEPOSIT, amount=-1)]))
    instruction, reject = result[0][0], result[1][0]
    expect.is_type(read(reject, "row", "a Reject"), int, what="reject.row")
    for record, name, value, what in [
        (reject, "row", 99, "reject.row = 99"),
        (reject, "reason", "", 'reject.reason = ""'),
        (instruction, "amount", 1.0, "instruction.amount = 1.0"),
        (instruction, "approved_by", "C. Laurent", 'instruction.approved_by = "C. Laurent"'),
    ]:
        try:
            setattr(record, name, value)
        except Exception:  # noqa: BLE001 - any refusal will do: the two record types raise different errors
            continue
        raise CheckFailed(f"`{what}` should raise an error, but the assignment went through and the record changed.")
    expect.close(read(instruction, "amount", "the instruction"), 25_000.0, what="instruction.amount after the failed assignment")


@check(
    "A repeated instruction_id is rejected as a duplicate",
    concept="py.validation",
    feedback="No single instruction can know that another one shares its id, so this rule cannot live in "
    "the model. It belongs to the function that reads the file: remember the ids accepted so far, and "
    "reject a valid instruction whose id is already among them.",
)
def duplicates(s):
    again = changed(WITHDRAWAL, amount=26000)
    what = "intake(a file whose third row repeats the id of its first)"
    accepted, found = run_intake(s, [WITHDRAWAL, DEPOSIT, again], what)
    expect.equal(ids(accepted), ["CI-2001", "CI-2002"], what=f"the instruction ids accepted by {what}")
    expect.equal(found, [(3, "instruction_id")], what=f"the (row, field_name) pairs rejected by {what}")
    expect.close(read(accepted[0], "amount", "the instruction"), 25_000.0, what="the amount of the instruction that was accepted first")


@check(
    "Text that is not a JSON array raises ValueError",
    category="edge",
    concept="py.exceptions",
    feedback="`json.loads` already raises a kind of `ValueError` for text that is not JSON. Valid JSON "
    "that is an object and not an array needs a test of your own, or the loop would walk over its keys "
    "and report each one as a bad row.",
)
def not_an_array(s):
    function = s.fn("intake")
    expect.raises(ValueError, function, json.dumps(WITHDRAWAL), what="intake(a single JSON object, not an array)")
    expect.raises(ValueError, function, json.dumps([WITHDRAWAL])[:40], what="intake(a file cut off halfway)")
    expect.raises(ValueError, function, '"CI-2001"', what='intake(a JSON string)')


@check("net_cash nets deposits against withdrawals in each currency", concept="py.pydantic_models")
def net_cash_per_currency(s):
    rows = [
        WITHDRAWAL,
        changed(DEPOSIT, instruction_id="CI-2005", amount=40000, currency="GBP"),
        DEPOSIT,
        changed(WITHDRAWAL, instruction_id="CI-2006", amount=30000.5, currency="usd"),
        changed(WITHDRAWAL, instruction_id="CI-2007", amount=900000, currency="ZAR"),
    ]
    accepted, found = run_intake(s, rows)
    if found:
        raise CheckFailed(f"`intake(a sound file of five instructions)` should reject nothing, but {first_reject(found)}")
    expect.equal(len(accepted), 5, what="the number of instructions accepted from a sound file of five")
    what = "net_cash(accepted)"
    result = s.call("net_cash", accepted)
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["GBP", "USD", "ZAR"], what=f"the keys of {what}")
    expect.close(result["GBP"], 15_000.0, tol=1e-6, what=f'{what}["GBP"]')
    expect.close(result["USD"], 149_999.5, tol=1e-6, what=f'{what}["USD"]')
    expect.close(result["ZAR"], -900_000.0, tol=1e-6, what=f'{what}["ZAR"]')
    expect.equal(s.call("net_cash", []), {}, what="net_cash([])")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.pydantic_validators",
    feedback="A hidden case sends values of the wrong type: `null` or a number where `kind` or "
    "`currency` should be, and array items that are not objects at all. A before-validator sees the raw "
    "input and must touch it only when it is text; anything else goes back unchanged for the type check "
    "to refuse. A row that is not an object has no field to blame, so it is filed under `instruction`, "
    "and the rows after it are still read.",
)
def raw_input_of_any_type(s):
    rows = [
        changed(WITHDRAWAL, kind=None),
        changed(DEPOSIT, currency=840),
        "CI-2010",
        [1, 2, 3],
        None,
        changed(DEPOSIT, instruction_id="CI-2011", kind=7, currency=None),
        changed(DEPOSIT, instruction_id="CI-2012"),
    ]
    accepted, found = run_intake(s, rows)
    expect.equal(ids(accepted), ["CI-2012"], what="the instruction ids accepted")
    expect.equal(
        sorted(found),
        [(1, "kind"), (2, "currency"), (3, "instruction"), (4, "instruction"), (5, "instruction"), (6, "currency"), (6, "kind")],
        what="the (row, field_name) pairs rejected",
    )


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.validation",
    feedback="A hidden case reuses the id of an instruction that was refused earlier in the same file, "
    "repeats an accepted id more than once, and then reads the same file a second time. Only an "
    "instruction that was accepted can make a later one a duplicate. And whatever `intake` remembers "
    "about one file must not survive into the next call: keep that memory inside the function.",
)
def file_level_bookkeeping(s):
    rows = [
        changed(WITHDRAWAL, drop=("approved_by",)),
        WITHDRAWAL,
        changed(WITHDRAWAL, amount=1.0),
        DEPOSIT,
        changed(DEPOSIT, client="Lindqvist Estate"),
        changed(WITHDRAWAL, kind="deposit"),
    ]
    expected = [(1, "instruction"), (3, "instruction_id"), (5, "instruction_id"), (6, "instruction_id")]
    accepted, found = run_intake(s, rows)
    expect.equal(ids(accepted), ["CI-2001", "CI-2002"], what="the instruction ids accepted")
    expect.equal(sorted(found), expected, what="the (row, field_name) pairs rejected")
    accepted, found = run_intake(s, rows)
    expect.equal(ids(accepted), ["CI-2001", "CI-2002"], what="the instruction ids accepted on a second reading")
    expect.equal(sorted(found), expected, what="the (row, field_name) pairs rejected on a second reading")
