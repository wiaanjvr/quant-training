import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

from qcheck import check, expect, short

Q25, Q26 = pd.read_csv("index_quotes_2025.csv"), pd.read_csv("index_quotes_2026.csv")
LEVELS = pd.read_csv("index.csv").set_index("date")["level"]
ARGS = {2025: (1211.80, 1.0, 0.043636), 2026: (1139.57, 364 / 365, 0.033952)}
FIELDS = {"vol_90_2025": "number", "vol_90_2026": "number", "atm_2025": "number", "atm_2026": "number", "skew_2025": "number",
          "skew_2026": "number", "realised_2025": "number", "realised_2026": "number", "repriced_put": "number",
          "share_from_volatility": "number", "market_forecasts_a_fall": "bool"}


def price(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return c if kind == "call" else c - math.exp(-r * T) * (F - K)


def iv(p, kind, S, K, T, r):
    return brentq(lambda v: price(kind, S, K, T, r, v) - p, 1e-6, 5.0, xtol=1e-14)


def ref_smile(q, S, T, r):
    return pd.Series([iv(p, k, S, K, T, r) for p, k, K in zip(q.price, q.kind, q.strike)], index=q.strike.to_numpy())


def near(sm, x):
    return float(sm.iloc[int(np.argmin(np.abs(sm.index.to_numpy() - x)))])


def realised(date):
    r = np.diff(np.log(LEVELS.loc[:date].to_numpy()))[-252:]
    return float(r.std(ddof=1) * math.sqrt(252))


@check("The smile of each sheet", concept="deriv.implied_vol",
       feedback="Solve every quote for its implied volatility with its own kind, strike and the sheet's index, time and rate. "
       "Index the result by strike in the sheet's order; moneyness is strike over the index.")
def smiles(s):
    for year, q in ((2025, Q25), (2026, Q26)):
        S, T, r = ARGS[year]
        got = s.call("smile", q, S, T, r)
        expect.true(isinstance(got, pd.DataFrame) and all(c in got.columns for c in ("kind", "price", "moneyness", "vol")),
                    f"`smile(...)` should return a DataFrame with kind, price, moneyness and vol; it returned {short(got)}.")
        expect.seq_close(list(got.index), list(q.strike), tol=1e-9, what=f"smile(the {year} sheet, ...).index")
        expect.seq_close(list(got["vol"]), list(ref_smile(q, S, T, r)), tol=1e-7, what=f"smile(the {year} sheet, ...)['vol']")
        expect.seq_close(list(got["moneyness"]), list(q.strike / S), tol=1e-12, what=f"smile(the {year} sheet, ...)['moneyness']")


@check("A smile on a sheet you have not seen", category="edge", concept="deriv.implied_vol",
       feedback="Nothing may depend on these two sheets: a sheet with other strikes, other prices or a single quote must give "
       "each quote's own implied volatility.")
def other(s):
    q = pd.DataFrame({"strike": [90.0, 100.0, 125.0], "kind": ["put", "call", "call"]})
    vols = [0.41, 0.33, 0.27]
    q["price"] = [price(k, 100.0, K, 0.5, 0.02, v) for k, K, v in zip(q.kind, q.strike, vols)]
    got = s.call("smile", q, 100.0, 0.5, 0.02)
    expect.seq_close(list(got["vol"]), vols, tol=1e-7, what="smile(a hidden sheet, 100.0, 0.5, 0.02)['vol']")


@check("FINDINGS: the 90% put, the money and the skew", concept="deriv.vol_smile",
       feedback="Use the strike nearest 90%, 100% and 110% of each day's index; the skew is the 90% volatility less the 110%.")
def levels(s):
    found = s.findings(FIELDS)
    for year, q in ((2025, Q25), (2026, Q26)):
        S, T, r = ARGS[year]
        sm = ref_smile(q, S, T, r)
        expect.close(found[f"vol_90_{year}"], near(sm, 0.9 * S), tol=1e-7, what=f'FINDINGS["vol_90_{year}"]')
        expect.close(found[f"atm_{year}"], near(sm, S), tol=1e-7, what=f'FINDINGS["atm_{year}"]')
        expect.close(found[f"skew_{year}"], near(sm, 0.9 * S) - near(sm, 1.1 * S), tol=1e-7, what=f'FINDINGS["skew_{year}"]')


@check("FINDINGS: realised volatility and the repricing", concept="prob.fat_tails",
       feedback="Realised: the last 252 daily log returns of the index to each date, ddof=1, times sqrt(252). Reprice today's "
       "1,026 put at last year's 90% volatility with today's index, time and rate, as a fraction of today's index.")
def realised_and_repriced(s):
    found = s.findings(FIELDS)
    expect.close(found["realised_2025"], realised("2025-10-30"), kind="numerical", what='FINDINGS["realised_2025"]')
    expect.close(found["realised_2026"], realised("2026-10-30"), kind="numerical", what='FINDINGS["realised_2026"]')
    v25 = near(ref_smile(Q25, *ARGS[2025]), 0.9 * 1211.80)
    rep = price("put", 1139.57, 1026.0, 364 / 365, 0.033952, v25) / 1139.57
    expect.close(found["repriced_put"], rep, tol=1e-7, what='FINDINGS["repriced_put"]')
    expect.close(found["share_from_volatility"], (0.06 - rep) / 0.03, tol=1e-5, what='FINDINGS["share_from_volatility"]')
    expect.true(found["market_forecasts_a_fall"] is False or str(found["market_forecasts_a_fall"]) == "False",
                'FINDINGS["market_forecasts_a_fall"]: is a higher price for protection a forecast of a fall, or a higher price for the risk of one?')


@check("Both smiles on one chart", concept="deriv.vol_smile",
       feedback="Plot each year's implied volatility against moneyness on one matplotlib chart, and give it a title.")
def chart(s):
    from qcheck import chart_title
    axes = [a for n in plt.get_fignums() for a in plt.figure(n).axes]
    ax = next((a for a in axes if len(a.lines) >= 2), None)
    expect.true(ax is not None, "No chart has two lines: draw one smile for each year.")
    expect.true(bool(chart_title(ax).strip()), "Give the chart a title.")
    xs = np.concatenate([np.asarray(line.get_xdata(), dtype=float) for line in ax.lines])
    expect.true(0.6 < xs.min() < 0.8 and 1.2 < xs.max() < 1.4, "Plot against moneyness, strike over the index, from about 0.7 to 1.3.")


@check("The smile keeps each quote's kind and price", category="edge", concept="deriv.implied_vol",
       feedback="Carry the sheet's kind and price into the smile unchanged, in the sheet's order, beside the volatility.")
def columns(s):
    got = s.call("smile", Q26, *ARGS[2026])
    expect.equal(list(got["kind"]), list(Q26.kind), what="list(smile(the 2026 sheet, ...)['kind'])")
    expect.seq_close(list(got["price"]), list(Q26.price), tol=1e-12, what="smile(the 2026 sheet, ...)['price']")


@check("The smile slopes down from the low strikes", concept="deriv.vol_smile",
       feedback="Each sheet's implied volatilities should fall as the strike rises: the skew. A flat or rising curve means the "
       "quotes were solved with the wrong kind, spot, time or rate.")
def slopes(s):
    for year, q in ((2025, Q25), (2026, Q26)):
        v = np.asarray(s.call("smile", q, *ARGS[year])["vol"], dtype=float)
        expect.true(np.all(np.diff(v) < 0), f"The {year} smile should fall from the lowest strike to the highest.")
