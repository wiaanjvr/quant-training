from qcheck import check, expect

YEAR = {f"2025-{m:02d}": 41_250.0 for m in range(1, 13)}


def ledger(**changes):
    out = dict(YEAR)
    out.update({k.replace("_", "-"): v for k, v in changes.items()})
    return out


@check("Twelve months present: the total rent", concept="ds.missing_data",
       feedback="The window is the month given and the eleven before it. Add the twelve receipts.")
def full_year(s):
    s.expect_call("trailing_rent", YEAR, "2025-12", returns=495_000.0, tol=0.005)


@check("A missing month makes the total unknown", concept="ds.missing_data",
       feedback="If the ledger has no entry for a month in the window, the total over twelve months cannot be known: "
       "return None rather than the sum of what is there.")
def missing_month(s):
    gappy = dict(YEAR)
    del gappy["2025-04"]
    s.expect_call("trailing_rent", gappy, "2025-12", returns=None)


@check("A month recorded as zero is a real zero", category="edge", concept="ds.missing_data",
       feedback="0.0 means the building was empty that month: it is known, and it counts as zero. Only a month "
       "absent from the ledger is unknown.")
def zero_month(s):
    s.expect_call("trailing_rent", ledger(**{"2025_07": 0.0}), "2025-12", returns=453_750.0, tol=0.005)


@check("The window crosses a year end and ignores months outside it", category="edge", concept="ds.missing_data",
       feedback="Going back from January lands in December of the year before. Months before the window, or "
       "after the month given, play no part, so a gap there changes nothing.")
def year_end(s):
    receipts = {f"2024-{m:02d}": 40_000.0 for m in range(3, 13)}
    receipts.update({"2025-01": 41_000.0, "2025-02": 41_000.0, "2025-03": 41_000.0})
    s.expect_call("trailing_rent", receipts, "2025-02", returns=40_000.0 * 10 + 82_000.0, tol=0.005)
    s.expect_call("trailing_rent", receipts, "2025-03", returns=40_000.0 * 9 + 123_000.0, tol=0.005)
    s.expect_call("trailing_rent", receipts, "2025-04", returns=None)


@check("The ledger is not changed", category="quality", concept="ds.missing_data",
       feedback="Read the receipts; do not add, fill or remove entries in the dictionary you were given.")
def unchanged(s):
    s.expect_no_mutation("trailing_rent", dict(YEAR), "2025-06")
