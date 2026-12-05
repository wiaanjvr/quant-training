import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE, LATER = "2026-10-30", "2026-11-02"
BONDS = pd.read_csv("bonds.csv")
CUSTODIAN = pd.read_csv("custodian_bonds.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
CAUSES = ["agrees", "accrued in price", "day count", "settlement date", "price"]


def schedule(coupon_rate, f, maturity, settle):
    settle_ts, step = pd.Timestamp(settle), pd.DateOffset(months=12 // f)
    dates = [pd.Timestamp(maturity)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    return dates, previous, settle_ts


def acc(coupon_rate, f, maturity, settle, basis="ACT/ACT"):
    dates, previous, settle_ts = schedule(coupon_rate, f, maturity, settle)
    if basis == "ACT/ACT":
        return 100 * coupon_rate / f * (settle_ts - previous).days / (dates[0] - previous).days
    d1 = min(previous.day, 30)                                       # the brief's (and the Implement's) 30/360 rule
    d2 = 30 if (settle_ts.day == 31 and d1 == 30) else settle_ts.day
    elapsed = 360 * (settle_ts.year - previous.year) + 30 * (settle_ts.month - previous.month) + (d2 - d1)
    return 100 * coupon_rate / f * elapsed / (360 / f)


def dirty(y, coupon_rate, f, maturity, settle):
    dates, previous, settle_ts = schedule(coupon_rate, f, maturity, settle)
    w = (dates[0] - settle_ts).days / (dates[0] - previous).days
    flows = [100 * coupon_rate / f] * len(dates)
    flows[-1] += 100
    return sum(cf * (1 + y / f) ** (-(w + k)) for k, cf in enumerate(flows))


def expected_cause(row, custodian_row):
    args = (row.coupon_rate, row.coupons_per_year, row.maturity_date)
    accrued = acc(*args, SETTLE)
    firm = custodian_row.face / 100 * (row.clean_price + accrued)
    if abs(custodian_row.market_value - firm) <= 0.05:
        return "agrees"
    if abs(custodian_row.clean_price - (row.clean_price + accrued)) <= 0.0006:
        return "accrued in price"
    if abs(custodian_row.clean_price - row.clean_price) <= 0.0006 and abs(custodian_row.accrued - acc(*args, SETTLE, "30/360")) <= 1e-6:
        return "day count"
    y = brentq(lambda r: dirty(r, *args, SETTLE) - row.clean_price - accrued, -0.5, 2.0, xtol=1e-15)
    later_acc = acc(*args, LATER)
    if abs(custodian_row.clean_price - (dirty(y, *args, LATER) - later_acc)) <= 0.0006 and abs(custodian_row.accrued - later_acc) <= 1e-6:
        return "settlement date"
    return "price"


def reference(custodian):
    return {r.bond_id: expected_cause(TERMS[r.bond_id], r) for r in custodian.itertuples()}


REF = reference(CUSTODIAN)


def run(s, custodian=CUSTODIAN):
    got = s.call("reconcile", BONDS, custodian, SETTLE)
    expect.true(isinstance(got, pd.DataFrame), f"`reconcile(bonds, custodian, '2026-10-30')` should return a DataFrame, but it returned {short(got)}.")
    want = ["currency", "firm_value", "custodian_value", "difference", "cause"]
    expect.true(list(got.columns) == want, f"The columns should be {want}, but they are {list(got.columns)}.")
    expect.true(list(got.index) == list(custodian["bond_id"]),
                "The table should be indexed by bond_id, one row per custodian position, in the custodian file's order.")
    return got


def causes_match(got, ids, label):
    for bond_id in ids:
        expect.true(got.loc[bond_id, "cause"] == REF[bond_id],
                    f"{bond_id} ({label}): your cause is {got.loc[bond_id, 'cause']!r}, but the rules give {REF[bond_id]!r}.")


@check("Values and differences for every position", concept="fi.accrued_clean_dirty",
       feedback="The firm's value is face / 100 times the firm's clean price plus ACT/ACT accrued interest on the settlement "
       "date; the difference is the custodian's market value minus the firm's.")
def values(s):
    got = run(s)
    for r in CUSTODIAN.itertuples():
        bond = TERMS[r.bond_id]
        firm = r.face / 100 * (bond.clean_price + acc(bond.coupon_rate, bond.coupons_per_year, bond.maturity_date, SETTLE))
        expect.close(got.loc[r.bond_id, "firm_value"], firm, tol=1e-6, what=f"reconcile(...).loc['{r.bond_id}', 'firm_value']")
        expect.close(got.loc[r.bond_id, "difference"], r.market_value - firm, tol=1e-6, what=f"reconcile(...).loc['{r.bond_id}', 'difference']")
        expect.equal(got.loc[r.bond_id, "currency"], bond.currency, what=f"reconcile(...).loc['{r.bond_id}', 'currency']")


@check("Agreement, accrued counted twice, and genuine price differences", concept="fi.accrued_clean_dirty",
       feedback="Apply the rules in order. A custodian 'clean' price equal to the firm's clean price plus accrued means the "
       "accrued interest is in the price and counted again beside it. A difference no convention explains is a price.")
def plain_causes(s):
    got = run(s)
    causes_match(got, [b for b, c in REF.items() if c in ("agrees", "accrued in price", "price")], "agrees, accrued or price")


@check("Dollar corporates on the 30/360 day count", concept="fin.day_count",
       feedback="When the clean prices agree and the custodian's accrued equals the 30/360 figure, the whole difference is "
       "the day count: 30-day months over a 360-day year instead of actual days.")
def day_count(s):
    got = run(s)
    causes_match(got, [b for b, c in REF.items() if c == "day count"], "day count")


@check("Positions valued a business day late, one across a coupon date", category="edge", concept="fi.bond_pricing",
       feedback="Solve the yield from the firm's clean price on 30 October, then reprice at that yield for settlement on "
       "the next business day, Monday 2 November: a new accrued interest and a slightly different clean price. A bond "
       "paying its coupon on Sunday 1 November is ex-coupon by then, so its accrued interest restarts.")
def settlement(s):
    got = run(s)
    causes_match(got, [b for b, c in REF.items() if c == "settlement date"], "settlement date")


@check("The rules work on a file you have not seen", category="edge", concept="fi.accrued_clean_dirty",
       feedback="Each cause must come from comparing the custodian's figures with your own rebuilt ones, never from the bond's "
       "currency, its id or the size of the difference.")
def other_file(s):
    changed = CUSTODIAN.copy()
    row = changed.index[changed["bond_id"] == "VHB001"][0]          # a euro government bond on 30/360
    bond = TERMS["VHB001"]
    changed.loc[row, "accrued"] = round(acc(bond.coupon_rate, 1, bond.maturity_date, SETTLE, "30/360"), 6)
    changed.loc[row, "market_value"] = round(changed.loc[row, "face"] / 100 * (bond.clean_price + changed.loc[row, "accrued"]), 2)
    row = changed.index[changed["bond_id"] == "VHB045"][0]          # a dollar corporate the custodian now agrees on
    bond = TERMS["VHB045"]
    changed.loc[row, "accrued"] = round(acc(bond.coupon_rate, 2, bond.maturity_date, SETTLE), 6)
    changed.loc[row, "market_value"] = round(changed.loc[row, "face"] / 100 * (bond.clean_price + changed.loc[row, "accrued"]), 2)
    row = changed.index[changed["bond_id"] == "VHB052"][0]          # a rand bond with a different vendor price
    changed.loc[row, "clean_price"] += 0.4
    changed.loc[row, "market_value"] = round(changed.loc[row, "face"] / 100 * (changed.loc[row, "clean_price"] + changed.loc[row, "accrued"]), 2)
    ref = reference(changed)
    got = run(s, changed)
    for bond_id in ("VHB001", "VHB045", "VHB052"):
        expect.true(got.loc[bond_id, "cause"] == ref[bond_id],
                    f"On a changed custodian file, {bond_id}'s cause should be {ref[bond_id]!r}, but yours is {got.loc[bond_id, 'cause']!r}.")


@check("The summary by cause and currency", concept="fi.accrued_clean_dirty",
       feedback="Sum the differences with the causes as rows, in the order agrees, accrued in price, day count, settlement "
       "date, price, and the currencies EUR, GBP, USD, ZAR as columns, with 0.0 where nothing falls.")
def summary(s):
    table = pd.DataFrame({"currency": [TERMS[b].currency for b in REF], "difference": [0.0] * len(REF), "cause": list(REF.values())},
                         index=list(REF))
    rng = np.random.default_rng(20261130)
    table["difference"] = np.round(rng.normal(0, 1000, len(table)), 2)
    got = s.call("reconciliation_summary", table)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == CAUSES and list(got.columns) == ["EUR", "GBP", "USD", "ZAR"],
                f"`reconciliation_summary(table)` should be a DataFrame with the five causes as rows and EUR, GBP, USD, ZAR as columns; "
                f"it returned {short(got)}.")
    for cause in CAUSES:
        for currency in ["EUR", "GBP", "USD", "ZAR"]:
            mask = (table["cause"] == cause) & (table["currency"] == currency)
            expect.close(got.loc[cause, currency], float(table.loc[mask, "difference"].sum()), tol=1e-6,
                         what=f"reconciliation_summary(table).loc['{cause}', '{currency}']")


def faulty_30_360(coupon_rate, coupons_per_year, maturity, settle, convention="ACT/ACT"):
    return acc(coupon_rate, coupons_per_year, maturity, settle, "30/360")


def faulty_remaining(coupon_rate, coupons_per_year, maturity, settle, convention="ACT/ACT"):
    full = 100 * coupon_rate / coupons_per_year
    return full - acc(coupon_rate, coupons_per_year, maturity, settle) if convention == "ACT/ACT" else \
        acc(coupon_rate, coupons_per_year, maturity, settle, "30/360")


def faulty_clean(ytm, coupon_rate, coupons_per_year, maturity, settle):
    values = [dirty(y, coupon_rate, coupons_per_year, maturity, settle) for y in np.atleast_1d(np.asarray(ytm, dtype=float))]
    return values[0] if np.ndim(ytm) == 0 else np.array(values)


@check("Your tests pass against a correct engine", category="quality", concept="se.unit_tests",
       feedback="A test that fails on correct code asserts something untrue. Check your expected values by hand (count the "
       "days) before you trust them.")
def tests_sound(s):
    s.expect_tests_pass()


@check("Your tests catch accrued interest on the wrong basis", category="quality", concept="se.unit_tests",
       feedback="Assert an exact ACT/ACT accrued figure for a bond and date where 30/360 gives a different answer, and one "
       "a few days after a coupon date, where counting the days still to run instead of the days elapsed is obviously wrong.")
def tests_catch_accrued(s):
    s.expect_tests_catch("accrued_interest", faulty_30_360, "accrues ACT/ACT bonds on 30/360")
    s.expect_tests_catch("accrued_interest", faulty_remaining, "counts the days still to run instead of the days elapsed")


@check("Your tests catch a clean price with the accrued left in", category="quality", concept="se.unit_tests",
       feedback="Test clean_price between coupon dates, where the accrued interest is large, against the dirty price less "
       "the accrued interest.")
def tests_catch_clean(s):
    s.expect_tests_catch("clean_price", faulty_clean, "returns the dirty price as the clean price")
