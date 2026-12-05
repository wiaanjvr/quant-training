import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

POS = pd.read_csv("iyer_positions.csv")
CLOSES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FXL = pd.read_csv("fx_rates.csv", parse_dates=["date"])
USD = FXL.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
BONDS = pd.read_csv("bonds.csv").set_index("bond_id")
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
LIBRARY = ("bear", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis")
FIELDS = {"worst_environment": LIBRARY, "worst_quarter_pnl": "number", "worst_year_pnl": "number",
          "third_within_a_year": "bool", "k_crisis": "number", "crisis_equity": "number"}
CCY = POS.set_index("holding")["currency"]
KIND = POS.set_index("holding")["kind"]
LAST = pd.Timestamp("2026-10-30")


def flows(c, f, maturity, settle="2026-10-30"):
    mat, s = pd.Timestamp(maturity), pd.Timestamp(settle)
    k, dates = 0, []
    while (d := mat - pd.DateOffset(months=12 // f * k)) > s:
        dates.append(d)
        k += 1
    dates = dates[::-1]
    w = (dates[0] - s).days / (dates[0] - d).days
    t = np.array([(w + i) / f for i in range(len(dates))])
    cf = np.full(len(dates), 100 * c / f)
    cf[-1] += 100
    return t, cf, w


def bond(h):
    b = BONDS.loc[h]
    f = int(b.coupons_per_year)
    t, cf, w = flows(b.coupon_rate, f, b.maturity_date)
    dirty = b.clean_price + 100 * b.coupon_rate / f * (1 - w)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if float((cf / (1 + mid / f) ** (f * t)).sum()) > dirty else (lo, mid)
    y = (lo + hi) / 2
    pv = cf / (1 + y / f) ** (f * t)
    return dirty, float((t * pv).sum() / dirty / (1 + y / f))


BOND = {h: bond(h) for h in KIND[KIND == "bond"].index}
VALUES = pd.Series({h: (q * CLOSES.at[LAST, h] * USD.at[LAST, c] if k == "share" else
                        q * BOND[h][0] / 100 if k == "bond" else q * NAV.at[LAST, h])
                    for h, k, c, q in POS[["holding", "kind", "currency", "quantity"]].itertuples(index=False)})
TOTAL = float(VALUES.sum())


def ref_worst(values, currencies, prices, base, days):
    """Loop over start dates (vectorised over holdings only)."""
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    closes = p.pivot(index="date", columns="ticker", values="close").sort_index()
    names = [h for h in values.index if h in closes.columns]
    rate = USD.reindex(closes.index)
    fxp = np.column_stack([(rate[currencies[h]] / rate[base]).to_numpy() for h in names])
    P = closes[names].to_numpy()
    v = values[names].to_numpy()
    best = (0, math.inf)
    for i in range(len(P) - days):
        pnl = float(v @ (P[i + days] / P[i] * fxp[i + days] / fxp[i] - 1))
        if pnl < best[1]:
            best = (i, pnl)
    return closes.index[best[0]], closes.index[best[0] + days], best[1]


def agrees(s, values, currencies, prices, base, days, label):
    got = s.call("worst_window", values, currencies, prices, FXL, base, days)
    expect.true(isinstance(got, dict) and {"start", "end", "pnl"} <= set(got),
                f"`worst_window({label})` should return a dict with start, end and pnl; it returned {short(got)}.")
    start, end, pnl = ref_worst(values, currencies, prices, base, days)
    expect.equal(pd.Timestamp(got["start"]), start, what=f'worst_window({label})["start"]')
    expect.equal(pd.Timestamp(got["end"]), end, what=f'worst_window({label})["end"]')
    expect.close(float(got["pnl"]), pnl, rel=1e-8, what=f'worst_window({label})["pnl"]')


def factors():
    c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
    ten = c[(c["currency"] == "USD") & (c["tenor"] == "10Y")].set_index("date")["yield"]
    g = pd.read_csv("commodities.csv", parse_dates=["date"])
    g = g[g["commodity"] == "gold"].set_index("date")["price_usd"]
    F = pd.concat([INDEX, ten.diff(), USD["GBP"].pct_change(), g.pct_change()], axis=1).dropna()
    F.columns = ["equity", "rates", "sterling", "gold"]
    return F


def ref_crisis(sens, vols, C, loss):
    A = np.asarray(C, float)
    lam, vec = np.linalg.eigh(A)
    if lam.min() < 0:
        B = vec @ np.diag(np.maximum(lam, 1e-6)) @ vec.T
        A = B / np.sqrt(np.outer(np.diag(B), np.diag(B)))
    S = A * np.outer(vols, vols)
    q = sens @ S @ sens
    return -loss * S @ sens / q, loss / math.sqrt(q), bool(lam.min() < 0)


@check("The trust's worst quarter in the long bear", concept="risk.historical_scenarios",
       feedback="Every window from one close to the close `days` dates later: each holding in the history moves by its "
       "closes' ratio, compounded with its currency's move against the base over the same dates; the rest are held. Return "
       "the window with the lowest P&L.")
def bear(s):
    agrees(s, VALUES, CCY, pd.read_parquet("bear_prices.parquet"), "USD", 63, "iyer, ..., bear, 'USD', 63")


@check("A valid matrix is used as it is; a broken one is repaired", concept="la.nearest_psd",
       feedback="Test the smallest eigenvalue: only a negative one needs B1.6's repair (clip at 1e-6, rebuild, unit "
       "diagonal). Covariance = vols x C x vols; then x* = -L S s / (s' S s) and k = L / sqrt(s' S s).")
def crisis_matrix(s):
    names = ["equity", "rates", "sterling", "gold"]
    sens = pd.Series({"gold": 600_000.0, "equity": 4_000_000.0, "rates": -17_800_000.0, "sterling": 2_700_000.0})
    vols = pd.Series({"equity": 0.083, "rates": 0.0047, "sterling": 0.051, "gold": 0.094})
    C = pd.DataFrame(np.eye(4), index=names, columns=names)
    C.loc["equity", "rates"] = C.loc["rates", "equity"] = 0.45
    C.loc["equity", "sterling"] = C.loc["sterling", "equity"] = 0.4
    for broken in (False, True):
        if broken:
            C.loc["equity", "rates"] = C.loc["rates", "equity"] = -0.7
            C.loc["rates", "sterling"] = C.loc["sterling", "rates"] = 0.7
            C.loc["equity", "sterling"] = C.loc["sterling", "equity"] = 0.8
        got = s.call("crisis_reverse_stress", sens, vols, C, 2_000_000.0)
        expect.true(isinstance(got, dict) and {"moves", "distance", "repaired"} <= set(got),
                    f"`crisis_reverse_stress(...)` should return a dict with moves, distance and repaired; it returned {short(got)}.")
        x, k, rep = ref_crisis(sens.reindex(names).to_numpy(), vols.reindex(names).to_numpy(), C.to_numpy(), 2_000_000.0)
        expect.equal(bool(got["repaired"]), rep, what=f"crisis_reverse_stress({'a broken' if broken else 'a valid'} matrix)['repaired']")
        expect.close(float(got["distance"]), k, rel=1e-7, what=f"crisis_reverse_stress({'a broken' if broken else 'a valid'} matrix)['distance']")
        for i, n in enumerate(names):
            expect.close(float(got["moves"][n]), x[i], rel=1e-7, tol=1e-12, what=f"crisis_reverse_stress(...)['moves'][{n!r}]")


@check("FINDINGS: the library, window by window", concept="risk.historical_scenarios",
       feedback="Search every 63-day and every 252-day window of each of the five histories with the trust's holdings (bonds "
       "and gold held). The worst environment holds the lowest 63-day window; a third within a year means some 252-day "
       "window loses a third of the trust's value or more.")
def library(s):
    found = s.findings(FIELDS)
    q = {e: ref_worst(VALUES, CCY, pd.read_parquet(f"{e}_prices.parquet"), "USD", 63)[2] for e in LIBRARY}
    y = min(ref_worst(VALUES, CCY, pd.read_parquet(f"{e}_prices.parquet"), "USD", 252)[2] for e in LIBRARY)
    worst = min(q, key=q.get)
    expect.equal(found["worst_environment"], worst, what='FINDINGS["worst_environment"]')
    expect.close(found["worst_quarter_pnl"], q[worst] / TOTAL, rel=1e-7, what='FINDINGS["worst_quarter_pnl"]')
    expect.close(found["worst_year_pnl"], y / TOTAL, rel=1e-7, what='FINDINGS["worst_year_pnl"]')
    expect.equal(bool(found["third_within_a_year"]), bool(y <= -TOTAL / 3), what='FINDINGS["third_within_a_year"]')


@check("FINDINGS: the committee's crisis", concept="risk.reverse_stress",
       feedback="Sensitivities as in the last challenge; the full-sample correlations of the four factors with the three "
       "entries the committee set; quarterly volatilities = daily standard deviation x sqrt(63); repair, then the reverse "
       "stress for a third of the value.")
def committee(s):
    found = s.findings(FIELDS)
    F = factors()
    shares = list(KIND[KIND == "share"].index)
    beta = {h: np.polyfit(*pd.concat([INDEX, CLOSES[h].pct_change()], axis=1).dropna().to_numpy().T, 1)[0] for h in shares}
    sens = np.array([sum(VALUES[h] * beta[h] for h in shares), -sum(BOND[h][1] * VALUES[h] for h in BOND),
                     VALUES[CCY == "GBP"].sum(), VALUES["KGLD"]])
    C = F.corr().to_numpy().copy()
    for (i, j), rho in {(0, 1): -0.5, (0, 2): 0.8, (1, 2): 0.5}.items():
        C[i, j] = C[j, i] = rho
    x, k, _ = ref_crisis(sens, F.std().to_numpy() * math.sqrt(63), C, TOTAL / 3)
    expect.close(found["k_crisis"], k, rel=1e-6, what='FINDINGS["k_crisis"]')
    expect.close(found["crisis_equity"], x[0], rel=1e-6, what='FINDINGS["crisis_equity"]')


@check("The note for the trustees", concept="risk.hypothetical_scenarios",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the worst "
       "quarter's loss and the crisis distance, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the worst quarter's P&L": found["worst_quarter_pnl"], "the crisis distance": found["k_crisis"]})


@check("Nothing it is given changes", category="quality", concept="port.correlation_instability",
       feedback="Pivot, reindex and repair copies; the values, prices, rates and the committee's matrix must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("worst_window", VALUES.copy(), CCY.copy(), pd.read_parquet("liquidity_crisis_prices.parquet"), FXL.copy(), "USD", 21)
    names = ["equity", "rates"]
    s.expect_no_mutation("crisis_reverse_stress", pd.Series({"equity": 1.0, "rates": -2.0}), pd.Series({"equity": 0.1, "rates": 0.01}),
                         pd.DataFrame([[1.0, 0.3], [0.3, 1.0]], index=names, columns=names), 0.5)


@check("Hidden check", hidden=True, category="edge", concept="risk.historical_scenarios",
       feedback="A hidden book in another base currency, a calm history that never had a crisis, and a short window: your "
       "worst window differs from the reference. Nothing may assume dollars, the trust's holdings, the library's windows "
       "or a window of 63 days.")
def other_book(s):
    values = pd.Series({"SLH": 300_000.0, "ALD": 250_000.0, "BWS": 150_000.0, "SBT": 200_000.0, "EUR BOND": 400_000.0})
    ccy = pd.Series({"SLH": "EUR", "ALD": "USD", "BWS": "GBP", "SBT": "EUR", "EUR BOND": "EUR"})
    agrees(s, values, ccy, pd.read_parquet("calm_bull_prices.parquet"), "EUR", 21, "a hidden euro book, calm_bull, 21 days")


@check("Hidden check", hidden=True, category="correctness", concept="risk.reverse_stress",
       feedback="A hidden committee matrix for three other factors, broken in a different way, at another loss: your moves or "
       "distance differ from the reference. Factors are matched by name, not position, and only a matrix with a negative "
       "eigenvalue is repaired.")
def other_matrix(s):
    names = ["oil", "credit", "equity"]
    C = pd.DataFrame([[1.0, 0.9, -0.2], [0.9, 1.0, 0.6], [-0.2, 0.6, 1.0]], index=names, columns=names)
    sens = pd.Series({"equity": 900_000.0, "oil": 150_000.0, "credit": -400_000.0})
    vols = pd.Series({"credit": 0.012, "equity": 0.09, "oil": 0.21})
    got = s.call("crisis_reverse_stress", sens, vols, C, 300_000.0)
    x, k, rep = ref_crisis(sens.reindex(names).to_numpy(), vols.reindex(names).to_numpy(), C.to_numpy(), 300_000.0)
    expect.close(float(got["distance"]), k, rel=1e-7, what="crisis_reverse_stress(a hidden matrix)['distance']")
    for i, n in enumerate(names):
        expect.close(float(got["moves"][n]), x[i], rel=1e-7, tol=1e-12, what="crisis_reverse_stress(a hidden matrix)['moves']")
