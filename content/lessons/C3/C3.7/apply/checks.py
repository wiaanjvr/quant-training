import numpy as np
import pandas as pd

from qcheck import check, expect, short

FUND = pd.read_csv("fundamentals.csv")
BS = pd.read_csv("balance_sheet.csv")
SEC = pd.read_csv("securities.csv")
PRICES = pd.read_csv("prices.csv")


def reference_facts(year):
    """Growth and margin for each company, computed row by row."""
    out = {}
    sector = dict(zip(SEC.ticker, SEC.sector))
    for t in FUND.ticker.unique():
        now = FUND[(FUND.ticker == t) & (FUND.fiscal_year == year)].iloc[0]
        then = FUND[(FUND.ticker == t) & (FUND.fiscal_year == year - 4)].iloc[0]
        out[t] = dict(sector=sector[t], ebitda=now.ebitda_m, ni=now.net_income_m,
                      growth=(now.revenue_m / then.revenue_m) ** 0.25 - 1, margin=now.ebitda_m / now.revenue_m)
    return out


FACTS = reference_facts(2025)


def reference_peers(target, gb=0.05, mb=0.05):
    me = FACTS[target]
    return sorted(t for t, f in FACTS.items() if f["sector"] == me["sector"] and t != target and f["ebitda"] > 0
                  and f["ni"] > 0 and abs(f["growth"] - me["growth"]) <= gb and abs(f["margin"] - me["margin"]) <= mb)


def reference_table():
    rows = FUND[FUND.fiscal_year == 2025].merge(BS[BS.fiscal_year == 2025][["ticker", "cash_m"]], on="ticker") \
        .merge(SEC[["ticker", "sector", "currency"]], on="ticker").merge(PRICES[PRICES.date == "2026-10-30"][["ticker", "close"]], on="ticker")
    rows["market_cap_m"] = rows.close * rows.shares_m
    rows["enterprise_value_m"] = rows.market_cap_m + rows.total_debt_m - rows.cash_m
    rows["ev_ebitda"] = np.where((rows.ebitda_m > 0) & (rows.sector != "Financials"), rows.enterprise_value_m / rows.ebitda_m, np.nan)
    rows["pe"] = np.where(rows.net_income_m > 0, rows.market_cap_m / rows.net_income_m, np.nan)
    rows["pb"] = np.where(rows.total_equity_m > 0, rows.market_cap_m / rows.total_equity_m, np.nan)
    return rows.set_index("ticker").sort_index()[["sector", "currency", "market_cap_m", "enterprise_value_m", "ev_ebitda", "pe", "pb"]]


TABLE = reference_table()


def reference_prices(target, peers):
    me = FUND[(FUND.ticker == target) & (FUND.fiscal_year == 2025)].iloc[0]
    cash = BS[(BS.ticker == target) & (BS.fiscal_year == 2025)].cash_m.iloc[0]
    med = {c: float(np.nanmedian([TABLE.loc[p, c] for p in peers])) for c in ["ev_ebitda", "pe", "pb"]}
    return {"ev_ebitda": float((med["ev_ebitda"] * me.ebitda_m - me.total_debt_m + cash) / me.shares_m),
            "pe": float(med["pe"] * me.net_income_m / me.shares_m), "pb": float(med["pb"] * me.total_equity_m / me.shares_m)}


def peers_of(s, target, **bands):
    extra = "".join(f", {k}={v}" for k, v in bands.items())
    what = f'defensible_peers(fundamentals, securities, "{target}", 2025{extra})'
    result = s.call("defensible_peers", FUND, SEC, target, 2025, **bands)
    expect.true(isinstance(result, list), f"`{what}` should return a list of tickers, but it returned {short(result)}.")
    return [str(t) for t in result], what


def prices_of(s, target, peers):
    what = f'implied_prices(table, fundamentals, balance_sheet, "{target}", {peers}, 2025)'
    result = s.call("implied_prices", TABLE.copy(), FUND, BS, target, peers, 2025)
    expect.is_type(result, dict, what=what)
    expect.true(sorted(result) == ["ev_ebitda", "pb", "pe"],
                f"`{what}` should return a dict with the keys ev_ebitda, pe and pb, but its keys are {short(sorted(result))}.")
    return result, what


