from qcheck import check, expect

SUM_OF_PRICES_ON_THE_13TH = 343.67
TRUE_TOTALS = (3170.0, 3200.0)


def _total(s):
    total = s.var("control_total")
    expect.true(
        isinstance(total, (int, float)) and not isinstance(total, bool),
        "`control_total` should still be the number the loop adds up",
    )
    return total


def _texts(value, depth=0):
    """Every piece of text inside a value, looking a few levels into lists, tuples and dicts."""
    if isinstance(value, str):
        yield value
    elif depth < 3 and isinstance(value, dict):
        for item in value.values():
            yield from _texts(item, depth + 1)
    elif depth < 3 and isinstance(value, (list, tuple)):
        for item in value:
            yield from _texts(item, depth + 1)


@check("the moved column was read by position")
def e1(s):
    expect.true(
        abs(_total(s) - SUM_OF_PRICES_ON_THE_13TH) < 0.005,
        "run the position-based code, unchanged, on the file for the 13th",
    )


@check("the export is read by column name")
def e2(s):
    expect.true(s.uses_call("DictReader"), "read the file with `csv.DictReader`")
    total = _total(s)
    expect.true(
        any(abs(total - true_total) < 0.005 for true_total in TRUE_TOTALS),
        "`control_total` should be the quantity column added up: 3,200 for the 13th, 3,170 for the 12th",
    )


@check("the file was read with the wrong encoding")
def e3(s):
    garbled = "Ã«" in s.stdout or any("Ã«" in text for value in list(s.ns.values()) for text in _texts(value))
    expect.true(garbled, "open the file with `encoding=\"cp1252\"` and print the client names")
