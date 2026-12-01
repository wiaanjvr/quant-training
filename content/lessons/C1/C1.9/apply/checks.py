import csv

from scipy.optimize import brentq

from qcheck import check, expect


def rows_from(path="kingsbridge_annual.csv"):
    with open(path, newline="", encoding="utf-8") as handle:
        return [(int(r["year"]), float(r["called"]), float(r["distributed"]), float(r["nav"])) for r in csv.DictReader(handle)]


def ref_irr(flows):
    f = lambda r: sum(x / (1 + r) ** t for t, x in enumerate(flows))
    return brentq(f, -0.99, 10.0, xtol=1e-14, rtol=1e-14)


def reference(rows):
    out = []
    for k in range(len(rows)):
        sofar = rows[: k + 1]
        paid = sum(r[1] for r in sofar)
        got = sum(r[2] for r in sofar)
        flows = [r[2] - r[1] for r in sofar]
        flows[-1] += rows[k][3]
        out.append({"year": rows[k][0], "cumulative": got - paid, "dpi": got / paid,
                    "tvpi": (got + rows[k][3]) / paid, "irr": None if k == 0 else ref_irr(flows)})
    return out


def as_dicts(rows):
    return [{"year": y, "called": c, "distributed": d, "nav": n} for y, c, d, n in rows]


@check("The statement loads in order, with ints and floats", concept="py.dicts")
def loads(s):
    got = s.call("load_statement", "kingsbridge_annual.csv")
    expect.equal([r["year"] for r in got], list(range(2018, 2026)), what="the years from load_statement(...)")
    expect.is_type(got[0]["year"], int, what="load_statement(...)[0]['year']")
    expect.is_type(got[0]["called"], float, what="load_statement(...)[0]['called']")
    expect.close(got[-1]["nav"], 5_230_728.0, kind="money", what="load_statement(...)[-1]['nav']")


@check("The running net cash flow", concept="py.accumulators",
       feedback="Each year add distributed - called to a running total and record it: the trust is out of pocket while it is negative.")
def cumulative(s):
    got = s.call("j_curve", as_dicts(rows_from()))
    want = reference(rows_from())
    expect.seq_close([r["cumulative"] for r in got], [r["cumulative"] for r in want], tol=0.005, what="the cumulative column")


@check("DPI and TVPI to date", concept="fin.private_market_returns",
       feedback="To date means everything called and distributed up to that year, and that year's NAV.")
def multiples(s):
    got = s.call("j_curve", as_dicts(rows_from()))
    want = reference(rows_from())
    expect.seq_close([r["dpi"] for r in got], [r["dpi"] for r in want], tol=1e-12, what="the dpi column")
    expect.seq_close([r["tvpi"] for r in got], [r["tvpi"] for r in want], tol=1e-12, what="the tvpi column")


@check("Interim IRRs: negative at first, then the J turns", concept="fin.private_market_returns",
       feedback="For each year, the flows are the net flows from the first year to that one, with that year's NAV added to the last; the first year has a single date and no IRR (None).")
def interim(s):
    got = s.call("j_curve", as_dicts(rows_from()))
    want = reference(rows_from())
    expect.true(got[0]["irr"] is None, f"The first year's irr should be None; it is {got[0]['irr']!r}.")
    for g, w in zip(got[1:], want[1:]):
        expect.close(g["irr"], w["irr"], kind="numerical", what=f"the IRR to {w['year']}")


@check("The summary: paid in, unfunded and the multiples", concept="fin.liquidity",
       feedback="Unfunded is the commitment less everything called: GBP 500,000 that the trust must still be able to pay at short notice.")
def summary_totals(s):
    got = s.call("summary", as_dicts(rows_from()), 10_000_000)
    expect.close(got["paid_in"], 9_500_000, kind="money", what="summary(...)['paid_in']")
    expect.close(got["distributed"], 10_500_000, kind="money", what="summary(...)['distributed']")
    expect.close(got["unfunded"], 500_000, kind="money", what="summary(...)['unfunded']")
    want = reference(rows_from())[-1]
    expect.close(got["tvpi"], want["tvpi"], kind="closed_form", what="summary(...)['tvpi']")
    expect.close(got["irr"], want["irr"], kind="numerical", what="summary(...)['irr']")


@check("The trough and the break-even year", concept="fin.illiquidity",
       feedback="The trough is the lowest running net flow and its year; break-even is the first year the running net flow is zero or more.")
def trough(s):
    got = s.call("summary", as_dicts(rows_from()), 10_000_000)
    expect.equal(got["trough_year"], 2021, what="summary(...)['trough_year']")
    expect.close(got["trough"], -6_600_000, kind="money", what="summary(...)['trough']")
    expect.true(got["breakeven_year"] == 2025, f"`summary(...)['breakeven_year']` should be 2025, the first year the running net flow is zero or more; it is {got['breakeven_year']!r}.")


@check("The statement is not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    s.expect_no_mutation("j_curve", as_dicts(rows_from()))


YOUNG = [(2022, 3_000_000.0, 0.0, 2_550_000.0), (2023, 2_500_000.0, 0.0, 5_300_000.0),
         (2024, 2_000_000.0, 400_000.0, 7_900_000.0), (2025, 1_000_000.0, 900_000.0, 9_600_000.0)]


@check("Hidden check", hidden=True, concept="fin.private_market_returns",
       feedback="A younger fund still deep in its J-curve: it has not broken even, so the break-even year is None, and every interim IRR must use only the flows and NAV of its own year end.")
def hidden_young(s):
    rows = as_dicts(YOUNG)
    got_curve = s.call("j_curve", [dict(r) for r in rows])
    want = reference(YOUNG)
    for g, w in zip(got_curve[1:], want[1:]):
        expect.close(g["irr"], w["irr"], kind="numerical", what=f"the young fund's IRR to {w['year']}")
    got = s.call("summary", [dict(r) for r in rows], 12_000_000)
    expect.true(got["breakeven_year"] is None, f"The young fund has not broken even: breakeven_year should be None, not {got['breakeven_year']!r}.")
    expect.close(got["unfunded"], 3_500_000, kind="money", what="the young fund's unfunded commitment")
    expect.equal(got["trough_year"], 2025, what="the young fund's trough year")
