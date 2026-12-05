import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

POS = pd.read_csv("reyes_montoya_positions.csv")
CLOSES = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
NAVS = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FACTORS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]
NAMES = tuple(POS["holding"])
FIELDS = {"predicted_change": "number", "actual_change": "number", "new_volatility": "number", "new_market_share": "number",
          "first_to_sell": NAMES}
KEYS = ("volatility", "model_volatility", "holdings", "factors", "exposures")


def _usd(c):
    return pd.Series(1.0, index=_fx.index) if c == "USD" else _fx[c]


LEVELS = pd.DataFrame({h: (CLOSES[h] if k == "share" else NAVS[h]) * _usd(c)
                       for h, k, c in zip(POS["holding"], POS["kind"], POS["currency"])})
VALUES = LEVELS.iloc[-1] * POS.set_index("holding")["quantity"]
WEIGHTS = VALUES / VALUES.sum()
RETURNS = LEVELS.pct_change().iloc[1:]
RETURNS.columns.name = None


def reference(weights, returns, factors):
    """Normal equations per holding; sample statistics written out by hand."""
    dates = returns.dropna().index.intersection(factors.dropna().index)
    R, F = returns.loc[dates].to_numpy(float), factors.loc[dates].to_numpy(float)
    n = len(dates)
    w = np.array([float(weights.get(c, 0.0)) for c in returns.columns])
    Rc = R - R.mean(axis=0)
    S = Rc.T @ Rc / (n - 1) * 252
    sigma = math.sqrt(w @ S @ w)
    marginal = S @ w / sigma
    X = np.column_stack([np.ones(n), F])
    B, d = [], []
    for j in range(R.shape[1]):
        coef = np.linalg.solve(X.T @ X, X.T @ R[:, j])
        e = R[:, j] - X @ coef
        B.append(coef[1:])
        d.append(np.sum((e - e.mean()) ** 2) / (n - 1) * 252)
    B, d = np.array(B), np.array(d)
    Fc = F - F.mean(axis=0)
    Sf = Fc.T @ Fc / (n - 1) * 252
    b = B.T @ w
    own = float((w ** 2 * d).sum())
    sigma_m = math.sqrt(b @ Sf @ b + own)
    return {"volatility": sigma, "model_volatility": sigma_m, "marginal": marginal, "component": w * marginal,
            "factors": np.r_[b * (Sf @ b) / sigma_m, own / sigma_m], "exposures": b}


