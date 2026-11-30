from qcheck import CheckFailed, check, expect


def company(ticker, sector, pe, roe, market_cap_m):
    """A full record, as part 1 produces it."""
    return {
        "ticker": ticker,
        "name": f"{ticker} plc",
        "sector": sector,
        "currency": "USD",
        "price": 50.0,
        "market_cap_m": market_cap_m,
        "eps": 2.5 if pe is not None else -1.0,
        "pe": pe,
        "pb": 2.0,
        "roe": roe,
        "dividend_yield": 0.02,
        "debt_to_equity": 0.5,
        "one_year_return": 0.05,
    }


def shortlist():
    return [
        company("ALD", "Technology", 18.0, 0.1338, 4392.4),
        company("HLD", "Technology", None, -0.1731, 4419.9),
        company("NGB", "Consumer Staples", 12.6, 0.0812, 8432.8),
        company("MSG", "Utilities", 21.4, 0.0904, 15230.0),
    ]


HEADING = "Ticker  Sector                   Mkt cap (m)     P/E      ROE"
RULE = "-" * 61
SHORTLIST_REPORT = [
    "SCREEN: Monday shortlist",
    HEADING,
    RULE,
    "ALD     Technology                   4,392.4    18.0    13.4%",
    "HLD     Technology                   4,419.9     n/a   -17.3%",
    "NGB     Consumer Staples             8,432.8    12.6     8.1%",
    "MSG     Utilities                   15,230.0    21.4     9.0%",
    RULE,
    "4 companies | Consumer Staples 1, Technology 2, Utilities 1 | median P/E 18.0",
]

LAYOUT = (
    "Compare your line with the specification character by character: column widths, which side each "
    "column is aligned to, two spaces between columns. Format specifications in an f-string control "
    "all three."
)


def report_lines(s, records, title):
    text = s.call("format_report", records, title)
    if text is None:
        raise CheckFailed(
            "`format_report` returned None. It must return the report as one string; printing it is the "
            "caller's decision."
        )
    expect.is_type(text, str, what="format_report(records, title)")
    return [line.rstrip() for line in text.rstrip("\n").split("\n")]


def compare(lines, expected, first, last):
    """Compare lines[first:last] with expected[first:last], reporting the first difference."""
    for index in range(first, last):
        if index >= len(lines):
            raise CheckFailed(
                f"The report has {len(lines)} lines but line {index + 1} was expected:\n  {expected[index]!r}"
            )
        if lines[index] != expected[index]:
            raise CheckFailed(
                f"Line {index + 1} of the report should be\n  {expected[index]!r}\nbut yours is\n  {lines[index]!r}"
            )


@check("sector_breakdown counts the companies in each sector", concept="py.accumulators")
def breakdown(s):
    s.expect_call("sector_breakdown", shortlist(), returns={"Technology": 2, "Consumer Staples": 1, "Utilities": 1})


@check("sector_breakdown of an empty list is an empty dict", category="edge", concept="py.dicts")
def breakdown_empty(s):
    s.expect_call("sector_breakdown", [], returns={})


@check("median_pe of an odd number of P/Es is the middle value", concept="py.sorting_keys")
def median_odd(s):
    records = [company("AAA", "Energy", 21.0, 0.1, 100.0), company("BBB", "Energy", 9.0, 0.1, 100.0), company("CCC", "Energy", 14.0, 0.1, 100.0)]
    s.expect_call("median_pe", records, returns=14.0)


@check(
    "median_pe of an even number of P/Es is the average of the two middle values",
    category="numerical",
    concept="py.sorting_keys",
    feedback="Put the defined P/Es in order first. With an even count there is no single middle value: "
    "average the two either side of the middle.",
)
def median_even(s):
    records = [company("AAA", "Energy", 30.0, 0.1, 100.0), company("BBB", "Energy", 8.0, 0.1, 100.0), company("CCC", "Energy", 12.0, 0.1, 100.0), company("DDD", "Energy", 10.0, 0.1, 100.0)]
    s.expect_call("median_pe", records, returns=11.0)


@check(
    "median_pe leaves out undefined P/Es",
    category="edge",
    concept="py.conditionals",
    feedback="An undefined P/E is not a zero and not a value: it takes no part in the median at all.",
)
def median_skips_undefined(s):
    s.expect_call("median_pe", shortlist(), returns=18.0)
    undefined_only = [company("HLD", "Technology", None, -0.17, 4419.9), company("ELB", "Healthcare", None, -0.07, 16800.0)]
    result = s.call("median_pe", undefined_only)
    expect.true(result is None, f"`median_pe` of companies with no defined P/E should be None, but it gave {result!r}.")


@check("The report starts with the title line, the column headings and a rule", concept="py.fstrings", feedback=LAYOUT)
def report_top(s):
    compare(report_lines(s, shortlist(), "Monday shortlist"), SHORTLIST_REPORT, 0, 3)