@check("Blackwater's defensible peers for FY2025 are ASE, FLM and STC", concept="val.peer_selection",
       feedback="Apply all five rules together. Growth is the compound annual rate of revenue from FY2021 to FY2025, "
       "(revenue_2025 / revenue_2021) ** (1 / 4) - 1; the margin is FY2025 EBITDA over revenue. Crestfall and "
       "Dovedale grow too slowly to pass.")
def blackwater_peers(s):
    result, what = peers_of(s, "BKL")
    expect.equal(result, ["ASE", "FLM", "STC"], what=what)


@check("A company is never its own peer", category="edge", concept="val.peer_selection",
       feedback="With wide bands the target passes its own rules trivially. Exclude it explicitly.")
def not_itself(s):
    result, what = peers_of(s, "BKL", growth_band=1.0, margin_band=1.0)
    expect.equal(result, ["ASE", "CFA", "DVR", "FLM", "STC"], what=what)


@check("The bands are the arguments, either side of the target", concept="val.multiple_drivers",
       feedback="`growth_band` and `margin_band` are distances in decimals on either side of the target's own "
       "growth and margin: `abs(peer - target) <= band`. Use the arguments, not fixed numbers.")
def bands(s):
    result, what = peers_of(s, "BKL", growth_band=0.10)
    expect.equal(result, reference_peers("BKL", gb=0.10), what=what)
    result, what = peers_of(s, "BKL", growth_band=0.01)
    expect.equal(result, [], what=what)


@check("Loss-makers never pass", category="edge", concept="val.peer_selection",
       feedback="A company with negative EBITDA or a net loss has no meaningful EV/EBITDA or P/E, so it cannot "
       "anchor a comparison. Rules 2 and 3 exclude it whatever its growth.")
def no_losses(s):
    result, what = peers_of(s, "VRC", growth_band=1.0, margin_band=1.0)
    expect.equal(result, ["ALD", "BWS", "CSM", "QLN"], what=what)


@check("When nothing passes, the answer is an empty list", category="edge", concept="val.peer_selection",
       feedback="Verity Cloud's 41% margin is more than five points above every profitable software company. "
       "Return `[]`; widening a rule after seeing the result is how peer sets stop being defensible.")
def empty(s):
    result, what = peers_of(s, "VRC")
    expect.equal(result, [], what=what)


@check("Another company: a Consumer Staples target", concept="val.peer_selection",
       feedback="The rules are relative to the target's own sector, growth and margin. Nothing about Blackwater "
       "or Industrials belongs in the function.")
def staples(s):
    result, what = peers_of(s, "OKG")
    expect.equal(result, reference_peers("OKG"), what=what)


@check("implied_prices: Blackwater from ASE, FLM and STC", concept="val.relative_valuation",
       feedback="Each price is the peers' median multiple applied to Blackwater's own FY2025 figure, per share "
       "on `shares_m`. EV/EBITDA gives an enterprise value: take off the net debt (debt less cash) before "
       "dividing. If your EV/EBITDA price is about 75.45, the net debt is still in it.")
def blackwater_prices(s):
    result, what = prices_of(s, "BKL", ["ASE", "FLM", "STC"])
    ref = reference_prices("BKL", ["ASE", "FLM", "STC"])
    for key in ["ev_ebitda", "pe", "pb"]:
        expect.close(result[key], ref[key], rel=1e-9, what=f'{what}["{key}"]')


@check("implied_prices leaves out peers without a meaningful value", category="edge", concept="ds.robust_summaries",
       feedback="Halcyon Data has no EV/EBITDA and no P/E. Its NaN must not count in those medians, but its P/B, "
       "which is meaningful, does count in that one. `Series.median()` skips NaN on its own.")
def with_nan(s):
    peers = ["ASE", "FLM", "HLD", "STC"]
    result, what = prices_of(s, "BKL", peers)
    ref = reference_prices("BKL", peers)
    for key in ["ev_ebitda", "pe", "pb"]:
        expect.close(result[key], ref[key], rel=1e-9, what=f'{what}["{key}"]')


@check("Neither function modifies its inputs", category="quality", concept="val.peer_selection",
       feedback="Compute growth and margin in new objects rather than adding columns to `fundamentals`, and "
       "select peers from the table without changing it.")
def no_mutation(s):
    s.expect_no_mutation("defensible_peers", FUND.copy(), SEC.copy(), "BKL", 2025)
    s.expect_no_mutation("implied_prices", TABLE.copy(), FUND.copy(), BS.copy(), "BKL", ["ASE", "FLM", "STC"], 2025)
