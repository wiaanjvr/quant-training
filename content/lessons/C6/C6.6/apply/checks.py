import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

POS = pd.read_csv("reyes_montoya_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
FACTORS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]
NAMES = tuple(POS["holding"])
FIELDS = {"value": "number", "volatility": "number", "model_volatility": "number", "largest": NAMES, "second": NAMES,
          "third": NAMES, "top_three_share": "number", "equity_exposure": "number", "market_share": "number",
          "specific_share": "number", "highest_marginal": NAMES, "sgbe_marginal": "number"}
_rate = {(d, c): u for d, c, u in FX[["date", "currency", "usd_per_unit"]].itertuples(index=False)}
_close = {(d, t): p for d, t, p in PRICES[["date", "ticker", "close"]].itertuples(index=False)}
_nav = {(d, f): p for d, f, p in NAV[["date", "fund_id", "nav"]].itertuples(index=False)}
DATES = sorted(PRICES["date"].unique())


def usd(d, c):
    return 1.0 if c == "USD" else _rate[(d, c)]


def ref_inputs(positions, base):
    """Dictionaries, row by row: price in its currency x its rate / the base's rate, on the same date."""
    names = list(positions["holding"])
    level = np.array([[(_close[(d, h)] if k == "share" else _nav[(d, h)]) * usd(d, c) / usd(d, base)
                       for h, k, c in zip(positions["holding"], positions["kind"], positions["currency"])] for d in DATES])
    values = level[-1] * positions["quantity"].to_numpy(float)
    returns = pd.DataFrame(level[1:] / level[:-1] - 1, index=pd.DatetimeIndex(DATES[1:]), columns=names)
    return returns, pd.Series(values, index=names)


RET, VAL = ref_inputs(POS, "USD")
W = VAL / VAL.sum()


def ref_figures():
    S = RET.cov().to_numpy() * 252
    w = W.to_numpy()
    sigma = math.sqrt(w @ S @ w)
    marginal = S @ w / sigma
    comp = pd.Series(w * marginal, index=RET.columns)
    data = pd.concat([RET, FACTORS], axis=1).dropna()
    X = np.column_stack([np.ones(len(data)), data[FACTORS.columns].to_numpy()])
    B, d = [], []
    for name in RET.columns:
        y = data[name].to_numpy()
        coef = np.linalg.solve(X.T @ X, X.T @ y)
        B.append(coef[1:])
        d.append((y - X @ coef).var(ddof=1) * 252)
    B, d = np.array(B), np.array(d)
    Sf = np.cov(data[FACTORS.columns].to_numpy(), rowvar=False) * 252
    b = B.T @ w
    var_m = b @ Sf @ b + (w ** 2 * d).sum()
    return {"sigma": sigma, "marginal": pd.Series(marginal, index=RET.columns), "comp": comp, "b": b,
            "sigma_m": math.sqrt(var_m), "market": b[0] * (Sf @ b)[0] / var_m, "specific": (w ** 2 * d).sum() / var_m}


REF = ref_figures()


@check("The family's returns and values in dollars", concept="risk.risk_decomposition",
       feedback="Price shares at their close and funds at their NAV, each times usd_per_unit of its currency over that of the "
       "base on the same date (USD is 1). Returns start on the second date; values are the last date's level times the "
       "quantity.")
def inputs(s):
    got = s.call("portfolio_inputs", POS, PRICES, NAV, FX, "USD")
    expect.true(isinstance(got, tuple) and len(got) == 2,
                f"`portfolio_inputs(...)` should return a tuple (returns, values); it returned {short(got)}.")
    returns, values = got
    expect.true(isinstance(returns, pd.DataFrame) and list(returns.columns) == list(NAMES) and len(returns) == len(RET),
                f"returns should be a DataFrame with one column per holding in the file's order and {len(RET)} rows; it is {short(returns)}.")
    for name in ("CRA", "MWEI", "THB"):
        expect.close(float(returns[name].iloc[-1]), float(RET[name].iloc[-1]), rel=1e-9, what=f"returns[{name!r}] on the last date")
        expect.close(float(returns[name].iloc[0]), float(RET[name].iloc[0]), rel=1e-9, what=f"returns[{name!r}] on the first date")
        expect.close(float(values[name]), float(VAL[name]), rel=1e-9, what=f"values[{name!r}]")


