import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, figure_appears, short

SETTLE = "2026-10-30"
BONDS = pd.read_csv("bonds.csv")
ACCOUNTS = pd.read_csv("bond_accounts.csv")
MARKET = pd.read_csv("rate_shock_market.csv")
TERMS = {r.bond_id: r for r in BONDS.itertuples()}
CURRENCIES = ("USD", "GBP", "EUR", "ZAR")
COLUMNS = ["client", "currency", "value", "repriced", "duration_estimate", "convexity_estimate"]


def moves_between(market, start, end):
    first, last = market[market["date"] == start].iloc[0], market[market["date"] == end].iloc[0]
    return {c: (last[f"yield_{c.lower()}_2y"] - first[f"yield_{c.lower()}_2y"],
                last[f"yield_{c.lower()}_10y"] - first[f"yield_{c.lower()}_10y"]) for c in CURRENCIES}


SHOCK = moves_between(MARKET, "2024-08-07", "2024-11-06")


def bond(bond_id):
    r = TERMS[bond_id]
    f, settle_ts, step = r.coupons_per_year, pd.Timestamp(SETTLE), pd.DateOffset(months=12 // r.coupons_per_year)
    dates = [pd.Timestamp(r.maturity_date)]
    while dates[0] - step > settle_ts:
        dates.insert(0, dates[0] - step)
    previous = dates[0] - step
    w = (dates[0] - settle_ts).days / (dates[0] - previous).days
    t = (w + np.arange(len(dates))) / f
    cf = np.full(len(dates), 100 * r.coupon_rate / f)
    cf[-1] += 100
    price = lambda y: float((cf * (1 + y / f) ** (-f * t)).sum())
    y = brentq(lambda v: price(v) - r.clean_price - 100 * r.coupon_rate / f * (1 - w), -0.5, 3, xtol=1e-15)
    return price, y, t[-1]


def reference(accounts, moves):
    out = {}
    for client_id, rows in accounts.groupby("client_id", sort=False):
        value = rep = dur = conv = 0.0
        for bond_id, face in zip(rows["bond_id"], rows["face"]):
            price, y, years = bond(bond_id)
            short_move, long_move = moves[TERMS[bond_id].currency]
            dy = short_move if years <= 2 else long_move if years >= 10 else short_move + (long_move - short_move) * (years - 2) / 8
            p = price(y)
            slope = (price(y + 1e-6) - price(y - 1e-6)) / 2e-6 / p
            curve = (price(y + 1e-4) - 2 * p + price(y - 1e-4)) / 1e-8 / p
            held = face / 100 * p
            value += held
            rep += face / 100 * price(y + dy) - held
            dur += slope * dy * held
            conv += (slope * dy + 0.5 * curve * dy * dy) * held
        out[client_id] = {"value": value, "repriced": rep, "duration_estimate": dur, "convexity_estimate": conv}
    return out


REF = reference(ACCOUNTS, SHOCK)
WORST = min(REF, key=lambda c: REF[c]["repriced"] / REF[c]["value"])
FIELDS = {"worst_account": tuple(REF), "worst_loss": "number", "duration_error": "number", "convexity_error": "number",
          "trust_duration_for_large_moves": "bool", "limitations": "text"}


def stress(s, accounts, moves, label):
    got = s.call("stress_accounts", accounts, BONDS, SETTLE, moves)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == COLUMNS,
                f"`stress_accounts({label})` should return a DataFrame with the columns {COLUMNS}; it returned {short(got)}.")
    return got


def compare(got, ref, label, keys=("repriced", "duration_estimate", "convexity_estimate")):
    for client_id, figures in ref.items():
        for key in keys:
            expect.close(got.loc[client_id, key], figures[key], rel=1e-5, tol=0.01,
                         what=f"stress_accounts({label}).loc['{client_id}', '{key}']")


@check("The shock's yield moves, per currency", concept="fi.duration_approximation",
       feedback="Each currency's move is its yield on the end date minus its yield on the start date, for the two-year and "
       "the ten-year columns, as decimals.")
def moves(s):
    got = s.call("scenario_moves", MARKET, "2024-08-07", "2024-11-06")
    expect.true(isinstance(got, dict) and set(got) == set(CURRENCIES),
                f"`scenario_moves(market, '2024-08-07', '2024-11-06')` should map USD, GBP, EUR and ZAR to a pair of moves; it returned {short(got)}.")
    for c in CURRENCIES:
        expect.seq_close(got[c], list(SHOCK[c]), tol=1e-12, what=f"scenario_moves(...)['{c}']")


@check("Every family repriced in the rate shock", concept="fi.duration_approximation",
       feedback="Move each bond's yield by its currency's two-year change if its last payment (at (w + k) / f years, as the "
       "engine times it) is within two years, the ten-year change from ten years, linearly in between; reprice; sum "
       "face / 100 times the change in dirty price.")
