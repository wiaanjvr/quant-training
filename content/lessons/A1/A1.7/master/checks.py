import json
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

LOCKHART = "lockhart_2026-01-30.csv"
TIDEWATER = "tidewater_2026-01-30.json"
KEYS = ["account", "currency", "price", "quantity", "source", "ticker"]

BOM = (
    "If the failure mentions `account`, or a column that is plainly in the file, look at the very first "
    "characters of Lockhart's export. A byte-order mark is glued to the front of the first column "
    "heading, so the heading is not the text `account`. `encoding=\"utf-8-sig\"` removes the mark and "
    "reads ordinary UTF-8 as well."
)


def write_file(path, text, encoding="utf-8"):
    with open(path, "w", encoding=encoding, newline="") as handle:
        handle.write(text)


def run(s, folder, output, what=None):
    """Call consolidate, describing the call as the player would type it, and check the shape of the result."""
    what = what or f'consolidate("{folder}", "{output}")'
    try:
        result = s.call("consolidate", folder, output)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.is_type(result, dict, what=what)
    for key in ["files", "accepted", "rejected"]:
        expect.true(key in result, f'`{what}` should return a dict with the key "{key}"; its keys are {short(sorted(result))}.')
    expect.is_type(result["files"], list, what=f'{what}["files"]')
    expect.is_type(result["rejected"], list, what=f'{what}["rejected"]')
    for item in result["rejected"]:
        expect.true(
            isinstance(item, (tuple, list)) and len(item) == 3 and isinstance(item[2], str),
            f'Each entry of `{what}["rejected"]` should be a `(file name, row, reason)` tuple with the '
            f"reason as text, but one of them is {short(item)}.",
        )
    return result


def book(path, what):
    """Load the JSON book the player's function should have written."""
    expect.true(Path(path).exists(), f"`{what}` did not write the file `{path}`.")
    text = Path(path).read_text(encoding="utf-8")
    try:
        positions = json.loads(text)
    except json.JSONDecodeError as error:
        raise CheckFailed(
            f"After `{what}`, the file `{path}` is not valid JSON ({error.msg}). It begins: {short(text[:70])}"
        ) from None
    expect.is_type(positions, list, what=f"the contents of {path}")
    for item in positions:
        expect.true(
            isinstance(item, dict) and sorted(item) == KEYS,
            f"Each position in `{path}` should be a dict with exactly the keys source, account, ticker, "
            f"quantity, price and currency, but one of them is {short(item)}.",
        )
    return positions


def refused(s, exception, folder, output, what):
    """consolidate must raise, and must not have written or changed the output file."""
    before = Path(output).read_bytes() if Path(output).exists() else None
    error = expect.raises(exception, s.fn("consolidate"), folder, output, what=what)
    after = Path(output).read_bytes() if Path(output).exists() else None
    expect.true(
        after == before,
        f"`{what}` raised, as it should, but by then it had already written to the output file. Read and "
        "check every file first, and open the output only when nothing can stop the run.",
    )
    return str(error)


@check(
    "consolidate reads both custodians' files, in name order, and nothing else",
    concept="py.pathlib",
    feedback=BOM,
)
def files_read(s):
    what = 'consolidate("month_end", "check_files.json")'
    result = run(s, "month_end", "check_files.json")
    expect.equal(result["files"], [LOCKHART, TIDEWATER], what=f'{what}["files"]')


