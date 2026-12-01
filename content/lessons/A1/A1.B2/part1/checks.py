import importlib
import json
from pathlib import Path

from qcheck import CheckFailed, check, expect

HEADER = "account,ticker,quantity,price,currency,market_value"
GOOD = [
    "VH-1001,ALD,1200,66.43,USD,79716.00",
    "VH-1003,RVD,6000,22.67,EUR,136020.00",
    "VH-1005,STC,9000,10.82,GBP,97380.00",
]
FIELDS = HEADER.split(",")

WHOLE_FILE = (
    "Some faults belong to one row and some to the whole file. A header that has changed, a row with "
    "the wrong number of fields, or a trailer that does not match means the file itself cannot be "
    "trusted: raise ValueError and load nothing. A partial load is worse than no load."
)
CSV_MODULE = (
    "A field in a CSV file may be wrapped in quotes so that it can contain a comma, as in \"12,000\". "
    "Splitting lines on commas breaks such a field in two; the `csv` module reads it correctly. Keep "
    "every field as the text that arrived: cleaning is part 2's job."
)


def export(name, lines):
    Path(name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return name


def rates_file(name, content):
    Path(name).write_text(json.dumps(content), encoding="utf-8")
    return name


def rows_of(s, path, label=None):
    label = label or f'read_positions("{path}")'
    rows = s.call("read_positions", path)
    if rows is None:
        raise CheckFailed(f"`{label}` returned None. It must return the list of rows.")
    expect.is_type(rows, list, what=label)
    for row in rows:
        expect.is_type(row, dict, what=f"each row of {label}")
        missing = [key for key in ["line", *FIELDS] if key not in row]
        expect.true(not missing, f"A row from `{label}` is missing these keys: {missing}.")
    return rows


@check("The real export reads to 47 rows of raw text", concept="py.csv_json", feedback=CSV_MODULE)
def real_export(s):
    rows = rows_of(s, "positions.csv")
    expect.equal(len(rows), 47, what='len(read_positions("positions.csv"))')
    expect.equal(
        rows[0],
        {
            "line": 2,
            "account": "VH-1001",
            "ticker": "ALD",
            "quantity": "12,000",
            "price": "66.43",
            "currency": "USD",
            "market_value": "797,160.00",
        },
        what='read_positions("positions.csv")[0]',
    )
    expect.equal(rows[8]["ticker"], " slp ", what="the ticker of the ninth row (line 10), exactly as it arrived")
    expect.equal(rows[8]["currency"], " eur", what="the currency of the ninth row (line 10), exactly as it arrived")
    expect.equal(rows[39]["price"], "", what="the empty price of the fortieth row (ARDM, line 42)")
    expect.equal(rows[20]["market_value"], "#N/A", what="the market value of the twenty-first row (BRE, line 22)")


@check(
    "Rows carry their line number in the file; an empty line is not a row",
    category="edge",
    concept="py.files",
    feedback="Number lines as they stand in the file: the header is line 1, and an empty line still "
    "counts as a line even though it is not a row. A csv reader knows the number of the line it has "
    "just read.",
)
def line_numbers(s):
    rows = rows_of(s, "positions.csv")
    numbers = [row["line"] for row in rows]
    expect.equal(numbers[:3], [2, 3, 4], what="the line numbers of the first three rows")
    expect.equal(numbers[21:23], [23, 25], what="the line numbers either side of the empty line 24")
    expect.equal(numbers[-1], 49, what="the line number of the last row")
    for row in rows:
        expect.true(
            str(row["account"]).strip() != "TRAILER",
            "The trailer line came back as a row. It is the custodian's count, not a position.",
        )


@check("A header whose columns have moved or changed stops the load", concept="py.validation", feedback=WHOLE_FILE)
def header_checked(s):
    moved = export("moved.csv", ["account,ticker,price,quantity,currency,market_value", *GOOD, "TRAILER,3"])
    expect.raises(ValueError, s.fn("read_positions"), moved)
    renamed = export("renamed.csv", ["account,ticker,quantity,price,currency,value", *GOOD, "TRAILER,3"])
    expect.raises(ValueError, s.fn("read_positions"), renamed)


@check(
    "A trailer that disagrees with the number of rows stops the load",
    concept="py.validation",
    feedback="The trailer is the custodian's own count of the rows it sent. If the file holds a "
    "different number, part of it is missing or repeated, and you cannot know which part. Raise "
    "ValueError and load nothing: a partial load is worse than no load.",
)
def trailer_count(s):
    short = export("short.csv", [HEADER, *GOOD, "TRAILER,47"])
    expect.raises(ValueError, s.fn("read_positions"), short)
    exact = export("exact.csv", [HEADER, *GOOD, "TRAILER,3"])
    rows = rows_of(s, exact)
    expect.equal(len(rows), 3, what='len(read_positions("exact.csv"))')


@check(
    "A file that is not there raises FileNotFoundError",
    category="edge",
    concept="py.exceptions",
    feedback="A missing input is not an empty input. Do not catch FileNotFoundError and return "
    "nothing: let it reach whoever started the load.",
)
def missing_file(s):
    expect.raises(FileNotFoundError, s.fn("read_positions"), "positions_20261128.csv")
    expect.raises(FileNotFoundError, s.fn("load_fx_rates"), "fx_rates_20261128.json")


@check("load_fx_rates reads the vendor file into a dict of floats", concept="py.csv_json")
def fx_real(s):
    rates = s.call("load_fx_rates", "fx_rates.json")
    expect.equal(rates, {"USD": 1.0, "GBP": 1.271, "EUR": 1.084, "ZAR": 0.0552}, what='load_fx_rates("fx_rates.json")')
    for currency, rate in rates.items():
        expect.is_type(rate, float, what=f'load_fx_rates("fx_rates.json")["{currency}"]')


@check(
    "A rate that is not a positive number stops the load and names the currency",
    concept="py.validation",
    feedback="Every position in that currency would be valued with the bad rate, so this is a fault "
    "in the file, not in a row. Raise ValueError and put the currency code in the message.",
)
def fx_bad_rate(s):
    for label, value in [("0", 0), ('"n/a"', "n/a"), ("null", None)]:
        path = rates_file("bad_rates.json", {"base": "USD", "rates": {"USD": 1.0, "ZAR": value, "GBP": 1.271}})
        error = expect.raises(ValueError, s.fn("load_fx_rates"), path)
        expect.true(
            "ZAR" in str(error),
            f"With a ZAR rate of {label}, the ValueError should name the currency. Its message was: {str(error)!r}",
        )


@check(
    "load_securities maps every ticker in the universe to its listing currency, using vh.universe",
    concept="py.modules",
    feedback="The firm already has one reader for the universe export, in the package: "
    "`from vh.universe import load_universe`. Call it and build the lookup from the records it returns. "
    "A second copy of the parser is a second place for the two to disagree.",
)
def securities_lookup(s):
    module = importlib.import_module("vh.universe")
    original = module.load_universe
    aliases = [key for key, value in s.ns.items() if value is original]
    calls = []

    def counting(path):
        calls.append(path)
        return original(path)

    module.load_universe = counting
    for key in aliases:
        s.ns[key] = counting
    try:
        securities = s.call("load_securities", "universe.csv")
    finally:
        module.load_universe = original
        for key in aliases:
            s.ns[key] = original
    expect.is_type(securities, dict, what='load_securities("universe.csv")')
    expect.equal(len(securities), 60, what='len(load_securities("universe.csv"))')
    for ticker, currency in [("ALD", "USD"), ("BWS", "GBP"), ("CFA", "GBP"), ("JNF", "USD"), ("SRR", "ZAR"), ("HXR", "EUR")]:
        expect.true(ticker in securities, f"`load_securities(\"universe.csv\")` has no entry for {ticker}.")
        expect.equal(securities[ticker], currency, what=f'load_securities("universe.csv")["{ticker}"]')
    expect.true(len(calls) >= 1, "`load_securities` did not call `load_universe` from `vh.universe`.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case damages the export in the ways a failed transfer does: the trailer is "
    "missing, its count is not a whole number, or a row has one field too few or too many. Each must "
    "raise ValueError. Other hidden files are sound and must load: a header written in capitals with "
    "stray spaces, an export with no positions at all (a trailer of 0), and a path given as a "
    "`pathlib.Path`.",
)
def read_hidden(s):
    function = s.fn("read_positions")
    expect.raises(ValueError, function, export("no_trailer.csv", [HEADER, *GOOD]))
    expect.raises(ValueError, function, export("bad_count.csv", [HEADER, *GOOD, "TRAILER,three"]))
    expect.raises(ValueError, function, export("few.csv", [HEADER, GOOD[0], "VH-1003,RVD,6000,22.67,EUR", GOOD[2], "TRAILER,3"]))
    expect.raises(ValueError, function, export("many.csv", [HEADER, GOOD[0], "VH-1003,RVD,6,000,22.67,EUR,136020.00", "TRAILER,2"]))
    expect.raises(ValueError, function, export("empty.csv", []))
    capitals = export("capitals.csv", [" Account,TICKER,Quantity , price,Currency,MARKET_VALUE", *GOOD, "", "TRAILER,3"])
    rows = rows_of(s, capitals, "read_positions(path)")
    expect.equal([row["line"] for row in rows], [2, 3, 4], what="line numbers")
    expect.equal(rows[1]["ticker"], "RVD", what="ticker")
    nothing = export("nothing.csv", [HEADER, "TRAILER,0"])
    expect.equal(rows_of(s, nothing, "read_positions(path)"), [], what="rows")
    rows = rows_of(s, Path("positions.csv"), "read_positions(path)")
    expect.equal(len(rows), 47, what="rows")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.csv_json",
    feedback="A hidden case varies the vendor file. Rates quoted against a base other than USD, a file "
    "with no `rates`, and a rate that is negative must each raise ValueError; so does a file that is "
    "not valid JSON, which the `json` module already reports as a ValueError. A rate written as text "
    "that is a number (\"1.271\") is acceptable and must come back as a float, and currency codes come "
    "back in upper case without stray spaces.",
)
def fx_hidden(s):
    function = s.fn("load_fx_rates")
    expect.raises(ValueError, function, rates_file("eur_base.json", {"base": "EUR", "rates": {"USD": 0.92}}))
    expect.raises(ValueError, function, rates_file("no_base.json", {"rates": {"USD": 1.0}}))
    expect.raises(ValueError, function, rates_file("no_rates.json", {"base": "USD", "as_of": "2026-11-27"}))
    expect.raises(ValueError, function, rates_file("negative.json", {"base": "USD", "rates": {"USD": 1.0, "EUR": -1.084}}))
    Path("broken.json").write_text('{"base": "USD", "rates": {"USD": 1.0,', encoding="utf-8")
    expect.raises(ValueError, function, "broken.json")
    path = rates_file("text_rates.json", {"base": "USD", "rates": {"usd": 1, " gbp ": "1.271", "EUR": 1.084}})
    rates = s.call("load_fx_rates", path)
    expect.equal(rates, {"USD": 1.0, "GBP": 1.271, "EUR": 1.084}, what="rates")
    for rate in rates.values():
        expect.is_type(rate, float, what="rate")
    rates = s.call("load_fx_rates", Path("fx_rates.json"))
    expect.equal(len(rates), 4, what="rates")