@check("Each company is one aligned row", concept="py.fstrings", feedback=LAYOUT)
def report_rows(s):
    compare(report_lines(s, shortlist(), "Monday shortlist"), SHORTLIST_REPORT, 3, 7)


@check(
    "The report ends with a rule and the summary line",
    concept="py.accumulators",
    feedback="The summary has three parts separated by ' | ': the count, the sectors in alphabetical "
    "order with their counts, and the median P/E to one decimal place.",
)
def report_summary(s):
    lines = report_lines(s, shortlist(), "Monday shortlist")
    compare(lines, SHORTLIST_REPORT, 7, 9)
    expect.equal(len(lines), 9, what="number of lines in the report")


@check("An empty screen gives the two-line report", category="edge", concept="py.conditionals")
def report_empty(s):
    lines = report_lines(s, [], "Deep value")
    expected = ["SCREEN: Deep value", "No companies passed the screen."]
    compare(lines, expected, 0, 2)
    expect.equal(len(lines), 2, what="number of lines in the report for an empty screen")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.conditionals",
    feedback="A hidden case reports a single company, and a group in which no company has a P/E. Read "
    "the rules for the summary line again: the wording for one company, and what is printed when there "
    "is no median.",
)
def summary_edges(s):
    one = [company("BRE", "Energy", 5.9, 0.0762, 1215.2)]
    expected = [
        "SCREEN: Cheapest energy",
        HEADING,
        RULE,
        "BRE     Energy                       1,215.2     5.9     7.6%",
        RULE,
        "1 company | Energy 1 | median P/E 5.9",
    ]
    lines = report_lines(s, one, "Cheapest energy")
    compare(lines, expected, 0, 6)
    losses = [company("HLD", "Technology", None, -0.1731, 4419.9), company("ELB", "Healthcare", None, -0.0694, 16820.4)]
    expected = [
        "SCREEN: Loss-makers",
        HEADING,
        RULE,
        "HLD     Technology                   4,419.9     n/a   -17.3%",
        "ELB     Healthcare                  16,820.4     n/a    -6.9%",
        RULE,
        "2 companies | Healthcare 1, Technology 1 | median P/E n/a",
    ]
    compare(report_lines(s, losses, "Loss-makers"), expected, 0, 7)


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="py.fstrings",
    feedback="A hidden case uses the widest values the universe contains: the longest sector name, a "
    "six-figure market capitalisation, a three-digit P/E, a four-letter ticker and a negative ROE. Every "
    "table line must still be exactly 61 characters wide. " + LAYOUT,
)
def wide_values(s):
    records = [
        company("ARDM", "Consumer Discretionary", 112.5, 0.0204, 109748.8),
        company("TMH", "Consumer Discretionary", 9.7, 0.3288, 512.0),
        company("HXR", "Energy", None, -0.2292, 1603.3),
    ]
    expected = [
        "SCREEN: Wide",
        HEADING,
        RULE,
        "ARDM    Consumer Discretionary     109,748.8   112.5     2.0%",
        "TMH     Consumer Discretionary         512.0     9.7    32.9%",
        "HXR     Energy                       1,603.3     n/a   -22.9%",
        RULE,
        "3 companies | Consumer Discretionary 2, Energy 1 | median P/E 61.1",
    ]
    lines = report_lines(s, records, "Wide")
    compare(lines, expected, 0, 8)
    for index in range(1, 7):
        expect.equal(len(lines[index]), 61, what=f"width of report line {index + 1}")


@check(
    "Hidden check",
    hidden=True,
    category="quality",
    concept="py.sorting_keys",
    feedback="A hidden case gives P/Es in no particular order and then checks that the records you were "
    "given are still in their original order. Sort a new list of values, not the records themselves. The "
    "report must also list companies in the order given, not in an order of its own.",
)
def order_and_no_mutation(s):
    records = [
        company("MSG", "Utilities", 21.4, 0.0904, 15230.0),
        company("ALD", "Technology", 18.0, 0.1338, 4392.4),
        company("KSC", "Financials", 7.0, 0.0749, 534.6),
        company("NGB", "Consumer Staples", 12.6, 0.0812, 8432.8),
        company("HLD", "Technology", None, -0.1731, 4419.9),
    ]
    median = s.expect_no_mutation("median_pe", records)
    expect.close(median, 15.3, what="median_pe(records)")
    s.expect_no_mutation("sector_breakdown", records)
    s.expect_no_mutation("format_report", records, "Order")
    lines = report_lines(s, records, "Order")
    found = [line.split()[0] for line in lines[3:8]]
    expect.equal(found, ["MSG", "ALD", "KSC", "NGB", "HLD"], what="order of tickers in the report")