@check(
    "consolidate writes one JSON list holding the usable positions from both files",
    concept="py.csv_json",
    feedback="The book is a single JSON list: Lockhart's usable rows first, then Tidewater's, each as a "
    "dict with the six keys, written with one `json.dump`. A position that breaks any of the three rules "
    "belongs in `rejected` and not in the book.",
)
def book_written(s):
    what = 'consolidate("month_end", "check_book.json")'
    result = run(s, "month_end", "check_book.json")
    positions = book("check_book.json", what)
    expect.equal(len(positions), 9, what="the number of positions in check_book.json")
    expect.equal(result["accepted"], 9, what=f'{what}["accepted"]')
    expect.equal(
        positions[0],
        {"source": LOCKHART, "account": "VH-1001", "ticker": "ALD", "quantity": 400, "price": 68.4, "currency": "USD"},
        what="the first position in check_book.json",
    )
    expect.equal(
        positions[5],
        {"source": TIDEWATER, "account": "VH-2001", "ticker": "IRA", "quantity": 75, "price": 93.1, "currency": "USD"},
        what="the sixth position in check_book.json",
    )
    expect.equal(
        [item["ticker"] for item in positions],
        ["ALD", "DNP", "BWS", "CSM", "QLN", "IRA", "KSC", "LKD", "DVR"],
        what="the tickers in check_book.json, in order",
    )


@check(
    "In the book, every quantity is an integer and every price a float, whichever file it came from",
    category="edge",
    concept="py.csv_json",
    feedback="JSON keeps the types it is given. Lockhart's values arrive as text, and if they are written "
    "out unconverted the book says `\"400\"` where it should say `400`: half the book would be text and "
    "half numbers. Convert at the boundary, then clean the text fields (` qln `, `usd`) the same way "
    "for both custodians.",
)
def types_in_the_book(s):
    what = 'consolidate("month_end", "check_types.json")'
    run(s, "month_end", "check_types.json")
    for item in book("check_types.json", what):
        label = f'the {item["ticker"]} position from {item["source"]}'
        expect.true(
            type(item["quantity"]) is int,
            f"The quantity of {label} should be an integer, but the book holds {short(item['quantity'])} "
            f"({type(item['quantity']).__name__}).",
        )
        expect.is_type(item["price"], float, what=f"the price of {label}")
        expect.true(
            item["ticker"] == item["ticker"].strip().upper() and item["currency"] == item["currency"].strip().upper(),
            f"The ticker and currency of {label} should be stripped and in upper case, but the book holds "
            f"{short(item['ticker'])} and {short(item['currency'])}.",
        )


@check(
    "consolidate: each unusable position is listed with its file, its row and the field at fault",
    concept="py.validation",
    feedback="Three rules decide whether a position is usable: quantity, price and currency. Each "
    "failure is recorded as `(file name, row, reason)`, with the rows of every file counted from 1 "
    "again, so that the entry points at a line the custodian can find in the file they sent.",
)
def rejects(s):
    what = 'consolidate("month_end", "check_rejects.json")'
    result = run(s, "month_end", "check_rejects.json")
    expect.equal(
        [(item[0], item[1]) for item in result["rejected"]],
        [(LOCKHART, 4), (LOCKHART, 7), (TIDEWATER, 4), (TIDEWATER, 6)],
        what=f"the (file name, row) of each entry in {what}[\"rejected\"]",
    )
    for item, field in zip(result["rejected"], ["price", "quantity", "quantity", "currency"]):
        expect.true(
            field in item[2].lower(),
            f"The reason recorded for row {item[1]} of {item[0]} is {item[2]!r}. It should name the field "
            f"at fault, `{field}`.",
        )
    expect.equal(result["accepted"] + len(result["rejected"]), 13, what="accepted plus rejected, for 13 positions delivered")


@check(
    "A CSV file without a required column stops the run: ValueError naming the file, and no book",
    concept="py.exceptions",
    feedback="This is a fault in the delivery, not in a row. Skipping the file, or rejecting its rows one "
    "by one, would leave a well-formed book with one custodian's clients missing from it. Check the "
    "header before reading rows, raise with the file's name and the missing column, and open the output "
    "only after every file has been read.",
)
def renamed_column(s):
    what = 'consolidate("renamed_column", "check_refused.json")'
    message = refused(s, ValueError, "renamed_column", "check_refused.json", what)
    expect.true(
        "lockhart_2026-02-27.csv" in message and "quantity" in message,
        f"`{what}` raised ValueError with the message {message!r}. The message should name the file, "
        "lockhart_2026-02-27.csv, and the column it lacks, quantity.",
    )


