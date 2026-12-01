import builtins
import json
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

EXPORT_12 = "exports/positions_2026-01-12.csv"
EXPORT_13 = "exports/positions_2026-01-13.csv"
KEYS = ["account", "currency", "price", "quantity", "ticker"]

BY_NAME = (
    "A `csv.reader` row is a list, and a list only knows positions. A `csv.DictReader` row is a dict "
    "keyed by the header line, so `row[\"quantity\"]` finds the quantity wherever the custodian has put it."
)


def write_file(name, text):
    with open(name, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def positions_from(s, path, what):
    """Call read_positions and check the shape of what it returns."""
    rows = s.call("read_positions", path)
    expect.is_type(rows, list, what=what)
    for row in rows:
        expect.true(isinstance(row, dict), f"`{what}` should be a list of dicts, but it contains {short(row)}.")
    return rows


def expect_position(row, expected, what, exact_keys=False):
    if exact_keys:
        expect.equal(sorted(row), KEYS, what=f"the keys of {what}")
    for key in KEYS:
        expect.true(key in row, f'`{what}` has no "{key}" key: {short(row)}.')
    for key in ["account", "ticker", "currency"]:
        expect.equal(row[key], expected[key], what=f'{what}["{key}"]')
    expect.true(
        type(row["quantity"]) is int,
        f'`{what}["quantity"]` should be an int, but it is {short(row["quantity"])} ({type(row["quantity"]).__name__}). '
        "Everything in a CSV file arrives as text until you convert it.",
    )
    expect.equal(row["quantity"], expected["quantity"], what=f'{what}["quantity"]')
    expect.is_type(row["price"], float, what=f'{what}["price"]')
    expect.close(row["price"], expected["price"], what=f'{what}["price"]')


def load_json(path, what):
    """Read back a file the player's function should have written."""
    expect.true(Path(path).exists(), f"`{what}` did not create the file `{path}`.")
    text = Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(text), text
    except json.JSONDecodeError as error:
        raise CheckFailed(
            f"After `{what}`, the file `{path}` is not valid JSON ({error.msg}). It begins: {short(text[:70])}"
        ) from None


def files_opened(s, name, *args):
    """Call a player function, recording every file it opens with open()."""
    records = []
    real_open = builtins.open

    def tracking_open(file, mode="r", *rest, **kwargs):
        handle = real_open(file, mode, *rest, **kwargs)
        encoding = kwargs.get("encoding")
        if encoding is None and len(rest) >= 2:
            encoding = rest[1]
        records.append({"mode": mode, "encoding": encoding, "handle": handle})
        return handle

    builtins.open = tracking_open
    try:
        result = s.call(name, *args)
    finally:
        builtins.open = real_open
    return result, records


@check(
    "latest_export: the most recent position export in the folder",
    concept="py.pathlib",
    feedback="A glob pattern has to match the whole file name. `positions_*.csv` begins with "
    "`positions_` and ends with `.csv`; `*` on its own, `*.csv` or `positions_*` also match the trades "
    "file, the cover note, or a transfer that has not finished. Sort the matches and take the last.",
)
def latest(s):
    what = 'latest_export("exports")'
    result = s.call("latest_export", "exports")
    expect.true(
        isinstance(result, Path),
        f"`{what}` should return a Path, but it returned {short(result)} ({type(result).__name__}).",
    )
    expect.equal(result.name, "positions_2026-01-13.csv", what=f"{what}.name")
    expect.true(
        result.exists(),
        f"`{what}` returned {short(str(result))}, which does not exist. The paths `glob` gives you already "
        "include the folder; return one of them as it is.",
    )


@check(
    "latest_export: a folder with no export raises FileNotFoundError naming the folder",
    category="edge",
    concept="py.exceptions",
    feedback="An empty list of matches has no last item, and returning None would move the failure to "
    "wherever the path is next used. Test for the empty list and raise `FileNotFoundError` yourself, "
    "with the folder in the message.",
)
def no_export(s):
    error = expect.raises(FileNotFoundError, s.fn("latest_export"), "archive")
    expect.true(
        "archive" in str(error),
        f'`latest_export("archive")` raised FileNotFoundError with the message {str(error)!r}. '
        "The message should name the folder that was searched.",
    )


@check(
    "read_positions: one typed dict per row, with exactly the five keys",
    concept="py.csv_json",
    feedback="A `DictReader` row holds every column in the file, all of it as text. Build a new dict for "
    "each row from the five columns you need, converting the quantity with `int()` and the price with "
    "`float()` as you go. What the custodian adds next month then never reaches the rest of the firm.",
)
def typed_rows(s):
    what = f'read_positions("{EXPORT_12}")'
    rows = positions_from(s, EXPORT_12, what)
    expect.equal(len(rows), 6, what=f"len({what})")
    expect_position(
        rows[0],
        {"account": "VH-1001", "ticker": "ALD", "quantity": 400, "price": 66.43, "currency": "USD"},
        f"{what}[0]",
        exact_keys=True,
    )
    expect_position(
        rows[4],
        {"account": "VH-1003", "ticker": "CSM", "quantity": 900, "price": 18.10, "currency": "EUR"},
        f"{what}[4]",
        exact_keys=True,
    )


@check(
    "read_positions: a client name containing a comma, and a ticker typed with spaces",
    category="edge",
    concept="py.string_methods",
    feedback="`\"Adeyemi, F. and K.\"` is one value: the quotes tell a CSV reader that the comma inside "
    "belongs to the name. Splitting the line on commas yourself shifts every later column by one. Let "
    "the `csv` module read the row, then clean the text values it gives you with `strip()` and `upper()`.",
)
def awkward_text(s):
    what = f'read_positions("{EXPORT_12}")'
    rows = positions_from(s, EXPORT_12, what)
    expect.equal(len(rows), 6, what=f"len({what})")
    expect_position(
        rows[2],
        {"account": "VH-1002", "ticker": "BWS", "quantity": 1500, "price": 10.59, "currency": "GBP"},
        f"{what}[2]",
    )
    expect.equal(rows[5].get("ticker"), "QLN", what=f'{what}[5]["ticker"]')


@check(
    "read_positions: the file for the 13th has its columns in a different order",
    concept="py.csv_json",
    feedback=BY_NAME,
)
def moved_columns(s):
    what = f'read_positions("{EXPORT_13}")'
    rows = positions_from(s, EXPORT_13, what)
    expect.equal(len(rows), 7, what=f"len({what})")
    expect_position(
        rows[0],
        {"account": "VH-1001", "ticker": "ALD", "quantity": 400, "price": 67.10, "currency": "USD"},
        f"{what}[0]",
    )
    expect_position(
        rows[5],
        {"account": "VH-1003", "ticker": "QLN", "quantity": 150, "price": 113.90, "currency": "USD"},
        f"{what}[5]",
    )


@check(
    "read_positions states the encoding and leaves no file open",
    category="quality",
    concept="py.files",
    feedback="`with open(path, encoding=\"utf-8\", newline=\"\") as handle:` does both jobs. The block "
    "closes the file when it ends, even if a row raises an exception half way through, and the "
    "encoding makes the result the same on every machine instead of depending on its settings.",
)
def opened_properly(s):
    rows, records = files_opened(s, "read_positions", EXPORT_12)
    expect.is_type(rows, list, what=f'read_positions("{EXPORT_12}")')
    expect.equal(len(rows), 6, what=f'len(read_positions("{EXPORT_12}"))')
    for record in records:
        expect.true(
            record["handle"].closed,
            "`read_positions` returned with the file still open. Open it in a `with` block, which closes "
            "it for you.",
        )
        expect.true(
            record["encoding"] is not None,
            "`read_positions` opened the file without saying which encoding to read it with.",
        )


@check(
    "value_by_currency: quantity times price, totalled separately for each currency",
    category="numerical",
    concept="py.dicts",
    feedback="A hundred dollars and a hundred rand do not make two hundred of anything. Keep one running "
    "total per currency in a dict: `totals[currency] = totals.get(currency, 0.0) + quantity * price`.",
)
def currency_totals(s):
    positions = [
        {"account": "VH-1001", "ticker": "ALD", "quantity": 400, "price": 66.43, "currency": "USD"},
        {"account": "VH-1001", "ticker": "DNP", "quantity": 250, "price": 134.35, "currency": "ZAR"},
        {"account": "VH-1002", "ticker": "BWS", "quantity": 1500, "price": 10.59, "currency": "GBP"},
        {"account": "VH-1002", "ticker": "ALD", "quantity": 150, "price": 66.43, "currency": "USD"},
        {"account": "VH-1003", "ticker": "QLN", "quantity": 120, "price": 114.59, "currency": "USD"},
    ]
    what = "value_by_currency(positions)"
    totals = s.call("value_by_currency", positions)
    expect.is_type(totals, dict, what=what)
    expect.equal(sorted(totals), ["GBP", "USD", "ZAR"], what=f"sorted({what})")
    expect.close(totals["USD"], 50287.30, tol=1e-6, what=f'{what}["USD"]')
    expect.close(totals["ZAR"], 33587.50, tol=1e-6, what=f'{what}["ZAR"]')
    expect.close(totals["GBP"], 15885.00, tol=1e-6, what=f'{what}["GBP"]')


@check(
    "write_summary: the file it writes is JSON that reads back as the same dict",
    concept="py.csv_json",
    feedback="`json.dump(summary, handle, indent=2)` writes real JSON: double quotes, and numbers that "
    "are still numbers when read back. Writing `str(summary)` produces Python's own notation, which "
    "`json.load` rejects.",
)
def summary_file(s):
    summary = {"USD": 50287.3, "ZAR": 33587.5, "GBP": 15885.0}
    what = 'write_summary(summary, "check_summary.json")'
    s.call("write_summary", summary, "check_summary.json")
    loaded, text = load_json("check_summary.json", what)
    expect.equal(loaded, summary, what=f"the contents of check_summary.json after {what}")
    expect.true(
        "\n  " in text,
        f"After `{what}` the file is a single line of JSON. Pass `indent=2` to `json.dump` so that a "
        "person can read it too.",
    )


@check(
    "write_summary: writing again replaces the file instead of adding to it",
    category="edge",
    concept="py.files",
    feedback="Mode `\"w\"` starts the file afresh on every call, which is right for a summary: the file "
    "always holds one complete document. Mode `\"a\"` would put a second JSON document after the first, "
    "and two documents in one file are not valid JSON.",
)
def summary_replaced(s):
    what = 'two calls of write_summary on "check_twice.json"'
    s.call("write_summary", {"USD": 50287.3, "ZAR": 33587.5, "GBP": 15885.0}, "check_twice.json")
    s.call("write_summary", {"EUR": 24945.0}, "check_twice.json")
    loaded, _ = load_json("check_twice.json", what)
    expect.equal(loaded, {"EUR": 24945.0}, what=f"the contents of the file after {what}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.csv_json",
    feedback="A hidden case uses a folder whose exports span a year end and sit beside other files with "
    "similar names, an export with extra columns in yet another order, an export that contains a header "
    "and no rows, and an empty list of positions. Only `positions_*.csv` files are exports; rows are "
    "read by column name; and a file with no rows, or a list with no positions, gives an empty result "
    "instead of an error.",
)
def other_mornings(s):
    folder = Path("hidden_delivery")
    folder.mkdir(exist_ok=True)
    header = "client,price,isin,currency,account,quantity,ticker\n"
    write_file(folder / "positions_2025-12-31.csv", header)
    write_file(
        folder / "positions_2026-01-02.csv",
        header + 'Okafor Family Trust,92.33,US0000IRA009, usd ,VH-1001 ,75, ira\n"Adeyemi, F. and K.",10.80,GB0000GRB010,GBP,VH-1002,2000,GRB\n',
    )
    write_file(folder / "positions_2025-12-30.csv", header)
    write_file(folder / "positions_2026-01-05.csv.part", header)
    write_file(folder / "transactions_2026-01-05.csv", "account,ticker\n")
    write_file(folder / "positions_summary.json", "{}")

    result = s.call("latest_export", folder)
    expect.equal(Path(str(result)).name, "positions_2026-01-02.csv", what="the name of the latest export")
    expect.true(Path(str(result)).exists(), "The path returned for the latest export does not exist.")

    rows = positions_from(s, str(folder / "positions_2026-01-02.csv"), "read_positions(...)")
    expect.equal(len(rows), 2, what="the number of positions read")
    expect_position(
        rows[0], {"account": "VH-1001", "ticker": "IRA", "quantity": 75, "price": 92.33, "currency": "USD"}, "the first position"
    )
    expect_position(
        rows[1], {"account": "VH-1002", "ticker": "GRB", "quantity": 2000, "price": 10.80, "currency": "GBP"}, "the second position"
    )
    empty = positions_from(s, str(folder / "positions_2025-12-31.csv"), "read_positions(...)")
    expect.equal(empty, [], what="the positions read from an export with a header and no rows")

    expect.equal(s.call("value_by_currency", []), {}, what="the totals of an empty list of positions")
    totals = s.call("value_by_currency", rows)
    expect.is_type(totals, dict, what="value_by_currency(...)")
    expect.close(totals.get("USD"), 75 * 92.33, tol=1e-6, what="a currency total")
    expect.close(totals.get("GBP"), 21600.0, tol=1e-6, what="a currency total")
