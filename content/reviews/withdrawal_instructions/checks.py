from qcheck import CheckFailed, check, expect

ORDER = (
    "Check the rules in the order Camille gave and stop at the first that fails. The message of the "
    "ValueError must be the reason exactly as she wrote it."
)


def row(account="VH-1001", amount="25000.00", currency="USD"):
    return {"account": account, "amount": amount, "currency": currency}


def expect_reason(s, instruction, reason, description):
    label = f"clean_instruction(row) for a row with {description}"
    error = expect.raises(ValueError, s.fn("clean_instruction"), dict(instruction), what=label)
    if str(error) != reason:
        raise CheckFailed(f"`{label}` should raise ValueError('{reason}'), but its message was {str(error)!r}.")


def split(s, rows):
    result = s.call("split_instructions", rows)
    if result is None:
        raise CheckFailed("`split_instructions(rows)` returned None. It must return the two lists: `return ready, held`.")
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        "`split_instructions(rows)` should return two lists: the ready instructions and the held ones.",
    )
    ready, held = result
    return ready, [tuple(item) for item in held]


@check("A usable instruction comes back cleaned and typed", concept="py.validation")
def clean_sound(s):
    result = s.call("clean_instruction", row(" vh-1003 ", " 25,000.00", "eur "))
    expect.equal(result, {"account": "VH-1003", "amount": 25000.0, "currency": "EUR"}, what="clean_instruction(row)")
    expect.is_type(result["amount"], float, what='clean_instruction(row)["amount"]')


@check("Each rule raises ValueError with its own reason", concept="py.exceptions", feedback=ORDER)
def reasons(s):
    expect_reason(s, row(account="  "), "missing account", "a blank account")
    expect_reason(s, row(currency="CHF"), "unknown currency", "a currency the firm does not hold")
    expect_reason(s, row(currency=""), "unknown currency", "an empty currency")
    expect_reason(s, row(amount="tbc"), "bad amount", "an amount of 'tbc'")
    expect_reason(s, row(amount=""), "bad amount", "an empty amount")
    expect_reason(s, row(amount="0"), "non-positive amount", "an amount of 0")
    expect_reason(s, row(amount="-2,500.00"), "non-positive amount", "a negative amount")


@check("When several rules fail, the first one gives the reason", category="edge", concept="py.validation", feedback=ORDER)
def first_rule_wins(s):
    expect_reason(s, row(account="", currency="CHF", amount="tbc"), "missing account", "no account, an unknown currency and a bad amount")
    expect_reason(s, row(currency="CHF", amount="-5"), "unknown currency", "an unknown currency and a negative amount")


@check(
    "nan and inf are not amounts",
    category="edge",
    concept="py.validation",
    feedback="`float('nan')` and `float('inf')` succeed, and `nan <= 0` is False, so both slip past a "
    "sign test. Ask `math.isfinite` before trusting a converted number.",
)
def not_finite(s):
    expect_reason(s, row(amount="nan"), "bad amount", "an amount of 'nan'")
    expect_reason(s, row(amount="inf"), "bad amount", "an amount of 'inf'")


@check(
    "split_instructions puts every row in exactly one list",
    concept="py.exceptions",
    feedback="Catch the ValueError inside the loop, one row at a time, and keep the position and the "
    "reason. A `try` around the whole loop stops at the first bad row and loses everything after it.",
)
def split_rows(s):
    rows = [
        row("VH-1001", "25,000.00", "USD"),
        row("VH-1005", "tbc", "EUR"),
        row("", "4000", "GBP"),
        row("vh-1004", "150000", "zar"),
        row("VH-1003", "-2500", "EUR"),
    ]
    ready, held = split(s, rows)
    expect.equal(
        ready,
        [
            {"account": "VH-1001", "amount": 25000.0, "currency": "USD"},
            {"account": "VH-1004", "amount": 150000.0, "currency": "ZAR"},
        ],
        what="the ready instructions from split_instructions(rows)",
    )
    expect.equal(
        held,
        [(2, "bad amount"), (3, "missing account"), (5, "non-positive amount")],
        what="the held (position, reason) pairs from split_instructions(rows)",
    )
    expect.equal(len(ready) + len(held), len(rows), what="ready plus held")


@check("The rows passed in are left unchanged; no rows gives two empty lists", category="quality", concept="py.validation")
def pure_and_empty(s):
    rows = [row(" vh-1001", "1,000", " usd"), row("VH-1003", "nil", "EUR")]
    s.expect_no_mutation("split_instructions", rows)
    s.expect_no_mutation("clean_instruction", rows[0])
    ready, held = split(s, [])
    expect.equal((list(ready), held), ([], []), what="split_instructions([])")