def agrees(s, weights, returns, factors, label):
    got = s.call("risk_report", weights, returns, factors)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`risk_report({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(weights, returns, factors)
    expect.close(float(got["volatility"]), ref["volatility"], rel=1e-8, what=f'risk_report({label})["volatility"]')
    expect.close(float(got["model_volatility"]), ref["model_volatility"], rel=1e-8, what=f'risk_report({label})["model_volatility"]')
    table = got["holdings"]
    expect.true(isinstance(table, pd.DataFrame) and list(table.index) == list(returns.columns)
                and {"marginal", "component", "share"} <= set(table.columns),
                f'`risk_report({label})["holdings"]` should be a DataFrame indexed by the holdings with columns marginal, '
                f"component and share; it is {short(table)}.")
    for i, name in enumerate(returns.columns):
        expect.close(float(table.loc[name, "marginal"]), ref["marginal"][i], rel=1e-7, tol=1e-10,
                     what=f'risk_report({label})["holdings"].loc[{name!r}, "marginal"]')
        expect.close(float(table.loc[name, "component"]), ref["component"][i], rel=1e-7, tol=1e-10,
                     what=f'risk_report({label})["holdings"].loc[{name!r}, "component"]')
    names = list(factors.columns) + ["specific"]
    expect.true(isinstance(got["factors"], pd.Series) and list(got["factors"].index) == names,
                f'`risk_report({label})["factors"]` should be a Series indexed {names}; it is {short(got["factors"])}.')
    for name, value in zip(names, ref["factors"]):
        expect.close(float(got["factors"][name]), value, rel=1e-7, tol=1e-10, what=f'risk_report({label})["factors"][{name!r}]')
    for name, value in zip(factors.columns, ref["exposures"]):
        expect.close(float(got["exposures"][name]), value, rel=1e-7, tol=1e-10, what=f'risk_report({label})["exposures"][{name!r}]')


def ref_switch(weights, returns, sell, buy, amount):
    R = returns.dropna().to_numpy(float)
    S = np.cov(R, rowvar=False) * 252
    w = np.array([float(weights.get(c, 0.0)) for c in returns.columns])
    names = list(returns.columns)
    dw = np.zeros(len(w))
    dw[names.index(sell)] -= amount
    dw[names.index(buy)] += amount
    sigma = math.sqrt(w @ S @ w)
    after = w + dw
    return (S @ w / sigma) @ dw, math.sqrt(after @ S @ after) - sigma


@check("The family's attribution, both ways", concept="risk.risk_decomposition",
       feedback="On the common dates: marginal = (S w) / sigma and component = weight x marginal from the sample covariance; "
       "the factor split under B Sigma_f B' + D with its own volatility.")
def family(s):
    agrees(s, WEIGHTS, RETURNS, FACTORS, "family_weights, family_returns, factors")


@check("A small switch: predicted and recomputed", concept="risk.marginal_contribution",
       feedback="predicted = sum of marginal contributions times the change in weights (minus at the sale, plus at the "
       "purchase); actual = the volatility recomputed with the new weights minus the old one, both from the sample "
       "covariance.")
def small_switch(s):
    got = s.call("switch", WEIGHTS, RETURNS, "RVD", "KGLD", 0.01)
    expect.true(isinstance(got, dict) and {"predicted", "actual"} <= set(got),
                f"`switch(...)` should return a dict with 'predicted' and 'actual'; it returned {short(got)}.")
    pred, act = ref_switch(WEIGHTS, RETURNS, "RVD", "KGLD", 0.01)
    expect.close(float(got["predicted"]), pred, rel=1e-7, tol=1e-12, what='switch(w, returns, "RVD", "KGLD", 0.01)["predicted"]')
    expect.close(float(got["actual"]), act, rel=1e-6, tol=1e-12, what='switch(w, returns, "RVD", "KGLD", 0.01)["actual"]')


@check("FINDINGS: Naledi's switch", concept="risk.marginal_contribution",
       feedback="The whole switch moves both holdings' weights into SGBE at once. Predicted: marginals times that change; "
       "actual: recomputed minus old; the market's share after is EQUITY's component of the model's variance with the "
       "new weights. The first to sell is the holding whose marginal exceeds SGBE's by the most.")
def findings(s):
    found = s.findings(FIELDS)
    dw = pd.Series(0.0, index=RETURNS.columns)
    for name in ("CRA", "HLD"):
        dw[name] -= WEIGHTS[name]
        dw["SGBE"] += WEIGHTS[name]
    ref = reference(WEIGHTS, RETURNS, FACTORS)
    after = reference(WEIGHTS + dw, RETURNS, FACTORS)
    expect.close(found["predicted_change"], float(ref["marginal"] @ dw.to_numpy()), rel=1e-7, what='FINDINGS["predicted_change"]')
    expect.close(found["actual_change"], after["volatility"] - ref["volatility"], rel=1e-7, what='FINDINGS["actual_change"]')
    expect.close(found["new_volatility"], after["volatility"], rel=1e-7, what='FINDINGS["new_volatility"]')
    expect.close(found["new_market_share"], after["factors"][0] / after["model_volatility"], rel=1e-7, what='FINDINGS["new_market_share"]')
    sgbe = list(RETURNS.columns).index("SGBE")
    best = RETURNS.columns[int(np.argmax(np.where(np.arange(len(RETURNS.columns)) == sgbe, -np.inf, ref["marginal"])))]
    expect.equal(found["first_to_sell"], best, what='FINDINGS["first_to_sell"]')


@check("The note for Naledi", concept="risk.factor_risk_model",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the volatility "
       "before and after the switch, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the volatility after the switch": found["new_volatility"],
                               "the volatility before it": found["new_volatility"] - found["actual_change"]})


@check("Nothing it is given changes", category="quality", concept="la.matrix_multiplication",
       feedback="Join, reindex and fill copies; the weights, returns and factors you were given must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("risk_report", WEIGHTS.copy(), RETURNS.copy(), FACTORS.copy())
    s.expect_no_mutation("switch", WEIGHTS.copy(), RETURNS.copy(), "RVD", "SGBE", 0.02)


@check("Hidden check", hidden=True, category="edge", concept="risk.risk_decomposition",
       feedback="A hidden book with a short position in the index fund as a hedge, weights given in another order and not "
       "for every column: your figures differ from the reference. Weights are matched by name, a missing one weighs "
       "nothing, and a negative one is a hedge whose component is negative.")
def hedged_book(s):
    names = ["ALD", "BMH", "LDR", "NGB", "KMP", "MWEI", "SGBE"]
    returns = pd.concat([CLOSES[names[:5]], NAVS[["MWEI", "SGBE"]]], axis=1).pct_change().iloc[1:]
    returns.columns.name = None
    weights = pd.Series({"SGBE": 0.30, "MWEI": -0.25, "NGB": 0.30, "BMH": 0.25, "LDR": 0.20, "ALD": 0.20})
    agrees(s, weights, returns, FACTORS, "a hidden hedged book")


@check("Hidden check", hidden=True, category="correctness", concept="port.factor_models",
       feedback="A hidden market that never happened, with two factors of other names (a market return and a rate factor) "
       "and a switch into a holding not yet held: your figures differ from the reference. Nothing may assume the factors "
       "are EQUITY, BOND and GOLD, that there are three of them, or that the holding bought already has a weight.")
def other_market(s):
    env = pd.read_parquet("rate_shock_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    names = ["ABE", "ELB", "FEL", "OKG", "VRC", "WRH"]
    returns = env[env["ticker"].isin(names)].pivot(index="date", columns="ticker", values="close")[names].pct_change().iloc[1:]
    returns.columns.name = None
    market = pd.read_csv("rate_shock_market.csv", parse_dates=["date"]).set_index("date")
    factors = pd.DataFrame({"MARKET": market["index"].pct_change(), "RATES": -market["yield_usd_10y"].diff()}).iloc[1:]
    weights = pd.Series({"ABE": 0.25, "ELB": 0.20, "FEL": 0.20, "VRC": 0.20, "WRH": 0.15})
    agrees(s, weights, returns, factors, "a hidden market and factors")
    got = s.call("switch", weights, returns, "ABE", "OKG", 0.05)
    pred, act = ref_switch(weights, returns, "ABE", "OKG", 0.05)
    expect.close(float(got["predicted"]), pred, rel=1e-7, tol=1e-12, what="switch(...)['predicted'] into a holding not yet held")
    expect.close(float(got["actual"]), act, rel=1e-6, tol=1e-12, what="switch(...)['actual'] into a holding not yet held")
