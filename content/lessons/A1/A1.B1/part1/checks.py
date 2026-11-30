from qcheck import check, expect

HEADER = "ticker,name,sector,currency,price,market_cap_m,eps,pe,pb,roe,dividend_yield,debt_to_equity,one_year_return"
ALD = "ALD,Aldermoor Systems,Technology,USD,66.43,4392.4,3.70,18.0,2.40,0.1338,0.0000,0.39,0.0116"
HLD = "HLD,Halcyon Data,Technology,EUR,46.14,4419.9,-1.92,n/a,4.16,-0.1735,0.0000,0.46,0.1844"
NGB = "NGB,Northgate Brewing,Consumer Staples,USD,202.85,8432.8,16.00,12.7,1.03,0.0815,0.0545,0.49,-0.1290"
DVR = "DVR,Dovedale Rail,Industrials,ZAR,73.61,509.6,4.55,16.2,2.46,0.1524,0.0265,0.45,0.4343"

KEYS = HEADER.split(",")
NUMERIC = ["price", "market_cap_m", "eps", "pb", "roe", "dividend_yield", "debt_to_equity", "one_year_return"]

NORMALISE = (
    "Clean every field before you use it: remove surrounding spaces, and put the ticker in upper case. "
    "Two spellings of one ticker are still one company."
)


def record_of(s, line):
    record = s.call("parse_line", line)
    expect.is_type(record, dict, what="parse_line(line)")
    return record


def tickers(records):
    expect.is_type(records, list, what="parse_universe(lines)")
    for record in records:
        expect.is_type(record, dict, what="each item of parse_universe(lines)")
        expect.true("ticker" in record, "Every record needs a 'ticker' key.")
    return [record["ticker"] for record in records]


@check("parse_line returns a dict with exactly the thirteen keys", concept="py.dicts")
def line_keys(s):
    record = record_of(s, ALD)
    missing = [key for key in KEYS if key not in record]
    extra = [key for key in record if key not in KEYS]
    expect.true(not missing, f"The record from `parse_line` is missing these keys: {missing}.")
    expect.true(not extra, f"The record from `parse_line` has keys the specification does not list: {extra}.")


@check(
    "Text fields are clean; the ticker is in upper case",
    concept="py.string_methods",
    feedback=NORMALISE,
)
def line_text(s):
    record = record_of(s, " ald ,Aldermoor Systems,Technology,USD,66.43,4392.4,3.70,18.0,2.40,0.1338,0.0000,0.39,0.0116")
    expect.equal(record["ticker"], "ALD", what='parse_line(line)["ticker"]')
    expect.equal(record["name"], "Aldermoor Systems", what='parse_line(line)["name"]')
    expect.equal(record["sector"], "Technology", what='parse_line(line)["sector"]')
    expect.equal(record["currency"], "USD", what='parse_line(line)["currency"]')


@check(
    "Numeric fields are floats with the right values",
    concept="py.strings",
    feedback="Text that looks like a number is still text: '66.43' cannot be compared or added until it "
    "has been converted. Every numeric field must come back as a float.",
)
def line_numbers(s):
    record = record_of(s, NGB)
    expected = {
        "price": 202.85,
        "market_cap_m": 8432.8,
        "eps": 16.0,
        "pb": 1.03,
        "roe": 0.0815,
        "dividend_yield": 0.0545,
        "debt_to_equity": 0.49,
        "one_year_return": -0.129,
    }
    for key in NUMERIC:
        expect.is_type(record[key], float, what=f'parse_line(line)["{key}"]')
        expect.close(record[key], expected[key], what=f'parse_line(line)["{key}"]')
    expect.is_type(record["pe"], float, what='parse_line(line)["pe"]')
    expect.close(record["pe"], 12.7, what='parse_line(line)["pe"]')


@check(
    "An undefined P/E becomes None",
    category="edge",
    concept="py.conditionals",
    feedback="A loss-making company has no P/E. Store None: not 0.0 (which would make it look like the "
    "cheapest share in the universe) and not the text 'n/a' (which cannot be compared with a number).",
)
def line_missing_pe(s):
    record = record_of(s, HLD)
    expect.true(
        record["pe"] is None,
        f'`parse_line(line)["pe"]` should be None when the export says n/a, but it is {record["pe"]!r}.',
    )
    expect.close(record["eps"], -1.92, what='parse_line(line)["eps"]')
    expect.close(record["roe"], -0.1735, what='parse_line(line)["roe"]')


