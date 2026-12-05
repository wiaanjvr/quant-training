import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BEAR = pd.read_parquet("bear_prices.parquet")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
CLOSES = PRICES.pivot(index="date", columns="ticker", values="close")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
NAMES = ["Equity", "Rates", "Sterling", "Gold"]
VOLS = np.array([0.105, 0.0059, 0.064, 0.118])
CORR = np.array([[1.0, 0.45, 0.42, -0.16], [0.45, 1.0, 0.15, -0.07], [0.42, 0.15, 1.0, -0.07], [-0.16, -0.07, -0.07, 1.0]])
COV = pd.DataFrame(CORR * np.outer(VOLS, VOLS), index=NAMES, columns=NAMES)
SENS = pd.Series({"Gold": 600_000.0, "Equity": 4_000_000.0, "Rates": -17_800_000.0, "Sterling": 2_700_000.0})


@check("A window's moves from a long price table", concept="risk.historical_scenarios",
       feedback="Pivot to dates by tickers and divide the end date's close by the start date's, minus one; the rows may come in "
       "any order and the dates as text.")
def moves(s):
    shuffled = BEAR.sample(frac=1.0, random_state=20261201)
    got = s.call("window_moves", shuffled, "2023-11-08", "2026-02-10")
    expect.true(isinstance(got, pd.Series), f"`window_moves(...)` should be a Series by ticker; it is {short(got)}.")
    bear = BEAR.copy()
    bear["date"] = bear["date"].astype(str)
    a = bear[bear["date"] == "2023-11-08"].set_index("ticker")["close"]
    b = bear[bear["date"] == "2026-02-10"].set_index("ticker")["close"]
    for t in ("BMH", "AMM", "RVD"):
        expect.close(float(got[t]), b[t] / a[t] - 1, rel=1e-12, what=f"window_moves(bear, '2023-11-08', '2026-02-10')[{t!r}]")


@check("A replay compounds a holding's move with its currency's", concept="risk.historical_scenarios",
       feedback="Each holding's P&L is V ((1 + m)(1 + x) - 1): the local move and the currency's move against the base "
       "multiply. A holding with no move, or in the base currency, keeps that part at zero.")
def replay(s):
    values = pd.Series({"A": 1_000_000.0, "B": 500_000.0, "C": 250_000.0, "BOND": 400_000.0})
    moves = pd.Series({"A": 0.10, "B": -0.30, "C": 0.05})
    ccy = pd.Series({"A": "GBP", "B": "USD", "C": "EUR", "BOND": "GBP"})
    fx = pd.Series({"GBP": -0.10, "EUR": 0.02})
    got = s.call("replay", values, moves, ccy, fx)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(values.index),
                f"`replay(...)` should be a Series in values' order; it is {short(got)}.")
    expected = [1e6 * (1.1 * 0.9 - 1), 5e5 * -0.3, 2.5e5 * (1.05 * 1.02 - 1), 4e5 * -0.1]
    expect.seq_close(list(got), expected, tol=1e-6, what="replay(values, moves, currencies, fx_moves)")


@check("Betas against the index", concept="risk.sensitivity_analysis",
       feedback="Each share's beta is the OLS slope with an intercept, Cov(r, m) / Var(m), on the dates both have a return.")
def betas(s):
    local = CLOSES[["NGB", "VRC", "BWS"]].pct_change()
    got = s.call("share_betas", local, INDEX)
    for t in local.columns:
        d = pd.concat([local[t], INDEX], axis=1).dropna().to_numpy()
        expect.close(float(got[t]), np.polyfit(d[:, 1], d[:, 0], 1)[0], rel=1e-9, what=f"share_betas(...)[{t!r}]")


@check("The most likely way to lose a third", concept="risk.reverse_stress",
       feedback="x* = -L S s / (s' S s) with s and S matched by factor name; then s' x* = -L exactly; k = L / sqrt(s' S s); "
       "the probability is the normal upper tail at k.")
