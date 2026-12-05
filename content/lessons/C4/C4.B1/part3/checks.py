import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

MODELS = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
ASSETS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FLAG = MODELS["flagship"]
FIELDS = {"compound_lead": "number", "active_arithmetic": "number", "active_low": "number", "active_high": "number",
          "volatility_drag_gap": "number", "capm_beta": "number", "capm_alpha": "number", "capm_alpha_se": "number",
          "market_part": "number", "factor_alpha": "number", "factor_alpha_se": "number", "factor_r2": "number",
          "effective_bets": "number", "skill_evidence": "bool", "explained_by_exposures": "bool",
          "lead_source": ("lower volatility", "alpha", "higher beta"), "limitations": "text"}
INTERVAL = ((-0.091117, 0.001431), (0.078538, 0.001598))


def white(y, X):
    D = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(D.T @ D, D.T @ y)
    e = y - D @ b
    inv = np.linalg.inv(D.T @ D)
    meat = (D * e[:, None]).T @ (D * e[:, None])
    return b, np.sqrt(np.diag(inv @ meat @ inv)), 1 - e @ e / ((y - y.mean()) ** 2).sum()


_d = pd.concat([FLAG, INDEX, RF], axis=1).dropna().to_numpy()
r, m, f = _d[:, 0], _d[:, 1], _d[:, 2]
n = len(r)
TOT, BTOT = np.prod(1 + r) - 1, np.prod(1 + m) - 1
GAP = (252 * m.mean() - ((1 + BTOT) ** (252 / n) - 1)) - (252 * r.mean() - ((1 + TOT) ** (252 / n) - 1))
_b, _se, _ = white(r - f, m - f)
CAPM = {"capm_beta": _b[1], "capm_alpha": 252 * _b[0], "capm_alpha_se": 252 * _se[0], "market_part": (_b[1] - 1) * 252 * (m - f).mean()}
_a = pd.concat([(FLAG - ASSETS["RF"]).rename("y"), ASSETS[["EQUITY", "BOND", "GOLD"]]], axis=1).dropna()
_fb, _fse, _fr2 = white(_a["y"].to_numpy(), _a[["EQUITY", "BOND", "GOLD"]].to_numpy())
FACT = {"factor_alpha": 252 * _fb[0], "factor_alpha_se": 252 * _fse[0], "factor_r2": _fr2}
_w = np.array([0.40, 0.15, 0.35, 0.10])
_cov = NAV[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().cov().to_numpy() * 252
_U, _lam, _ = np.linalg.svd(_cov)
_p = _lam * (_U.T @ _w) ** 2
BETS = 1 / np.sum((_p / _p.sum()) ** 2)


@check("FINDINGS: the record, both ways", concept="port.arithmetic_geometric",
       feedback="The compound lead is the difference of the two compound returns; the arithmetic active return is the "
       "mean daily difference times 252; the drag gap is the index's arithmetic-minus-geometric annual gap minus the "
       "flagship's.")
def record_figures(s):
    found = s.findings(FIELDS)
    expect.close(found["compound_lead"], TOT - BTOT, kind="numerical", what='FINDINGS["compound_lead"]')
    expect.close(found["active_arithmetic"], 252 * (r - m).mean(), kind="numerical", what='FINDINGS["active_arithmetic"]')
    expect.close(found["volatility_drag_gap"], GAP, kind="numerical", what='FINDINGS["volatility_drag_gap"]')


@check("FINDINGS: the active return's interval", category="numerical", concept="stat.confidence_intervals",
       feedback="Your active_interval with blocks of 21, 5,000 resamples, level 0.90 and np.random.default_rng(20261201).")
def interval(s):
    found = s.findings(FIELDS)
    expect.estimate(found["active_low"], INTERVAL[0][0], INTERVAL[0][1] * 1.05, what='FINDINGS["active_low"]')
    expect.estimate(found["active_high"], INTERVAL[1][0], INTERVAL[1][1] * 1.05, what='FINDINGS["active_high"]')


@check("FINDINGS: the market and the asset classes", concept="port.alpha",
       feedback="The market split against the index and the split on EQUITY, BOND and GOLD, both with White standard "
       "errors and alphas times 252.")
def decomposition(s):
    found = s.findings(FIELDS)
    for key, value in {**CAPM, **FACT}.items():
        expect.close(found[key], value, kind="numerical", what=f'FINDINGS["{key}"]')


@check("FINDINGS: the effective number of bets", concept="port.effective_bets",
       feedback="The four funds' annualised sample covariance of daily NAV returns, at the flagship's target weights, "
       "decomposed into principal components.")
def bets(s):
    found = s.findings(FIELDS)
    expect.close(found["effective_bets"], BETS, kind="numerical", what='FINDINGS["effective_bets"]')


@check("The verdict follows from the evidence", concept="port.alpha",
       feedback="Is either alpha about two standard errors from zero? Do the exposures explain almost all of the daily "
       "variation? And with a lower beta and an alpha near zero, what can have turned an arithmetic deficit into a "
       "compound lead?")
def verdict(s):
    found = s.findings(FIELDS)
    expect.true(not bool(found["skill_evidence"]), f'`FINDINGS["skill_evidence"]`: the alphas are {CAPM["capm_alpha"]:.4f} '
                f'(s.e. {CAPM["capm_alpha_se"]:.4f}) and {FACT["factor_alpha"]:.5f} (s.e. {FACT["factor_alpha_se"]:.4f}).')
    expect.true(bool(found["explained_by_exposures"]), f'`FINDINGS["explained_by_exposures"]`: the asset classes explain '
                f'{100 * FACT["factor_r2"]:.1f}% of the variation, with an alpha indistinguishable from zero.')
    expect.true(found["lead_source"] == "lower volatility", f'`FINDINGS["lead_source"]` is {found["lead_source"]!r}: beta is '
                f'{CAPM["capm_beta"]:.2f} and the volatility-drag gap {GAP:.4f}.')


@check("report.md: five sections", concept="port.estimation_error",
       feedback="Your code must write report.md with sections headed Summary, The record, The decomposition, The verdict "
       "and Limitations, each at least 30 words.")
def sections(s):
    s.report(["Summary", "The record", "The decomposition", "The verdict", "Limitations"])


@check("report.md states the figures the code computed", concept="port.contribution",
       feedback="Write each figure from the computed value: both compound returns, the arithmetic active return, the "
       "CAPM beta and the asset-class R-squared.")
def figures(s):
    s.expect_figures_reported({"the flagship's compound return": TOT, "the index's compound return": BTOT,
                               "the arithmetic active return": 252 * (r - m).mean(), "the CAPM beta": CAPM["capm_beta"],
                               "the asset-class R-squared": FACT["factor_r2"]})


@check("Hidden check", hidden=True, category="correctness", concept="stat.confidence_intervals",
       feedback="A hidden check reruns your own active_interval with the seed the brief names. Your FINDINGS did not "
       "reproduce from it: every random figure must come from a fresh default_rng(20261201), never typed in.")
def reproduces(s):
    found = s.findings(FIELDS)
    low, high = s.call("active_interval", FLAG, INDEX, 21, 5000, 0.90, rng=np.random.default_rng(20261201))
    expect.close(found["active_low"], low, tol=1e-12, what="active_low")
    expect.close(found["active_high"], high, tol=1e-12, what="active_high")


@check("Hidden check", hidden=True, category="numerical", concept="port.factor_crowding",
       feedback="A hidden check compares your effective number of bets with the one from the correlation matrix. Yours "
       "matches the correlation version: the sheet's definition decomposes the covariance matrix, so that each "
       "component's share is a share of the portfolio's variance.")
def covariance_not_correlation(s):
    found = s.findings(FIELDS)
    sd = np.sqrt(np.diag(_cov))
    corr = _cov / np.outer(sd, sd)
    U, lam, _ = np.linalg.svd(corr)
    p = lam * (U.T @ _w) ** 2
    expect.true(abs(found["effective_bets"] - 1 / np.sum((p / p.sum()) ** 2)) > 0.05, "correlation")
