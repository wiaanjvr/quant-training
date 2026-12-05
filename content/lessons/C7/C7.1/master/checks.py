import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
ACCOUNTS = pd.read_csv("bond_accounts.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}


def flows(bond_id, settle=SETTLE):
    """(times in periods w + k, cash flows per 100, accrued) by pandas offsets."""
    b = TERMS[bond_id]
    f, settle_ts, step = b.coupons_per_year, pd.Timestamp(settle), pd.DateOffset(months=12 // b.coupons_per_year)
    dates = [pd.Timestamp(b.maturity_date)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    w = (dates[0] - settle_ts).days / (dates[0] - previous).days
    cfs = np.full(len(dates), 100 * b.coupon_rate / f)
    cfs[-1] += 100
    return w + np.arange(len(dates)), cfs, 100 * b.coupon_rate / f * (1 - w)


def value_at(holdings, y=None):
    total = 0.0
    for bond_id, face in holdings.items():
        periods, cfs, accrued = flows(bond_id)
        f = TERMS[bond_id].coupons_per_year
        total += face / 100 * (TERMS[bond_id].clean_price + accrued if y is None else (cfs * (1 + y / f) ** -periods).sum())
    return total


def own_yield(bond_id):
    periods, cfs, accrued = flows(bond_id)
    f = TERMS[bond_id].coupons_per_year
    target = TERMS[bond_id].clean_price + accrued
    return brentq(lambda y: (cfs * (1 + y / f) ** -periods).sum() - target, -0.9 * f, 10, xtol=1e-15)


def ref_account(holdings):
    f = TERMS[next(iter(holdings))].coupons_per_year
    target = value_at(holdings)
    return brentq(lambda y: value_at(holdings, y) - target, -0.9 * f, 10, xtol=1e-15)


def account(client_id):
    rows = ACCOUNTS[ACCOUNTS["client_id"] == client_id]
    return {b: float(face) for b, face in zip(rows["bond_id"], rows["face"])}


def call(s, holdings, label):
    got = s.call("account_yield", holdings, BONDS, SETTLE)
    expect.true(isinstance(got, (int, float, np.floating)) and not isinstance(got, bool),
                f"`account_yield({label}, bonds, '2026-10-30')` should return a yield as a number, but it returned {short(got)}.")
    return float(got)


FIELDS = {"account_yield": "number", "average_yield": "number", "gap_bps": "number",
          "letter_figure": ("account yield", "average yield"), "caveat": "text"}


@check("An account of one bond yields that bond's yield", concept="fi.ytm",
       feedback="With a single bond, the account's payments are the bond's payments and its value is the bond's dirty value "
       "(clean price plus accrued interest), so the account yield must be the bond's own yield to maturity. Discount each "
       "payment exactly as your engine does, (1 + y/f) ** (-f t) with t = (w + k) / f.")
def single(s):
    for bond_id in ("VHB021", "VHB063", "VHB011"):
        expect.close(call(s, {bond_id: 250_000.0}, f"{{'{bond_id}': 250000}}"), own_yield(bond_id), kind="rate", tol=1e-8,
                     what=f"account_yield({{'{bond_id}': 250000}}, ...)")


@check("Every family's account, in four currencies", concept="fi.bond_pricing",
       feedback="Find the one yield at which the sum over bonds of face / 100 times the dirty price at that yield equals the "
       "account's dirty value today. Each bond's payments are discounted exactly as your engine discounts them, at the "
       "bonds' own coupon frequency.")
def families(s):
    for client_id in ACCOUNTS["client_id"].unique():
        holdings = account(client_id)
        expect.close(call(s, holdings, client_id), ref_account(holdings), kind="rate", tol=1e-8,
                     what=f"account_yield(the {client_id} account, ...)")


@check("Mixed currencies are refused; the holdings are not changed", category="edge", concept="fi.ytm",
       feedback="Payments in dollars and rand cannot be discounted at one rate: refuse an account that mixes currencies (or "
       "coupon frequencies) with ValueError. Read the holdings; never modify them.")
def refuse_and_keep(s):
    expect.raises(ValueError, s.fn("account_yield"), {"VHB033": 1e6, "VHB049": 1e7}, BONDS, SETTLE,
                  what="account_yield({'VHB033': ..., 'VHB049': ...}, bonds, '2026-10-30')")
    s.expect_no_mutation("account_yield", account("C005"), BONDS.copy(), SETTLE)


@check("Doubling every holding leaves the yield unchanged", category="edge", concept="fi.ytm",
       feedback="A yield is a rate, not an amount: scaling every face value by the same factor scales the account's value "
       "and every payment alike.")
def scale(s):
    holdings = account("C009")
    once = call(s, holdings, "the C009 account")
    twice = call(s, {b: 2 * face for b, face in holdings.items()}, "the C009 account doubled")
    expect.close(twice, once, kind="rate", tol=2e-8, what="account_yield(every face doubled, ...)")


@check("FINDINGS for the Chen-Whitfield account", concept="fi.ytm",
       feedback="average_yield weights each bond's own yield by its dirty value; account_yield is your function's answer; "
       "gap_bps is (average - account) times 10,000. A letter should quote the figure that is the account's own yield.")
def findings(s):
    found = s.findings(FIELDS)
    holdings = account("C022")
    values = {b: face / 100 * (TERMS[b].clean_price + flows(b)[2]) for b, face in holdings.items()}
    average = sum(values[b] * own_yield(b) for b in holdings) / sum(values.values())
    whole = ref_account(holdings)
    expect.close(found["account_yield"], whole, kind="rate", what='FINDINGS["account_yield"]')
    expect.close(found["average_yield"], average, kind="rate", what='FINDINGS["average_yield"]')
    expect.close(found["gap_bps"], (average - whole) * 10_000, tol=0.01, what='FINDINGS["gap_bps"]')
    expect.true(found["letter_figure"] == "account yield",
                'FINDINGS["letter_figure"]: which figure makes the account\'s promised payments worth what it costs today?')


@check("Hidden check", hidden=True, category="numerical", concept="fi.bond_pricing",
       feedback="On accounts you have not seen, the yield you return must reprice the whole account: discounting every bond's "
       "payments at it, on the engine's timing, must give back the account's dirty value, accrued interest included. An "
       "average of the bonds' yields does not, unless every bond has the same yield.")
def reprices(s):
    rng = np.random.default_rng(20261202)
    by_currency = {c: list(BONDS.loc[BONDS["currency"] == c, "bond_id"]) for c in ("EUR", "GBP", "USD", "ZAR")}
    for currency, ids in by_currency.items():
        for _ in range(2):
            chosen = rng.choice(ids, size=int(rng.integers(2, 6)), replace=False)
            holdings = {str(b): float(rng.integers(1, 40) * 50_000) for b in chosen}
            y = call(s, holdings, f"a {currency} account")
            # allow what a yield accurate to the brief's 1e-8 can leave in value: twice the money a 1e-8 move is worth
            per_unit = (value_at(holdings, y - 1e-5) - value_at(holdings, y + 1e-5)) / 2e-5
            expect.close(value_at(holdings, y), value_at(holdings), tol=max(0.01, 2e-8 * abs(per_unit)),
                         what=f"the value of a hidden {currency} account at your account_yield")


@check("Hidden check", hidden=True, category="numerical", concept="fi.ytm",
       feedback="A hidden account pairs a short, high-yielding bond with a long, low-yielding one. The account's yield sits far "
       "below the value-weighted average of the two, because the short bond's high rate applies for only a few years while "
       "the long bond's rate discounts payments for decades.")
def barbell(s):
    holdings = {"VHB029": 1_000_000.0, "VHB022": 1_000_000.0}
    expect.close(call(s, holdings, "a short and a long sterling bond"), ref_account(holdings), kind="rate", tol=1e-8,
                 what="account_yield(a short and a long sterling bond, ...)")
