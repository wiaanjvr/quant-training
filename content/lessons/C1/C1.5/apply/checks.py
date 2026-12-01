import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect

SETTLE = "2026-10-30"
FRAME = pd.read_csv("bonds.csv")


def schedule(maturity, settle, f):
    """Independent route: pandas month offsets, stepping back from maturity."""
    step = pd.DateOffset(months=12 // f)
    nxt, settle = pd.Timestamp(maturity), pd.Timestamp(settle)
    while nxt - step > settle:
        nxt = nxt - step
    previous = nxt - step
    dates = []
    d = nxt
    while d <= pd.Timestamp(maturity):
        dates.append(d)
        d = d + step
    return dates, previous


def reference(row, settle=SETTLE):
    f, c = int(row["coupons_per_year"]), float(row["coupon_rate"])
    dates, previous = schedule(row["maturity_date"], settle, f)
    w = (dates[0] - pd.Timestamp(settle)).days / (dates[0] - previous).days
    flows = np.full(len(dates), 100 * c / f)
    flows[-1] += 100
    accrued = 100 * c / f * (1 - w)
    dirty = lambda y: float(flows @ (1 + y / f) ** -(w + np.arange(len(dates))))
    return {"dates": [d.strftime("%Y-%m-%d") for d in dates], "accrued": accrued, "dirty": dirty,
            "ytm": brentq(lambda y: dirty(y) - accrued - float(row["clean_price"]), 0.0, 1.0, xtol=1e-15)}


ROWS = {r["bond_id"]: r for r in FRAME.to_dict("records")}


def bonds(s):
    result = s.call("load_bonds", "bonds.csv")
    expect.true(isinstance(result, list) and len(result) == len(FRAME), f"`load_bonds('bonds.csv')` should return a list of {len(FRAME)} dicts.")
    return {b["bond_id"]: b for b in result}


@check("The bond list loads with the right types", concept="fin.bond_basics",
       feedback="One dict per row from csv.DictReader; convert coupon_rate and clean_price with float() and coupons_per_year with int().")
def loads(s):
    by_id = bonds(s)
    gilt = by_id["VHB021"]
    expect.is_type(gilt["coupons_per_year"], int, what="load_bonds(...)[20]['coupons_per_year']")
    expect.close(gilt["coupon_rate"], 0.015, kind="closed_form", what="the coupon_rate of VHB021")
    expect.close(gilt["clean_price"], float(ROWS["VHB021"]["clean_price"]), kind="closed_form", what="the clean_price of VHB021")
    expect.equal(gilt["maturity_date"], "2046-08-15", what="the maturity_date of VHB021")


@check("Coupon dates step back from maturity at the bond's frequency", concept="fin.bond_basics",
       feedback="Start at maturity and step back 12 / coupons_per_year months at a time while the date is still after settlement; return them in date order.")
def dates(s):
    for maturity, f in [("2046-08-15", 2), ("2028-06-15", 1), ("2029-09-01", 2)]:
        expected, _ = schedule(maturity, SETTLE, f)
        s.expect_call("coupon_dates", maturity, SETTLE, f, returns=[d.strftime("%Y-%m-%d") for d in expected])


@check("A coupon paid on the settlement date belongs to the seller", category="edge", concept="fin.bond_basics",
       feedback="Only coupons strictly after the settlement date are still to come. On a coupon date, accrued interest is zero.")
def on_coupon_date(s):
    expected, _ = schedule("2031-09-15", "2027-03-15", 2)
    s.expect_call("coupon_dates", "2031-09-15", "2027-03-15", 2, returns=[d.strftime("%Y-%m-%d") for d in expected])
    by_id = bonds(s)
    expect.close(s.call("accrued_interest", by_id["VHB018"], "2027-03-15"), 0.0, tol=1e-12, what="accrued_interest(VHB018, '2027-03-15')")


@check("Accrued interest across currencies and frequencies", concept="fin.bond_basics",
       feedback="Accrued is 100 x c / f x (1 - w), with w = days from settlement to the next coupon over days in that coupon period.")
def accrued(s):
    by_id = bonds(s)
    for bond_id in ("VHB021", "VHB001", "VHB040", "VHB063"):
        expect.close(s.call("accrued_interest", by_id[bond_id], SETTLE), reference(ROWS[bond_id])["accrued"], kind="closed_form", what=f"accrued_interest({bond_id}, '{SETTLE}')")


@check("Dirty prices discount each cash flow by w + k periods", concept="fin.price_yield",
       feedback="The first remaining cash flow is w periods away, the next w + 1, and so on; the last adds the 100. Compound at y / f per period.")
def dirty(s):
    by_id = bonds(s)
    for bond_id, y in [("VHB021", 0.04), ("VHB005", 0.035), ("VHB058", 0.12)]:
        expect.close(s.call("dirty_price", by_id[bond_id], y, SETTLE), reference(ROWS[bond_id])["dirty"](y), kind="closed_form", what=f"dirty_price({bond_id}, {y}, '{SETTLE}')")


@check("Clean price is dirty less accrued, and a yield reprices the file", category="numerical", concept="fin.bond_basics",
       feedback="Subtract the accrued interest from the dirty price. At the bond's own yield, the clean price must match bonds.csv to the thousandth.")
def clean(s):
    by_id = bonds(s)
    for bond_id in ("VHB017", "VHB037", "VHB015"):
        ref = reference(ROWS[bond_id])
        expect.close(s.call("clean_price", by_id[bond_id], ref["ytm"], SETTLE), float(ROWS[bond_id]["clean_price"]), tol=0.0005, what=f"clean_price({bond_id}, its yield, '{SETTLE}')")


@check("The gilts' yields to maturity", concept="fin.price_yield",
       feedback="Bisect on the clean price between 0 and 1 until the bracket is narrower than the tolerance, comparing with the bond's clean price from the file.")
def gilts(s):
    by_id = bonds(s)
    for bond_id in ("VHB017", "VHB018", "VHB019", "VHB020", "VHB021", "VHB022"):
        expect.close(s.call("yield_to_maturity", by_id[bond_id], SETTLE), reference(ROWS[bond_id])["ytm"], kind="numerical", what=f"yield_to_maturity({bond_id}, '{SETTLE}')")


@check("A price outside the bracket raises ValueError", category="edge", concept="fin.price_yield",
       feedback="Check that the target clean price lies between the clean prices at 0% and 100% before you search.")
def impossible(s):
    by_id = bonds(s)
    bad = dict(by_id["VHB021"], clean_price=500.0)
    expect.raises(ValueError, s.fn("yield_to_maturity"), bad, SETTLE)


@check("Hidden check", hidden=True, concept="fin.price_yield",
       feedback="Every bond in the list, whatever its currency, frequency or rating: the yield must reprice it to its clean price. Annual coupons step back twelve months at a time.")
def hidden_all(s):
    by_id = bonds(s)
    for bond_id, row in ROWS.items():
        expect.close(s.call("yield_to_maturity", by_id[bond_id], SETTLE), reference(row)["ytm"], kind="numerical", what=f"the yield of one of the other bonds ({bond_id})")


@check("Hidden check", hidden=True, category="edge", concept="fin.bond_basics",
       feedback="Settlement is a parameter: on another date the remaining coupons, the fraction of the period and the accrued interest all change.")
def hidden_settle(s):
    by_id = bonds(s)
    for bond_id, settle in [("VHB034", "2027-01-15"), ("VHB012", "2027-11-01"), ("VHB050", "2027-07-14")]:
        ref = reference(ROWS[bond_id], settle)
        expect.close(s.call("accrued_interest", by_id[bond_id], settle), ref["accrued"], kind="closed_form", what="the accrued interest on another settlement date")
        expect.close(s.call("dirty_price", by_id[bond_id], 0.05, settle), ref["dirty"](0.05), kind="closed_form", what="the dirty price on another settlement date")
