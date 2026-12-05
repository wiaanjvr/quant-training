import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

QUOTES = pd.read_csv("dealer_quotes.csv")
KEYS = ["fair", "gap", "action", "convenience_yield"]


def ref(spot, quote, years, rate, income=0.0, storage=0.0, consumption=False, cost=0.0):
    fair = spot * math.exp((rate + storage - income) * years)
    gap = quote - fair
    if gap > cost * spot:
        action = "cash and carry"
    elif gap < -cost * spot and not consumption:
        action = "reverse cash and carry"
    else:
        action = "none"
    return {"fair": fair, "gap": gap, "action": action, "convenience_yield": rate + storage - income - math.log(quote / spot) / years}


def one(s, *args, **kwargs):
    got = s.call("check_quote", *args, **kwargs)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`check_quote(...)` should return a dict with {KEYS}; it returned {short(got)}.")
    return got


def compare(got, want, label):
    for key in ("fair", "gap", "convenience_yield"):
        expect.close(got[key], want[key], rel=1e-10, tol=1e-12, what=f"check_quote({label})['{key}']")
    expect.true(got["action"] == want["action"], f"`check_quote({label})['action']` is {got['action']!r}; the cost of carry says {want['action']!r}.")


FIELDS = {"trades": "number", "eur_usd_edge": "number", "brent_dec_convenience": "number", "forward_is_forecast": "bool",
          "explanation": "text"}


@check("A gold future priced above the cost of carry", concept="deriv.forward_pricing",
       feedback="Fair value is S exp((r + u - q) T). A quote above fair by more than cost x spot is sold: borrow, buy the "
       "gold, store it and deliver it at the quoted price. That is a cash and carry.")
def gold(s):
    row = QUOTES[QUOTES["instrument"] == "Gold Dec 2027 future"].iloc[0]
    args = (row.spot, row.quote, row.years, row.rate, row.income, row.storage)
    compare(one(s, *args, consumption=False, cost=row.cost), ref(*args, False, row.cost), "the gold Dec 2027 row")


@check("A currency forward below parity", concept="deriv.fx_forwards",
       feedback="For a currency, the income is the base currency's interest rate. A forward cheaper than parity by more than "
       "the cost band is bought, and the base currency is borrowed and sold today: a reverse cash and carry.")
def eur(s):
    row = QUOTES[QUOTES["instrument"] == "EUR/USD 1Y forward"].iloc[0]
    args = (row.spot, row.quote, row.years, row.rate, row.income, row.storage)
    compare(one(s, *args, consumption=False, cost=row.cost), ref(*args, False, row.cost), "the EUR/USD 1Y row")


@check("Brent below full carry is a convenience yield, not an arbitrage", category="edge", concept="deriv.forward_pricing",
       feedback="Selling oil you hold to buy it back through a cheap future means going without it: holders of a consumption "
       "good will not, so a quote below full carry is no arbitrage. The implied convenience yield is r + u - q - ln(F/S)/T.")
def brent(s):
    row = QUOTES[QUOTES["instrument"] == "Brent Dec 2027 future"].iloc[0]
    args = (row.spot, row.quote, row.years, row.rate, row.income, row.storage)
    got = one(s, *args, consumption=True, cost=row.cost)
    compare(got, ref(*args, True, row.cost), "the Brent Dec 2027 row")


@check("Quotes within trading costs are left alone", concept="deriv.forward_pricing",
       feedback="A gap smaller than cost x spot cannot be traded at a profit once the trades are paid for: the action is "
       "'none', whichever side the gap is on.")
def band(s):
    row = QUOTES[QUOTES["instrument"] == "USD/ZAR 1Y forward"].iloc[0]
    args = (row.spot, row.quote, row.years, row.rate, row.income, row.storage)
    compare(one(s, *args, consumption=False, cost=row.cost), ref(*args, False, row.cost), "the USD/ZAR 1Y row")


@check("The whole sheet and the findings", concept="deriv.forward_pricing",
       feedback="sheet_review applies check_quote to every row, treating asset 'consumption' as a consumption good, indexed by "
       "instrument in file order. FINDINGS: how many rows call for a trade, the EUR/USD 1Y edge (fair minus quote, per euro), "
       "Brent Dec 2027's implied convenience yield, and whether a forward is a forecast.")
def sheet(s):
    got = s.call("sheet_review", QUOTES)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(QUOTES["instrument"]) and list(got.columns) == KEYS,
                f"`sheet_review(quotes)` should be indexed by instrument in file order with columns {KEYS}; it returned {short(got)}.")
    refs = {r.instrument: ref(r.spot, r.quote, r.years, r.rate, r.income, r.storage, r.asset == "consumption", r.cost) for r in QUOTES.itertuples()}
    for name, want in refs.items():
        expect.true(got.loc[name, "action"] == want["action"], f"`sheet_review(quotes).loc['{name}', 'action']` is {got.loc[name, 'action']!r}; it should be {want['action']!r}.")
    found = s.findings(FIELDS)
    expect.close(found["trades"], sum(w["action"] != "none" for w in refs.values()), tol=0, what='FINDINGS["trades"]')
    expect.close(found["eur_usd_edge"], -refs["EUR/USD 1Y forward"]["gap"], rel=1e-9, what='FINDINGS["eur_usd_edge"]')
    expect.close(found["brent_dec_convenience"], refs["Brent Dec 2027 future"]["convenience_yield"], rel=1e-9, what='FINDINGS["brent_dec_convenience"]')
    expect.true(found["forward_is_forecast"] is False or str(found["forward_is_forecast"]) == "False",
                'FINDINGS["forward_is_forecast"]: does anything in the cost of carry depend on what anyone expects?')


@check("Hidden check", hidden=True, category="numerical", concept="deriv.forward_pricing",
       feedback="Hidden quotes cover each kind of asset on both sides of fair value, inside and outside the cost band. Fair value "
       "must use financing plus storage minus income, and only investment assets and currencies can be traded in reverse.")
def hidden_rows(s):
    rng = np.random.default_rng(20261206)
    for _ in range(24):
        consumption = bool(rng.integers(0, 2))
        spot, years = float(rng.uniform(20, 3000)), float(rng.uniform(0.1, 2.0))
        rate, income, storage = float(rng.uniform(0.0, 0.1)), float(rng.choice([0.0, rng.uniform(0, 0.05)])), float(rng.choice([0.0, rng.uniform(0, 0.06)]))
        cost = float(rng.choice([0.0005, 0.002]))
        fair = spot * math.exp((rate + storage - income) * years)
        quote = fair * (1 + float(rng.choice([-1, 1])) * float(rng.choice([0.2, 3.0])) * cost)
        want = ref(spot, quote, years, rate, income, storage, consumption, cost)
        compare(one(s, spot, quote, years, rate, income, storage, consumption=consumption, cost=cost), want, "a hidden quote")


@check("Hidden check", hidden=True, category="edge", concept="deriv.fx_forwards",
       feedback="With no trading costs, any gap at all is an arbitrage for an asset that can be bought and sold short; a "
       "consumption good is still only arbitraged when its quote is too high.")
def no_cost(s):
    for consumption, quote, want in ((False, 101.0, "cash and carry"), (False, 99.0, "reverse cash and carry"), (True, 99.0, "none"), (True, 103.0, "cash and carry")):
        got = one(s, 100.0, quote, 0.5, 0.0, consumption=consumption, cost=0.0)
        expect.true(got["action"] == want, f"`check_quote(100.0, {quote}, 0.5, 0.0, consumption={consumption}, cost=0.0)['action']` should be {want!r}.")