def reverse(s):
    loss = 2_700_000.0
    got = s.call("reverse_stress", SENS, COV, loss)
    expect.true(isinstance(got, dict) and {"moves", "distance", "probability"} <= set(got),
                f"`reverse_stress(...)` should return a dict with moves, distance and probability; it returned {short(got)}.")
    sv = SENS.reindex(NAMES).to_numpy()
    S = COV.to_numpy()
    q = sv @ S @ sv
    for i, n in enumerate(NAMES):
        expect.close(float(got["moves"][n]), -loss * (S @ sv)[i] / q, rel=1e-9, tol=1e-12, what=f'reverse_stress(...)["moves"][{n!r}]')
    expect.close(float(got["distance"]), loss / math.sqrt(q), rel=1e-9, what='reverse_stress(...)["distance"]')
    expect.close(float(got["probability"]), stats.norm.sf(loss / math.sqrt(q)), rel=1e-6, tol=1e-300, what='reverse_stress(...)["probability"]')
    pnl = float(sum(SENS[n] * float(got["moves"][n]) for n in NAMES))
    expect.close(pnl, -loss, rel=1e-9, what="the linear P&L at the returned moves")


@check("No other move that loses as much is closer", category="numerical", concept="risk.reverse_stress",
       feedback="Among all moves with s' x = -L, the most likely minimises x' S^-1 x. Moving along any direction that keeps "
       "the loss fixed must take x further away, in standard deviations, than yours.")
def closest(s):
    loss = 1_000_000.0
    got = s.call("reverse_stress", SENS, COV, loss)
    x = got["moves"].reindex(NAMES).to_numpy(dtype=float)
    Sinv = np.linalg.inv(COV.to_numpy())
    sv = SENS.reindex(NAMES).to_numpy()
    base = x @ Sinv @ x
    expect.close(math.sqrt(base), float(got["distance"]), rel=1e-7, what="sqrt(x' S^-1 x) at your moves against your distance")
    rng = np.random.default_rng(20261201)
    for _ in range(20):
        d = rng.normal(size=4)
        d -= sv * (sv @ d) / (sv @ sv)               # keep the loss fixed
        y = x + 0.01 * d / np.abs(d).max() * np.abs(x).max()
        expect.true(y @ Sinv @ y > base, "A move with the same loss was found closer than yours: the moves are not the most likely ones.")


@check("A broken crisis matrix, repaired", category="edge", concept="la.nearest_psd",
       feedback="Clip the eigenvalues at the floor, rebuild V diag(lambda) V', then divide entry (i, j) by sqrt(B_ii B_jj). A "
       "matrix that is already a valid correlation matrix comes back (almost) unchanged; labels are kept.")
def repair(s):
    C = pd.DataFrame(CORR.copy(), index=NAMES, columns=NAMES)
    C.loc["Equity", "Rates"] = C.loc["Rates", "Equity"] = -0.5
    C.loc["Equity", "Sterling"] = C.loc["Sterling", "Equity"] = 0.8
    C.loc["Rates", "Sterling"] = C.loc["Sterling", "Rates"] = 0.5
    got = s.call("repair_correlation", C)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == NAMES and list(got.columns) == NAMES,
                f"`repair_correlation(a DataFrame)` should return a labelled DataFrame; it returned {short(got)}.")
    A = got.to_numpy(dtype=float)
    expect.true(np.allclose(np.diag(A), 1.0, atol=1e-12), "The repaired matrix must have ones on its diagonal.")
    expect.true(np.allclose(A, A.T, atol=1e-12), "The repaired matrix must be symmetric.")
    expect.true(np.linalg.eigvalsh(A).min() > -1e-10, "The repaired matrix still has a negative eigenvalue.")
    vals, vecs = np.linalg.eigh(C.to_numpy())
    B = vecs @ np.diag(np.maximum(vals, 1e-6)) @ vecs.T
    ref = B / np.sqrt(np.outer(np.diag(B), np.diag(B)))
    expect.close(float(A[0, 1]), float(ref[0, 1]), tol=1e-9, what="repair_correlation(C).loc['Equity', 'Rates']")
    fine = s.call("repair_correlation", CORR)
    expect.true(np.allclose(np.asarray(fine, dtype=float), CORR, atol=1e-6), "A valid correlation matrix should come back unchanged.")


@check("Nothing it is given changes", category="quality", concept="port.correlation_instability",
       feedback="Reindex, map and pivot copies; the values, moves, currencies, covariance and matrices must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("replay", pd.Series({"A": 1.0, "B": 2.0}), pd.Series({"A": 0.1}), pd.Series({"A": "GBP", "B": "USD"}),
                         pd.Series({"GBP": -0.1}))
    s.expect_no_mutation("reverse_stress", SENS.copy(), COV.copy(), 1_000_000.0)
    s.expect_no_mutation("repair_correlation", pd.DataFrame(CORR, index=NAMES, columns=NAMES))