@check("Another base currency, and a fund priced in sterling", category="edge", concept="la.covariance_matrix",
       feedback="Every price, share or fund, is converted with its own currency's rate over the base currency's rate, on the "
       "same date. A sterling fund for a euro investor needs usd_per_unit of GBP over that of EUR.")
def other_base(s):
    rows = pd.DataFrame({"holding": ["CPIT", "RVD", "KGLD"], "kind": ["fund", "share", "fund"],
                         "currency": ["GBP", "EUR", "USD"], "quantity": [400_000, 20_000, 3_000]})
    returns, values = s.call("portfolio_inputs", rows, PRICES, NAV, FX, "EUR")
    ref_r, ref_v = ref_inputs(rows, "EUR")
    for name in rows["holding"]:
        expect.close(float(returns[name].std()), float(ref_r[name].std()), rel=1e-9, what=f"returns[{name!r}].std() in euros")
        expect.close(float(values[name]), float(ref_v[name]), rel=1e-9, what=f"values[{name!r}] in euros")


@check("FINDINGS: value and the two volatilities", concept="risk.factor_risk_model",
       feedback="Weights are today's values over the total. The sample volatility uses returns.cov() x 252; the model's is "
       "sqrt(w' (B Sigma_f B' + D) w) with C4's three factors on the common dates.")
def volatility(s):
    found = s.findings(FIELDS)
    expect.close(found["value"], float(VAL.sum()), kind="money", what='FINDINGS["value"]')
    expect.close(found["volatility"], REF["sigma"], rel=1e-8, what='FINDINGS["volatility"]')
    expect.close(found["model_volatility"], REF["sigma_m"], rel=1e-8, what='FINDINGS["model_volatility"]')


@check("FINDINGS: where the risk sits", concept="risk.risk_decomposition",
       feedback="Rank the holdings by component contribution, weight x (Sigma w)_i / sigma, from the sample covariance; the "
       "top three's share is their components' sum over sigma.")
def top_three(s):
    found = s.findings(FIELDS)
    order = list(REF["comp"].sort_values(ascending=False).index[:3])
    expect.equal([found["largest"], found["second"], found["third"]], order,
                 what='[FINDINGS["largest"], FINDINGS["second"], FINDINGS["third"]]')
    expect.close(found["top_three_share"], float(REF["comp"][order].sum() / REF["sigma"]), rel=1e-8, what='FINDINGS["top_three_share"]')


@check("FINDINGS: how much is the market", concept="port.systematic_idiosyncratic",
       feedback="The exposure is B' w for EQUITY. Its share is EQUITY's component of the model's variance, "
       "b_EQ (Sigma_f b)_EQ / sigma_M^2; the specific share is sum(w^2 d) / sigma_M^2. Both are shares of the model's "
       "variance, not the sample's.")
def market(s):
    found = s.findings(FIELDS)
    expect.close(found["equity_exposure"], float(REF["b"][0]), rel=1e-8, what='FINDINGS["equity_exposure"]')
    expect.close(found["market_share"], float(REF["market"]), rel=1e-8, what='FINDINGS["market_share"]')
    expect.close(found["specific_share"], float(REF["specific"]), rel=1e-8, what='FINDINGS["specific_share"]')


@check("FINDINGS: what the next dollar does", concept="risk.marginal_contribution",
       feedback="The marginal contribution is (Sigma w)_i / sigma from the sample covariance. The highest is not the largest "
       "component: it is the holding whose extra dollar adds the most risk.")
def marginal(s):
    found = s.findings(FIELDS)
    expect.equal(found["highest_marginal"], REF["marginal"].idxmax(), what='FINDINGS["highest_marginal"]')
    expect.close(found["sgbe_marginal"], float(REF["marginal"]["SGBE"]), rel=1e-8, what='FINDINGS["sgbe_marginal"]')


@check("The note for Naledi", concept="risk.factor_risk_model",
       feedback="report.md needs Method, Results and Limitations (at least 15 words each); Results must state the sample "
       "and factor-model volatilities, written from the computed values.")
def note(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the sample volatility": found["volatility"],
                               "the factor-model volatility": found["model_volatility"]})


@check("Nothing it is given changes", category="quality", concept="la.covariance_matrix",
       feedback="Pivot and convert into new objects; the positions, prices, NAVs and rates must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("portfolio_inputs", POS.copy(), PRICES.copy(), NAV.copy(), FX.copy(), "GBP")