@check("parse_universe skips the header and blank lines", concept="py.loops")
def universe_header_and_blanks(s):
    records = s.call("parse_universe", [HEADER, ALD, "", NGB, "", DVR])
    expect.equal(tickers(records), ["ALD", "NGB", "DVR"], what="tickers of parse_universe(lines)")


@check(
    "A company that appears twice is kept once, where it first appeared",
    concept="py.sets",
    feedback="Keep the first record for each ticker and ignore later ones, without disturbing the order "
    "of the rest.",
)
def universe_duplicates(s):
    records = s.call("parse_universe", [HEADER, NGB, ALD, DVR, ALD, HLD, NGB])
    expect.equal(tickers(records), ["NGB", "ALD", "DVR", "HLD"], what="tickers of parse_universe(lines)")


@check("An export with only a header contains no companies", category="edge", concept="py.lists")
def universe_header_only(s):
    s.expect_call("parse_universe", [HEADER], returns=[])


@check(
    "The real export parses to 60 clean companies",
    concept="py.string_methods",
    feedback=NORMALISE,
)
def universe_real_export(s):
    real = open("universe.csv").read().splitlines()
    records = s.call("parse_universe", real)
    found = tickers(records)
    expect.equal(len(found), 60, what="len(parse_universe(lines))")
    expect.true(len(set(found)) == 60, "The parsed universe contains the same ticker more than once.")
    untidy = [t for t in found if t != t.strip().upper()]
    expect.true(not untidy, f"These tickers are not clean: {untidy}.")
    undefined = sorted(r["ticker"] for r in records if r["pe"] is None)
    expect.equal(undefined, ["ELB", "HLD", "HXR", "LDR", "SBT", "TRS"], what="tickers with an undefined P/E")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.string_methods",
    feedback="A hidden case has stray spaces around fields other than the ticker, including numeric ones, "
    "and writes n/a in a different capitalisation. Clean every field the same way before deciding what "
    "it is.",
)
def messy_fields(s):
    record = record_of(s, "  hxr,  Helix Renewables ,Energy , EUR, 68.92 ,1603.3 ,-24.86, N/A ,0.64, -0.2292,0.0000,0.66 ,-0.7504  ")
    expect.equal(record["ticker"], "HXR", what='parse_line(line)["ticker"]')
    expect.equal(record["name"], "Helix Renewables", what='parse_line(line)["name"]')
    expect.equal(record["sector"], "Energy", what='parse_line(line)["sector"]')
    expect.equal(record["currency"], "EUR", what='parse_line(line)["currency"]')
    expect.true(record["pe"] is None, "An undefined P/E should be None.")
    expect.close(record["price"], 68.92, what='parse_line(line)["price"]')
    expect.close(record["one_year_return"], -0.7504, what='parse_line(line)["one_year_return"]')
    other = record_of(s, "sbt,Sable Therapeutics,Healthcare,EUR,61.26,81437.4,-0.91,n/A,4.31,-0.0643,0.0000,0.45,-0.1886")
    expect.true(other["pe"] is None, "An undefined P/E should be None.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.sets",
    feedback="A hidden case repeats a company with its ticker spelled differently (spaces, lower case), "
    "and includes lines that contain only spaces. Decide whether two records are the same company after "
    "cleaning, not before; and a line of spaces is still a blank line.",
)
def messy_universe(s):
    lines = [HEADER, "   ", ALD, " ald ,Aldermoor Systems,Technology,USD,66.43,4392.4,3.70,18.0,2.40,0.1338,0.0000,0.39,0.0116", "", "\t", "dvr ,Dovedale Rail,Industrials,ZAR,73.61,509.6,4.55,16.2,2.46,0.1524,0.0265,0.45,0.4343", DVR, HLD]
    records = s.call("parse_universe", lines)
    expect.equal(tickers(records), ["ALD", "DVR", "HLD"], what="tickers of parse_universe(lines)")


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="py.functions",
    feedback="Your functions must work from their arguments alone. A hidden case calls `parse_universe` "
    "with a different export from the one in `lines`, twice, and expects independent results.",
)
def independent_of_globals(s):
    first = s.call("parse_universe", [HEADER, NGB, DVR])
    second = s.call("parse_universe", [HEADER, DVR, HLD, ALD])
    expect.equal(tickers(first), ["NGB", "DVR"], what="tickers of the first call")
    expect.equal(tickers(second), ["DVR", "HLD", "ALD"], what="tickers of the second call")
