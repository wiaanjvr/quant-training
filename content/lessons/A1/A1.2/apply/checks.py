from qcheck import check, expect

HELIX = "HLX    Helix Industrial Plc           1,250,000.50    +7.42%"
ORBIS = "ORB    Orbis Energy                      98,400.00    -3.15%"
MERIDIAN = "MRN    Meridian International Shi        30,000.00    +1.20%"
VEXA = "VEX    Vexa Pharma                      150,000.00    +0.00%"
TERN = "TRN    Tern Logistics             1,234,567,890.12  +150.00%"

NO_DOT = (
    "When there is no dot, `split(\".\")` returns a single piece, so asking for a second one fails. "
    "`partition(\".\")` always returns three pieces, and the last is simply empty."
)
LAYOUT = (
    "Compare your line with the column table character by character: alignment, width, the single space "
    "between columns, and the number format inside the value and return fields."
)


@check('symbol_of("  hlx.l ") is "HLX"', concept="py.string_methods")
def symbol_basic(s):
    s.expect_call("symbol_of", "  hlx.l ", returns="HLX")


@check('exchange_of("  hlx.l ") is "L"', concept="py.string_methods")
def exchange_basic(s):
    s.expect_call("exchange_of", "  hlx.l ", returns="L")


@check("A ticker with no suffix has an empty exchange", category="edge", concept="py.string_methods", feedback=NO_DOT)
def no_suffix(s):
    s.expect_call("symbol_of", " kst", returns="KST")
    s.expect_call("exchange_of", " kst", returns="")


@check("note_line reproduces the example in the brief", concept="py.fstrings", feedback=LAYOUT)
def line_example(s):
    s.expect_call("note_line", "  hlx.l ", "HELIX industrial plc", 1250000.5, 0.0742, returns=HELIX)


@check("A loss on a smaller holding keeps the same columns", concept="py.fstrings", feedback=LAYOUT)
def line_loss(s):
    s.expect_call("note_line", "orb.n", "orbis energy", 98400.0, -0.0315, returns=ORBIS)


@check(
    "Every line is exactly 60 characters long",
    category="edge",
    concept="py.fstrings",
    feedback="A width in a format spec pads short text but never shortens long text. Each column must come "
    "out at exactly its width whatever goes into it.",
)
def line_width(s):
    cases = [
        ("  hlx.l ", "HELIX industrial plc", 1250000.5, 0.0742),
        (" kst", "Kestrel Mining", 90000.0, 0.2),
        ("mrn.l", "meridian international shipping and logistics holdings", 30000.0, 0.012),
    ]
    for case in cases:
        line = s.call("note_line", *case)
        expect.is_type(line, str, what=f"note_line({case[0]!r}, ...)")
        expect.equal(len(line), 60, what=f"len(note_line({case[0]!r}, {case[1]!r}, ...))")


@check(
    "A long company name is cut to 26 characters",
    category="edge",
    concept="py.strings",
    feedback="A slice such as `name[:26]` keeps at most 26 characters and is harmless on shorter text, "
    "so it needs no test of the length first.",
)
def long_name(s):
    line = s.call("note_line", "mrn.l", "meridian international shipping and logistics holdings", 30000.0, 0.012)
    expect.equal(line, MERIDIAN, what='note_line("mrn.l", "meridian international shipping and ...", 30000.0, 0.012)')


@check(
    "Stray whitespace in the inputs never reaches the note",
    category="edge",
    concept="py.string_methods",
    feedback="Both the ticker and the company name come from the custodian and both can carry whitespace "
    "at either end, including tabs and newlines.",
)
def no_leak(s):
    line = s.call("note_line", "\t vex.l \n", "  vexa pharma  ", 150000.0, 0.0)
    expect.equal(line, VEXA, what='note_line("\\t vex.l \\n", "  vexa pharma  ", 150000.0, 0.0)')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.fstrings",
    feedback="A hidden case uses a ten-figure market value, a return above 100%, and tickers with "
    "whitespace on one side only. The widths in the table are sized to hold these: check that every field "
    "uses the width and alignment it was given.",
)
def hidden_extremes(s):
    s.expect_call("note_line", "trn.n", "TERN LOGISTICS", 1234567890.12, 1.5, returns=TERN)
    s.expect_call("exchange_of", "bry.j ", returns="J")
    s.expect_call("symbol_of", "\nglb", returns="GLB")
    s.expect_call("exchange_of", "\nglb", returns="")
