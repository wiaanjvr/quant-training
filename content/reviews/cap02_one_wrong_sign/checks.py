from qcheck import CheckFailed, check, expect, short

LINES = {"donations": 120_000.00, "investment income": 18_450.00, "grants paid": -95_000.00,
         "salaries": -21_300.00, "office": -4_150.00}
TOTALS = {"receipts": (138_450.00, ["donations", "investment income"]),
          "payments": (-120_450.00, ["grants paid", "salaries", "office"]),
          "net cash flow": (18_000.00, ["donations", "investment income", "grants paid", "salaries", "office"])}


def answer(s, lines, totals):
    out = s.call("wrong_sign", lines, totals)
    if out is not None and not isinstance(out, str):
        raise CheckFailed(f"`wrong_sign(...)` should return a line's name or None; it returned {short(out)}.")
    return out


@check("The foundation's mistyped line is found", concept="fin.cash_flow_statement",
       feedback="Office costs typed as +4,150 instead of -4,150 move the payments and the net cash flow by 8,300 each; "
                "flipping that one line makes every total agree.")
def foundation(s):
    lines = dict(LINES, office=4_150.00)
    expect.equal(answer(s, lines, TOTALS), "office", what="wrong_sign(lines with office typed as +4,150, totals)")


@check("A statement that agrees has nothing to correct", concept="fin.cash_flow_statement",
       feedback="When every total already agrees, no line is wrong: return None rather than a candidate.")
def clean(s):
    expect.equal(answer(s, LINES, TOTALS), None, what="wrong_sign(lines, totals) on the statement as sent")


@check("A break that no single sign explains is not guessed at", category="edge", concept="ds.data_cleaning",
       feedback="Flip each line in turn and test every total. If none makes them all agree (a mistyped amount, say), "
                "return None: the break must be reported, not forced.")
def unexplained(s):
    lines = dict(LINES, salaries=-23_100.00)   # digits typed in the wrong order, not a sign
    expect.equal(answer(s, lines, TOTALS), None, what="wrong_sign(...) with a mistyped amount")


@check("Two lines that would both explain it: nobody guesses", category="edge", concept="ds.data_cleaning",
       feedback="When two different flips each make every total agree, the statement cannot tell you which line was "
                "mistyped. Return None.")
def ambiguous(s):
    lines = {"rent received": 500.00, "repairs": 500.00}
    totals = {"net": (0.0, ["rent received", "repairs"])}
    expect.equal(answer(s, lines, totals), None, what="wrong_sign({'rent received': 500, 'repairs': 500}, {'net': (0, [...])})")


@check("Only one total, and the input is left alone", category="edge", concept="fin.cash_flow_statement",
       feedback="Work on a copy: the caller's lines must be unchanged after the call.")
def untouched(s):
    lines = dict(LINES, **{"grants paid": 95_000.00})
    totals = {"net cash flow": TOTALS["net cash flow"]}
    expect.equal(answer(s, lines, totals), "grants paid", what="wrong_sign(...) with grants typed as +95,000")
    s.expect_no_mutation("wrong_sign", lines, totals)
