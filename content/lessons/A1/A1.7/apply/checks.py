import csv
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

WEDNESDAY = "custodian/positions_2026-01-14.csv"
THURSDAY = "custodian/positions_2026-01-15.csv"
FIELDS = ["account", "ticker", "quantity", "price", "currency"]

STOP_OR_SKIP = (
    "A bad row is a fault in one position: record it and carry on. A header without a column you need is "
    "a fault in the whole file: every row would fail in the same way, or worse, be read wrongly. Check "
    "`reader.fieldnames` before the first row and raise, so that nobody is handed half a result."
)


def write_file(name, text):
    with open(name, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def load(s, path, what=None):
    """Call load_export and check the shape of what it returns."""
    what = what or f'load_export("{path}")'
    try:
        result = s.call("load_export", path)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{what}` should return two things, `(positions, rejected)`, but it returned {short(result)}.",
    )
    positions, rejected = result
    expect.is_type(positions, list, what=f"the first item returned by {what}")
    expect.is_type(rejected, list, what=f"the second item returned by {what}")
    for item in positions:
        expect.true(
            isinstance(item, dict) and sorted(item) == sorted(FIELDS),
            f"Each position should be a dict with exactly the keys {', '.join(FIELDS)}, but one of them is {short(item)}.",
        )
    for item in rejected:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 2 and isinstance(item[1], str),
            f"Each entry of `rejected` should be a `(row_number, reason)` tuple with the reason as text, "
            f"but one of them is {short(item)}.",
        )
    return positions, rejected


def expect_position(position, account, ticker, quantity, price, currency, what):
    expect.equal(position["account"], account, what=f'{what}["account"]')
    expect.equal(position["ticker"], ticker, what=f'{what}["ticker"]')
    expect.true(
        type(position["quantity"]) is int,
        f'`{what}["quantity"]` should be an int, but it is {short(position["quantity"])} '
        f'({type(position["quantity"]).__name__}).',
    )
    expect.equal(position["quantity"], quantity, what=f'{what}["quantity"]')
    expect.is_type(position["price"], float, what=f'{what}["price"]')
    expect.close(position["price"], price, what=f'{what}["price"]')
    expect.equal(position["currency"], currency, what=f'{what}["currency"]')


def read_back(path, what):
    """Read a CSV file the player's function should have written: (header, rows as lists)."""
    expect.true(Path(path).exists(), f"`{what}` did not create the file `{path}`.")
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    expect.true(len(rows) >= 1, f"After `{what}` the file `{path}` is empty: it should begin with a header line.")
    return rows[0], rows[1:]


CLEAN = [
    {"account": "VH-1001", "ticker": "ALD", "quantity": 400, "price": 67.85, "currency": "USD"},
    {"account": "VH-1002", "ticker": "BWS", "quantity": 1500, "price": 10.62, "currency": "GBP"},
    {"account": "VH-1003", "ticker": "QLN", "quantity": 150, "price": 113.9, "currency": "USD"},
]


@check(
    "load_export: the good rows come back cleaned, typed and read by column name",
    concept="py.csv_json",
    feedback="A row is accepted only when it passes all four rules, and Python enforces none of them "
    "for you: a price of `0.00` and a quantity of `-200` convert without any error. Each rule needs "
    "its own test and its own `raise`.",
)
def good_rows(s):
    what = f'load_export("{WEDNESDAY}")'
    positions, _ = load(s, WEDNESDAY)
    expect.equal([p["ticker"] for p in positions], ["ALD", "DNP", "BWS", "QLN"], what=f"the tickers accepted by {what}")
    expect_position(positions[0], "VH-1001", "ALD", 400, 67.85, "USD", "positions[0]")
    expect_position(positions[1], "VH-1001", "DNP", 250, 133.20, "ZAR", "positions[1]")


@check(
    "load_export: a quoted quantity of \"1,500\" is 1500 shares, and stray spaces and lower case are cleaned",
    category="edge",
    concept="py.string_methods",
    feedback="The quotes in the file keep `1,500` together as one value, which is why the `csv` module "
    "must do the splitting. The value still arrives as the text `1,500`, and `int()` refuses the comma: "
    "remove the separator first. Normalise before you validate: ` qln ` and `usd` are untidy, not wrong.",
)
def separators_and_spaces(s):
    positions, _ = load(s, WEDNESDAY)
    by_ticker = {p["ticker"]: p for p in positions}
    expect.true("BWS" in by_ticker, 'The row for BWS, with its quantity of "1,500", should be accepted.')
    expect_position(by_ticker["BWS"], "VH-1002", "BWS", 1500, 10.62, "GBP", "the BWS position")
    expect.true("QLN" in by_ticker, "The row whose ticker is typed ` qln ` should be accepted as QLN.")
    expect_position(by_ticker["QLN"], "VH-1003", "QLN", 150, 113.90, "USD", "the QLN position")


@check(
    "load_export: every bad row is recorded with its row number and the field at fault",
    concept="py.validation",
    feedback="Rows are counted from 1, as Dev would count them under the header. A row belongs in "
    "`rejected` when it breaks one of the four rules, whether or not Python objected to it, and every "
    "row of the file ends up in exactly one of the two lists.",
)
def bad_rows(s):
    what = f'load_export("{WEDNESDAY}")'
    positions, rejected = load(s, WEDNESDAY)
    expect.equal([item[0] for item in rejected], [4, 5, 7, 8, 9], what=f"the row numbers rejected by {what}")
    expect.equal(len(positions) + len(rejected), 9, what="len(positions) + len(rejected) for a file of nine rows")
    for (row_number, reason), field in zip(rejected, ["quantity", "price", "ticker", "currency", "quantity"]):
        expect.true(
            field in reason.lower(),
            f"The reason recorded for row {row_number} is {reason!r}. It should name the field at fault, `{field}`.",
        )


@check(
    "load_export: a header without a required column raises ValueError naming what is missing",
    concept="py.exceptions",
    feedback=STOP_OR_SKIP,
)
def renamed_columns(s):
    error = expect.raises(ValueError, s.fn("load_export"), THURSDAY, what=f'load_export("{THURSDAY}")')
    message = str(error)
    for column in ["quantity", "currency"]:
        expect.true(
            column in message,
            f'`load_export("{THURSDAY}")` raised ValueError with the message {message!r}. The header of that '
            f"file has neither `quantity` nor `currency`, and the message should name both.",
        )


@check(
    "load_export: a file that is not there raises FileNotFoundError",
    category="edge",
    concept="py.exceptions",
    feedback="`open` raises FileNotFoundError by itself, and that is the right outcome: let it travel. "
    "Catching it and returning empty lists would report 'the firm holds nothing' on a morning when the "
    "truth is 'the custodian sent nothing'.",
)
def no_such_file(s):
    expect.raises(
        FileNotFoundError,
        s.fn("load_export"),
        "custodian/positions_2026-01-16.csv",
        what='load_export("custodian/positions_2026-01-16.csv")',
    )


@check(
    "write_positions: a CSV file with the five columns in the stated order",
    concept="py.csv_json",
    feedback="`csv.DictWriter(handle, fieldnames=[...])` fixes the column order, `writeheader()` writes "
    "the header line once, before the loop, and `writerow(position)` writes one line per position.",
)
def clean_file(s):
    what = 'write_positions(positions, "check_clean.csv")'
    s.call("write_positions", CLEAN, "check_clean.csv")
    header, rows = read_back("check_clean.csv", what)
    expect.equal(header, FIELDS, what=f"the header line written by {what}")
    expect.equal(len(rows), 3, what=f"the number of rows written by {what}")
    expect.equal(rows[1][:2], ["VH-1002", "BWS"], what="the first two values of the second row")
    expect.equal(int(rows[1][2]), 1500, what="the quantity in the second row")
    expect.close(float(rows[1][3]), 10.62, what="the price in the second row")
    expect.equal(rows[1][4], "GBP", what="the currency in the second row")


@check(
    "write_rejects: a reason containing commas and quotation marks survives the round trip",
    category="edge",
    concept="py.csv_json",
    feedback="Joining values with commas by hand produces a file that breaks as soon as a value contains "
    "a comma or a quotation mark. `csv.DictWriter` (or `csv.writer`) adds the quoting that a CSV reader "
    "expects, so what you write is what is read back.",
)
def rejects_file(s):
    rejected = [
        (4, "quantity is not a whole number: 'n/a'"),
        (7, 'price is not a number: "12,5O", check with the custodian'),
    ]
    what = 'write_rejects(rejected, "check_rejects.csv")'
    s.call("write_rejects", rejected, "check_rejects.csv")
    header, rows = read_back("check_rejects.csv", what)
    expect.equal(header, ["row", "reason"], what=f"the header line written by {what}")
    expect.equal(len(rows), 2, what=f"the number of rows written by {what}")
    expect.equal(rows[0], ["4", "quantity is not a whole number: 'n/a'"], what="the first row read back")
    expect.equal(rows[1], ["7", 'price is not a number: "12,5O", check with the custodian'], what="the second row read back")


@check(
    "With nothing to write, both writers still produce a file with its header",
    category="edge",
    concept="py.files",
    feedback="A rejects file holding only a header says 'the load ran and refused nothing'. No file at "
    "all says nothing, and Dev cannot tell a clean morning from a load that never happened. Write the "
    "header before the loop, not inside it.",
)
def nothing_to_write(s):
    s.call("write_rejects", [], "check_no_rejects.csv")
    header, rows = read_back("check_no_rejects.csv", 'write_rejects([], "check_no_rejects.csv")')
    expect.equal(header, ["row", "reason"], what="the header line of an empty rejects file")
    expect.equal(rows, [], what="the rows of an empty rejects file")
    s.call("write_positions", [], "check_no_positions.csv")
    header, rows = read_back("check_no_positions.csv", 'write_positions([], "check_no_positions.csv")')
    expect.equal(header, FIELDS, what="the header line of an empty positions file")
    expect.equal(rows, [], what="the rows of an empty positions file")


@check(
    "The clean file you write loads again with the same positions and no rejects",
    concept="py.files",
    feedback="A file you write is somebody else's input tomorrow. If your own loader cannot read your "
    "own clean file back, look at what the writer put on the first line and how many times.",
)
def round_trip(s):
    positions, _ = load(s, WEDNESDAY)
    s.call("write_positions", positions, "check_round_trip.csv")
    again, rejected = load(s, "check_round_trip.csv", 'load_export on the file written by write_positions')
    expect.equal(rejected, [], what="the rows rejected when the clean file is loaded")
    expect.equal(len(again), len(positions), what="the number of positions in the clean file")
    for before, after in zip(positions, again):
        expect_position(
            after, before["account"], before["ticker"], before["quantity"], before["price"], before["currency"],
            f"the reloaded {before['ticker']} position",
        )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case loads exports the custodian has rearranged again: the columns in another "
    "order with new ones among them, a file with a header and no rows, a file in which every row is "
    "refused, a file with one required column missing, and a file with nothing in it at all. Rows are "
    "numbered from 1 whether or not they are accepted; a quantity such as 12.5 is not a whole number of "
    "shares; a header with no rows gives two empty lists; and a file with no header is missing every "
    "column, which is a ValueError like any other missing column.",
)
def rearranged_again(s):
    header = "quantity,settled,currency,account,ticker,price\n"
    write_file("hidden_moved.csv", header + '"12,000",yes, zar ,VH-2001 ,dvr,73.61\n250,no,GBP,VH-2002,GRB," 10.80 "\n')
    positions, rejected = load(s, "hidden_moved.csv", "load_export(...)")
    expect.equal(rejected, [], what="the rejected rows")
    expect.equal(len(positions), 2, what="the number of positions")
    expect_position(positions[0], "VH-2001", "DVR", 12000, 73.61, "ZAR", "the first position")
    expect_position(positions[1], "VH-2002", "GRB", 250, 10.80, "GBP", "the second position")

    write_file("hidden_header_only.csv", header)
    positions, rejected = load(s, "hidden_header_only.csv", "load_export(...)")
    expect.equal(positions, [], what="the positions of a file with a header and no rows")
    expect.equal(rejected, [], what="the rejects of a file with a header and no rows")

    write_file(
        "hidden_all_bad.csv",
        "account,ticker,quantity,price,currency\n"
        "VH-2001,IRA,12.5,92.33,USD\nVH-2001,KSC,40,-164.90,USD\nVH-2002, ,10,5.00,GBP\nVH-2002,MSG,0,342.41,ZAR\nVH-2003,FEL,75,83.91,usd \nVH-2003,AMM,90,197.92,BWP\n",
    )
    positions, rejected = load(s, "hidden_all_bad.csv", "load_export(...)")
    expect.equal([p["ticker"] for p in positions], ["FEL"], what="the accepted tickers")
    expect.equal([item[0] for item in rejected], [1, 2, 3, 4, 6], what="the rejected row numbers")

    write_file("hidden_no_price.csv", "account,ticker,quantity,currency\nVH-2001,IRA,75,USD\n")
    error = expect.raises(ValueError, s.fn("load_export"), "hidden_no_price.csv", what="load_export(...)")
    expect.true("price" in str(error), "The ValueError for a missing column should name the column.")
    write_file("hidden_nothing.csv", "")
    expect.raises(ValueError, s.fn("load_export"), "hidden_nothing.csv", what="load_export(...)")