@check(
    "A delivery with no export in it raises FileNotFoundError",
    category="edge",
    concept="py.pathlib",
    feedback="A folder holding only a cover note is a delivery that has not arrived. An empty book would "
    "say that the firm's clients hold nothing. Test whether any `.csv` or `.json` path was found before "
    "doing anything else.",
)
def empty_delivery(s):
    refused(s, FileNotFoundError, "empty_delivery", "check_empty.json", 'consolidate("empty_delivery", "check_empty.json")')


@check(
    "Running consolidate twice leaves one complete book, not two",
    category="edge",
    concept="py.files",
    feedback="A month-end job is run again whenever something upstream is corrected, and the second run "
    "must replace the first. Mode `\"w\"` starts the file afresh; mode `\"a\"` would add a second list "
    "after the first, which is not valid JSON and counts every holding twice.",
)
def run_twice(s):
    what = 'a second consolidate("month_end", "check_twice.json")'
    run(s, "month_end", "check_twice.json")
    result = run(s, "month_end", "check_twice.json")
    positions = book("check_twice.json", what)
    expect.equal(len(positions), 9, what=f"the number of positions in the book after {what}")
    expect.equal(result["accepted"], 9, what='the "accepted" count of the second run')


@check(
    "The custodians' files are exactly as they were delivered",
    category="quality",
    concept="py.files",
    feedback="Open the exports for reading only. The raw files are the record of what the custodians "
    "sent; everything you produce goes into the output file.",
)
def evidence_untouched(s):
    paths = sorted(Path("month_end").glob("*"))
    before = {path.name: path.read_bytes() for path in paths}
    run(s, "month_end", "check_evidence.json")
    after = {path.name: path.read_bytes() for path in sorted(Path("month_end").glob("*"))}
    expect.equal(sorted(after), sorted(before), what="the files in month_end after consolidate has run")
    for name in before:
        expect.true(after[name] == before[name], f"`{name}` was changed by `consolidate`. The delivery is evidence.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.exceptions",
    feedback="A hidden case delivers a good CSV file followed by a JSON file that has no \"positions\" "
    "key, into a folder where an earlier book already exists. The run must stop with a ValueError naming "
    "the JSON file, and the earlier book must be exactly as it was: nothing may be written, or emptied, "
    "until every file has been read. Another hidden delivery contains only Tidewater's file, beside a "
    "text file of notes: that is an ordinary delivery and must load.",
)
def half_a_delivery(s):
    folder = Path("hidden_march")
    folder.mkdir(exist_ok=True)
    write_file(
        folder / "lockhart_2026-03-31.csv",
        "account,ticker,quantity,price,currency\nVH-1001,ALD,400,70.05,USD\n",
        encoding="utf-8-sig",
    )
    write_file(folder / "tidewater_2026-03-31.json", '{"custodian": "Tidewater Trust", "holdings": [{"account": "VH-2001"}]}')
    write_file("hidden_march_book.json", '[{"earlier": "book"}]')
    message = refused(s, ValueError, "hidden_march", "hidden_march_book.json", "consolidate(...)")
    expect.true("tidewater_2026-03-31.json" in message, "The ValueError should name the file whose structure is wrong.")

    only_json = Path("hidden_json_only")
    only_json.mkdir(exist_ok=True)
    write_file(
        only_json / "tidewater_2026-03-31.json",
        '{"positions": [{"account": " VH-2001", "ticker": "ira ", "quantity": 75, "price": 94.5, "currency": "usd"}]}',
    )
    write_file(only_json / "notes.txt", "account,ticker\n")
    result = run(s, "hidden_json_only", "hidden_json_only_book.json", "consolidate(...)")
    expect.equal(result["files"], ["tidewater_2026-03-31.json"], what="the files read")
    expect.equal(
        book("hidden_json_only_book.json", "consolidate(...)"),
        [{"source": "tidewater_2026-03-31.json", "account": "VH-2001", "ticker": "IRA", "quantity": 75, "price": 94.5, "currency": "USD"}],
        what="the book",
    )



