import copy
import json
import math

import pandas as pd

from qcheck import check, expect, short

SEC = pd.read_csv("securities.csv")
PRICES = pd.read_csv("prices.csv")
FUND = pd.read_csv("fundamentals.csv")
BS = pd.read_csv("balance_sheet.csv")
with open("wren_notes_fy2025.json", encoding="utf-8") as handle:
    WREN = json.load(handle)
EV_BASE = 8116.208352272844  # part 1's base-case enterprise value for Wren, from research's own run
PRICE = 72.85
COMPS_KEYS = ["ev_ebitda_median", "ev_ebitda_price", "pe_median", "pe_price", "peers"]


def reference_bridge(ev, ticker, notes, price):
    bs = BS[(BS.ticker == ticker) & (BS.fiscal_year == notes["fiscal_year"])].iloc[0]
    equity = (ev - bs.short_term_debt_m - bs.long_term_debt_m + bs.cash_m - notes["lease_liabilities_m"]
              - notes["non_controlling_interests_m"] + notes["associates_m"])
    shares = bs.shares_year_end_m
    for o in notes["options"]:
        if o["strike"] < price:
            shares += o["number"] * (1 - o["strike"] / price)
    return float(equity), float(shares)


def median(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def reference_comps(ticker, year, date):
    sector = SEC.set_index("ticker").sector
    figures = {}
    for t in SEC.ticker:
        f = FUND[(FUND.ticker == t) & (FUND.fiscal_year == year)].iloc[0]
        cash = BS[(BS.ticker == t) & (BS.fiscal_year == year)].cash_m.iloc[0]
        close = PRICES[(PRICES.ticker == t) & (PRICES.date == date)].close.iloc[0]
        cap = close * f.shares_m
        figures[t] = dict(f=f, net_debt=f.total_debt_m - cash, ev_ebitda=(cap + f.total_debt_m - cash) / f.ebitda_m,
                          pe=cap / f.net_income_m)
    peers = sorted(t for t in figures if sector[t] == sector[ticker] and t != ticker
                   and figures[t]["f"].ebitda_m > 0 and figures[t]["f"].net_income_m > 0)
    ev_m, pe_m = median([figures[p]["ev_ebitda"] for p in peers]), median([figures[p]["pe"] for p in peers])
    me = figures[ticker]
    return {"peers": peers, "ev_ebitda_median": ev_m, "pe_median": pe_m,
            "ev_ebitda_price": (ev_m * me["f"].ebitda_m - me["net_debt"]) / me["f"].shares_m,
            "pe_price": pe_m * me["f"].net_income_m / me["f"].shares_m}


def bridge_matches(s, ev, ticker, notes, price, what):
    result = s.call("per_share", ev, ticker, copy.deepcopy(notes), BS, price)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == ["diluted_shares", "equity_value", "value_per_share"],
                f"`{what}` should return a dict with the keys equity_value, diluted_shares and value_per_share, but its "
                f"keys are {short(sorted(result))}.")
    equity, shares = reference_bridge(ev, ticker, notes, price)
    expect.close(result["equity_value"], equity, kind="money", what=f'{what}["equity_value"]')
    expect.close(result["diluted_shares"], shares, rel=1e-9, what=f'{what}["diluted_shares"]')
    expect.close(result["value_per_share"], equity / shares, rel=1e-9, what=f'{what}["value_per_share"]')


def comps_match(s, ticker, year, date, what):
    result = s.call("comps_cross_check", ticker, year, date, FUND, BS, SEC, PRICES)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == COMPS_KEYS, f"`{what}` should return a dict with the keys {', '.join(COMPS_KEYS)}, "
                f"but its keys are {short(sorted(result))}.")
    ref = reference_comps(ticker, year, date)
    expect.equal([str(p) for p in result["peers"]], ref["peers"], what=f'{what}["peers"]')
    for key in COMPS_KEYS[:-1]:
        expect.close(result[key], float(ref[key]), rel=1e-9, what=f'{what}["{key}"]')


@check("Wren's base case across the bridge: about USD 83.71 a share", concept="val.ev_bridge",
       feedback="From part 1's enterprise value take off borrowings (short- and long-term), the lease liability and "
       "the minority partner; add cash and the stake in Corrie Laboratories. Divide by year-end shares plus the "
       "dilution of the tranches struck below 72.85: the 79.00 tranche is out of the money.")
def wren_bridge(s):
    bridge_matches(s, EV_BASE, "WRH", WREN, PRICE, 'per_share(ev, "WRH", notes, balance_sheet, 72.85)')


@check("Wren's peers and the prices they imply", concept="val.relative_valuation",
       feedback="Peers: Healthcare companies other than Wren with positive FY2025 EBITDA and net income, which "
       "leaves out Elmstead (a loss at both levels) and Sable (a net loss after its impairment). The EV/EBITDA "
       "price takes Wren's net debt off the implied enterprise value before dividing by `shares_m`.")
def wren_comps(s):
    comps_match(s, "WRH", 2025, "2026-10-30", 'comps_cross_check("WRH", 2025, "2026-10-30", ...)')


@check("The bridge refuses another company's notes", category="edge", concept="val.non_operating",
       feedback="Compare the notes' ticker with the ticker asked for, and raise ValueError when they differ.")
def wrong_notes(s):
    expect.raises(ValueError, s.fn("per_share"), EV_BASE, "LKD", copy.deepcopy(WREN), BS, PRICE,
                  what='per_share(ev, "LKD", wren_notes, balance_sheet, 72.85)')


@check("Neither function changes its arguments", category="quality", concept="val.ev_bridge",
       feedback="Build merged and filtered tables as new objects, and read the notes without changing them.")
def no_mutation(s):
    s.expect_no_mutation("per_share", EV_BASE, "WRH", copy.deepcopy(WREN), BS.copy(), PRICE)
    s.expect_no_mutation("comps_cross_check", "WRH", 2025, "2026-10-30", FUND.copy(), BS.copy(), SEC.copy(), PRICES.copy())


@check("At a higher price, the 79.00 tranche dilutes too", category="edge", concept="val.dilution",
       feedback="Dilution depends on the price passed in: every tranche struck below it is exercised.")
def higher_price(s):
    bridge_matches(s, EV_BASE, "WRH", WREN, 85.0, 'per_share(ev, "WRH", notes, balance_sheet, 85.0)')


@check("Hidden check", hidden=True, concept="val.ev_bridge",
       feedback="A hidden case bridges another company with its own notes, another fiscal year and no options at all. "
       "Nothing about Wren belongs in `per_share`.")
def other_bridge(s):
    notes = {"ticker": "LKD", "fiscal_year": 2024, "lease_liabilities_m": 41.0, "non_controlling_interests_m": 0.0,
             "associates_m": 15.5, "options": []}
    bridge_matches(s, 3900.0, "LKD", notes, 70.0, "the bridge")


@check("Hidden check", hidden=True, concept="val.peer_selection",
       feedback="A hidden case cross-checks companies in other sectors, where some sector members make losses and "
       "must not be peers, and where the peers report in several currencies.")
def other_comps(s):
    comps_match(s, "ALD", 2025, "2026-10-30", "the cross-check")
    comps_match(s, "BKL", 2025, "2026-10-30", "the cross-check")


@check("Hidden check", hidden=True, category="edge", concept="val.relative_valuation",
       feedback="A hidden case runs the cross-check for an earlier fiscal year at an earlier date. The year selects "
       "the fundamentals, the cash and the peers' profitability; the date selects every close.")
def earlier(s):
    comps_match(s, "WRH", 2024, "2025-10-30", "the cross-check")
