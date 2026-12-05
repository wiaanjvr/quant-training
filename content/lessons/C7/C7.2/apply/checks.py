import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
ACCOUNTS = pd.read_csv("bond_accounts.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
COLUMNS = ["client", "currency", "value", "dv01", "modified_duration", "convexity", "first_order", "second_order", "repriced"]


def flows(bond_id):
    r = TERMS[bond_id]
    f, settle_ts, step = r.coupons_per_year, pd.Timestamp(SETTLE), pd.DateOffset(months=12 // r.coupons_per_year)
    dates = [pd.Timestamp(r.maturity_date)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    w = (dates[0] - settle_ts).days / (dates[0] - previous).days
    cfs = np.full(len(dates), 100 * r.coupon_rate / f)
    cfs[-1] += 100
    return (w + np.arange(len(dates))) / f, cfs, 100 * r.coupon_rate / f * (1 - w), f


def bond_figures(bond_id, shift):
    t, cf, accrued, f = flows(bond_id)
    target = TERMS[bond_id].clean_price + accrued
    price = lambda y: float((cf * (1 + y / f) ** (-f * t)).sum())
    y = brentq(lambda r: price(r) - target, -0.5, 3, xtol=1e-15)
    h = 1e-5
    p = price(y)
    mod = -(price(y + h) - price(y - h)) / (2 * h) / p                   # numerical, independently of the formulas
    conv = (price(y + 1e-4) - 2 * p + price(y - 1e-4)) / 1e-8 / p
    return p, mod, conv, price(y + shift) - p


def reference(client_id, shift=0.01):
    rows = ACCOUNTS[ACCOUNTS["client_id"] == client_id]
    value = dv01 = wm = wc = rep = 0.0
    for bond_id, face in zip(rows["bond_id"], rows["face"]):
        p, mod, conv, change = bond_figures(bond_id, shift)
        v = face / 100 * p
        value, dv01, wm, wc, rep = value + v, dv01 + mod * v * 1e-4, wm + v * mod, wc + v * conv, rep + face / 100 * change
    return {"value": value, "dv01": dv01, "modified_duration": wm / value, "convexity": wc / value, "repriced": rep}


# Values and repriced changes rest on root-found yields: they are compared at the numerical policy (relative 1e-6),
# which accepts yields solved to C7.1's eight decimal places.
REF = {c: reference(c) for c in ACCOUNTS["client_id"].unique()}


def run(s, accounts=ACCOUNTS, shift=None):
    args = (accounts, BONDS, SETTLE) if shift is None else (accounts, BONDS, SETTLE, shift)
    got = s.call("account_risk", *args)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == COLUMNS,
                f"`account_risk(accounts, bonds, '2026-10-30')` should be a DataFrame with the columns {COLUMNS}; it returned {short(got)}.")
    want = list(dict.fromkeys(accounts["client_id"]))
    expect.true(list(got.index) == want, f"The table should be indexed by client_id in the order the accounts first appear: {want}.")
    return got


@check("Each family's value and DV01", concept="fi.modified_duration",
       feedback="An account's value is the sum of face / 100 times each bond's dirty price at its own yield. DV01s add: "
       "each position's modified duration x value x 0.0001, summed.")
def value_dv01(s):
    got = run(s)
    for client_id, ref in REF.items():
        expect.close(got.loc[client_id, "value"], ref["value"], tol=0.005, rel=1e-6, what=f"account_risk(...).loc['{client_id}', 'value']")
        expect.close(got.loc[client_id, "dv01"], ref["dv01"], rel=1e-6, what=f"account_risk(...).loc['{client_id}', 'dv01']")
        expect.true(got.loc[client_id, "currency"] == ACCOUNTS.loc[ACCOUNTS["client_id"] == client_id, "currency"].iloc[0],
                    f"account_risk(...).loc['{client_id}', 'currency'] should be the account's currency.")


@check("Value-weighted modified duration and convexity", concept="fi.convexity",
       feedback="Weight each bond's modified duration and convexity by its dirty value in the account, and divide by the "
       "account's value. That is the account's sensitivity when every yield moves by the same amount.")
def weighted(s):
    got = run(s)
    for client_id, ref in REF.items():
        for key in ("modified_duration", "convexity"):
            expect.close(got.loc[client_id, key], ref[key], rel=1e-5, what=f"account_risk(...).loc['{client_id}', '{key}']")


@check("The estimates follow from duration and convexity", concept="fi.duration_approximation",
       feedback="first_order is -D x shift x value; second_order adds 0.5 x C x shift^2 x value. Both are changes in money: "
       "negative for a loss.")
def estimates(s):
    got = run(s)
    for client_id in REF:
        row = got.loc[client_id]
        d, c, v = row["modified_duration"], row["convexity"], row["value"]
        expect.close(row["first_order"], -d * 0.01 * v, rel=1e-9, what=f"account_risk(...).loc['{client_id}', 'first_order']")
        expect.close(row["second_order"], (-d * 0.01 + 0.5 * c * 1e-4) * v, rel=1e-9,
                     what=f"account_risk(...).loc['{client_id}', 'second_order']")


@check("Full repricing of a one-point rise", concept="fi.duration_approximation",
       feedback="Reprice every bond at its own yield plus the shift and sum the changes in value, face / 100 times the "
       "change in dirty price. This is the number the estimates are judged against.")
def repriced(s):
    got = run(s)
    for client_id, ref in REF.items():
        expect.close(got.loc[client_id, "repriced"], ref["repriced"], tol=0.01, rel=1e-6, what=f"account_risk(...).loc['{client_id}', 'repriced']")


@check("A fall in yields, and half a point", category="edge", concept="fi.convexity",
       feedback="The shift is an argument: a negative one is a fall in yields, a gain. Convexity makes the repriced gain from "
       "a fall larger than the repriced loss from the same rise.")
def other_shifts(s):
    down = run(s, shift=-0.01)
    for client_id in REF:
        ref = reference(client_id, -0.01)
        expect.close(down.loc[client_id, "repriced"], ref["repriced"], tol=0.01, rel=1e-6, what=f"account_risk(..., -0.01).loc['{client_id}', 'repriced']")
        expect.true(down.loc[client_id, "repriced"] > -REF[client_id]["repriced"],
                    f"For {client_id}, the gain from a one-point fall should exceed the loss from a one-point rise.")
    half = run(s, shift=0.005)
    expect.close(half.loc["C011", "repriced"], reference("C011", 0.005)["repriced"], tol=0.01, rel=1e-6, what="account_risk(..., 0.005).loc['C011', 'repriced']")


@check("An account of one bond, and the inputs left unchanged", category="edge", concept="fi.macaulay_duration",
       feedback="With one bond, the account's duration and convexity are the bond's own. Group and compute into new "
       "objects; do not add columns to the tables you are given.")
def single(s):
    one = pd.DataFrame({"client_id": ["C041"], "client": ["Prescott Family"], "currency": ["USD"], "bond_id": ["VHB034"], "face": [2_000_000]})
    got = run(s, accounts=one)
    p, mod, conv, change = bond_figures("VHB034", 0.01)
    expect.close(got.loc["C041", "modified_duration"], mod, rel=1e-6, what="account_risk(one bond).loc['C041', 'modified_duration']")
    expect.close(got.loc["C041", "value"], 20_000 * p, tol=0.005, rel=1e-6, what="account_risk(one bond).loc['C041', 'value']")
    s.expect_no_mutation("account_risk", ACCOUNTS.copy(), BONDS.copy(), SETTLE)


@check("DV01 agrees with the account's duration", category="numerical", concept="fi.modified_duration",
       feedback="Summing the positions' DV01s and multiplying the value-weighted modified duration by the value and 0.0001 are "
       "the same calculation done in two orders; they must agree.")
def consistent(s):
    got = run(s)
    for client_id in REF:
        row = got.loc[client_id]
        expect.close(row["dv01"], row["modified_duration"] * row["value"] * 1e-4, rel=1e-9,
                     what=f"account_risk(...).loc['{client_id}', 'dv01']")