@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case rearranges Lockhart's columns, puts commas inside quoted client names, and "
    "sends awkward values from both custodians: a fractional quantity that arrives from Tidewater as a "
    "number, a price of zero as a number, quantities and prices that are not numbers at all in the CSV. "
    "A number that is already a number can still break a rule, and `int()` does not complain about a "
    "fraction, it discards it. Rows are numbered from 1 within each file, a file with no positions is "
    "still a file that was read, and when nothing is usable the book is an empty list.",
)
def awkward_deliveries(s):
    folder = Path("hidden_april")
    folder.mkdir(exist_ok=True)
    write_file(
        folder / "lockhart_2026-04-30.csv",
        "price,client,currency,settled,quantity,ticker,account\n"
        '70.50,"Adeyemi, F. and K.", gbp ,yes,1500, bws,VH-1002 \n'
        '10.80,"Adeyemi, F. and K.",GBP,yes,12.5,GRB,VH-1002\n'
        "n/a,Okafor Family Trust,USD,yes,400,ALD,VH-1001\n"
        "133.00,Okafor Family Trust,ZAR,no,many,DNP,VH-1001\n"
        "18.40,Okafor Family Trust,EUR,yes,900,CSM,VH-1001\n",
        encoding="utf-8-sig",
    )
    write_file(
        folder / "tidewater_2026-04-30.json",
        json.dumps(
            {
                "as_of": "2026-04-30",
                "positions": [
                    {"account": "VH-2001", "ticker": "IRA", "quantity": 12.5, "price": 95.0, "currency": "USD"},
                    {"account": "VH-2001", "ticker": "KSC", "quantity": 40, "price": 0, "currency": "USD"},
                    {"account": "VH-2002", "ticker": "LKD", "quantity": 220, "price": 76.5, "currency": "USD"},
                ],
            }
        ),
    )
    write_file(folder / "zennor_2026-04-30.json", '{"positions": []}')
    result = run(s, "hidden_april", "hidden_april_book.json", "consolidate(...)")
    expect.equal(
        result["files"],
        ["lockhart_2026-04-30.csv", "tidewater_2026-04-30.json", "zennor_2026-04-30.json"],
        what="the files read",
    )
    expect.equal(
        [(item[0], item[1]) for item in result["rejected"]],
        [
            ("lockhart_2026-04-30.csv", 2),
            ("lockhart_2026-04-30.csv", 3),
            ("lockhart_2026-04-30.csv", 4),
            ("tidewater_2026-04-30.json", 1),
            ("tidewater_2026-04-30.json", 2),
        ],
        what="the (file name, row) of each rejected position",
    )
    positions = book("hidden_april_book.json", "consolidate(...)")
    expect.equal(
        [(item["account"], item["ticker"], item["quantity"], item["currency"]) for item in positions],
        [("VH-1002", "BWS", 1500, "GBP"), ("VH-1001", "CSM", 900, "EUR"), ("VH-2002", "LKD", 220, "USD")],
        what="the positions in the book",
    )
    for item in positions:
        expect.true(type(item["quantity"]) is int, "Every quantity in the book should be an integer.")
        expect.is_type(item["price"], float, what="a price in the book")

    nothing = Path("hidden_nothing_usable")
    nothing.mkdir(exist_ok=True)
    write_file(
        nothing / "lockhart_2026-05-29.csv",
        "account,ticker,quantity,price,currency\nVH-1001,ALD,0,70.05,USD\n",
        encoding="utf-8-sig",
    )
    result = run(s, "hidden_nothing_usable", "hidden_nothing_book.json", "consolidate(...)")
    expect.equal(result["accepted"], 0, what="the number of positions accepted")
    expect.equal(book("hidden_nothing_book.json", "consolidate(...)"), [], what="the book")