def repriced(s):
    got = stress(s, ACCOUNTS, SHOCK, "accounts, bonds, '2026-10-30', the shock")
    compare(got, REF, "the shock", keys=("repriced",))
    for client_id, figures in REF.items():
        expect.close(got.loc[client_id, "value"], figures["value"], tol=0.005, rel=1e-6, what=f"stress_accounts(...).loc['{client_id}', 'value']")


@check("Duration and convexity estimates, bond by bond", concept="fi.convexity",
       feedback="Each bond moves by its own amount, so each estimate is built position by position: -D x dy x value, plus "
       "half the convexity x dy squared x value for the second order, then summed over the account.")
def estimates(s):
    got = stress(s, ACCOUNTS, SHOCK, "the shock")
    compare(got, REF, "the shock", keys=("duration_estimate", "convexity_estimate"))


@check("FINDINGS follow from the stress", concept="fi.duration_approximation",
       feedback="The worst account is the one with the most negative repriced change as a share of its value. Its errors are "
       "each estimate minus the repriced change, as shares of value. Should a desk trust duration alone for a move this size?")
def findings(s):
    found = s.findings(FIELDS)
    ref = REF[WORST]
    expect.true(found["worst_account"] == WORST, f'FINDINGS["worst_account"] should name the account with the largest loss as a share of value.')
    expect.close(found["worst_loss"], ref["repriced"] / ref["value"], tol=1e-6, what='FINDINGS["worst_loss"]')
    expect.close(found["duration_error"], (ref["duration_estimate"] - ref["repriced"]) / ref["value"], tol=1e-5, what='FINDINGS["duration_error"]')
    expect.close(found["convexity_error"], (ref["convexity_estimate"] - ref["repriced"]) / ref["value"], tol=1e-5, what='FINDINGS["convexity_error"]')
    expect.true(found["trust_duration_for_large_moves"] is False or str(found["trust_duration_for_large_moves"]) == "False",
                'FINDINGS["trust_duration_for_large_moves"]: duration alone missed the worst loss by thirteen points of value.')


@check("The report: sections and every family's loss", concept="fi.duration_approximation",
       feedback="Write report.md from your computed figures, with Scenario, Results and Limitations sections, and each "
       "family's repriced change as a percentage of its value to at least one decimal place.")
def report(s):
    s.report(["Scenario", "Results", "Limitations"], min_words=30)
    text = open("report.md", encoding="utf-8").read()
    missing = [c for c, r in REF.items() if not (figure_appears(text, r["repriced"] / r["value"]) or figure_appears(text, -r["repriced"] / r["value"]))]
    expect.true(not missing, f"report.md does not state the repriced loss, as a share of value, for {', '.join(missing)}.")


@check("Hidden check", hidden=True, category="numerical", concept="fi.convexity",
       feedback="A hidden scenario lowers yields, more at the short end than the long, on accounts you have not seen. The "
       "repriced gain and both estimates must follow from the same rules: each bond's own move by its maturity, its own "
       "duration and convexity.")
def other_scenario(s):
    rng = np.random.default_rng(20261203)
    rows = []
    for k, currency in enumerate(CURRENCIES):
        ids = list(BONDS.loc[BONDS["currency"] == currency, "bond_id"])
        for bond_id in rng.choice(ids, size=4, replace=False):
            rows.append({"client_id": f"T{k}", "client": f"Test {currency}", "currency": currency, "bond_id": str(bond_id),
                         "face": int(rng.integers(2, 30)) * 50_000})
    accounts = pd.DataFrame(rows)
    fall = {"USD": (-0.025, -0.012), "GBP": (-0.02, -0.015), "EUR": (-0.01, -0.006), "ZAR": (-0.03, -0.02)}
    compare(stress(s, accounts, fall, "a hidden fall in yields"), reference(accounts, fall), "a hidden fall in yields")


@check("Hidden check", hidden=True, category="edge", concept="fi.duration_approximation",
       feedback="A hidden check uses another window of the same history and bonds that mature within two years, between two "
       "and ten, and beyond ten: the move must be the two-year change, a straight-line blend by maturity, and the ten-year "
       "change respectively, with the window's dates read from the file.")
def other_window(s):
    window = moves_between(MARKET, "2025-03-05", "2025-09-03")
    got = s.call("scenario_moves", MARKET, "2025-03-05", "2025-09-03")
    for c in CURRENCIES:
        expect.seq_close(got[c], list(window[c]), tol=1e-12, what=f"scenario_moves(market, '2025-03-05', '2025-09-03')['{c}']")
    accounts = pd.DataFrame({"client_id": ["Z1"] * 3 + ["Z2"] * 3, "client": ["Test GBP"] * 3 + ["Test EUR"] * 3,
                             "currency": ["GBP"] * 3 + ["EUR"] * 3,
                             "bond_id": ["VHB017", "VHB024", "VHB026", "VHB001", "VHB003", "VHB005"],
                             "face": [400_000, 300_000, 200_000, 500_000, 250_000, 150_000]})
    compare(stress(s, accounts, window, "two accounts, another window"), reference(accounts, window), "another window")
