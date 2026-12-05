import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect

_sec = pd.read_csv("securities.csv")
GBP = dict(zip(_sec.loc[_sec["currency"] == "GBP", "ticker"], _sec.loc[_sec["currency"] == "GBP", "sector"]))


def reference(sectors, max_position, max_sector, exclude):
    """Independent: the largest total weight by linear programme (maximise sum(w) under the caps)."""
    tickers = list(sectors)
    names = sorted(set(sectors.values()))
    A = np.array([[float(sectors[t] == k) for t in tickers] for k in names])
    bounds = [(0.0, 0.0) if t in exclude else (0.0, max_position) for t in tickers]
    return -linprog(-np.ones(len(tickers)), A_ub=A, b_ub=np.full(len(names), max_sector), bounds=bounds, method="highs").fun


@check("The Sinclair Trust's mandate", concept="opt.infeasibility",
       feedback="Each sector holds at most the smaller of its cap and the position limit times its eligible tickers; add "
       "those up. Excluded tickers count for nothing.")
def sinclair(s):
    expect.close(s.call("max_investable", GBP, 0.10, 0.25, ["BRE", "MDO"]), reference(GBP, 0.10, 0.25, ["BRE", "MDO"]),
                 tol=1e-9, what="max_investable(gbp_sectors, 0.10, 0.25, ['BRE', 'MDO'])")


@check("Other limits", concept="opt.bounds_constraints",
       feedback="When the sector cap is the tighter limit, the sector contributes its cap; when the position limit is, it "
       "contributes the limit times the count.")
def others(s):
    for args in ((GBP, 0.15, 0.30, []), (GBP, 0.05, 0.12, ["GRB"]), (GBP, 0.20, 1.0, ["BWS", "TRS", "GWC"])):
        expect.close(s.call("max_investable", *args), reference(*args), tol=1e-9, what=f"max_investable(gbp_sectors, {args[1]}, {args[2]}, {args[3]})")


@check("A sector with every ticker excluded", category="edge", concept="opt.infeasibility",
       feedback="A sector whose tickers are all excluded can hold nothing, whatever its cap.")
def empty_sector(s):
    sectors = {"A1": "Alpha", "A2": "Alpha", "B1": "Beta"}
    expect.close(s.call("max_investable", sectors, 0.5, 0.6, ["B1"]), 0.6, tol=1e-12,
                 what="max_investable({'A1': 'Alpha', 'A2': 'Alpha', 'B1': 'Beta'}, 0.5, 0.6, ['B1'])")
