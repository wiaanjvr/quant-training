import numpy as np
import pandas as pd

from qcheck import check, expect, short

HOLD = pd.read_csv("venter_holdings.csv").set_index("ticker")
RET = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date").pct_change().iloc[1:]
MARKET = pd.read_csv("zar_market.csv", parse_dates=["date"]).set_index("date")["market"]
CURRENT = HOLD["value_zar"] / HOLD["value_zar"].sum()
KEYS = ("volatility", "r_squared", "idiosyncratic_vol", "effective_holdings", "effective_bets")
FIELDS = {"current_idiosyncratic": "number", "proposal_idiosyncratic": "number", "current_bets": "number",
          "proposal_bets": "number", "proposal_banks_and_miners": "number", "advice": "text"}


def reference(returns, weights, market, ppy):
    """lstsq regression and an SVD of the centred returns for the components."""
    w = weights.reindex(returns.columns).fillna(0.0).to_numpy()
    w = w / w.sum()
    x = returns.to_numpy()
    centred = x - x.mean(axis=0)
    cov = centred.T @ centred / (len(x) - 1) * ppy
    var = float(w @ cov @ w)
    port = pd.Series(x @ w, index=returns.index)
    m = market.reindex(returns.index)
    ok = m.notna()
    X = np.column_stack([np.ones(ok.sum()), m[ok]])
    coef, *_ = np.linalg.lstsq(X, port[ok].to_numpy(), rcond=None)
    resid = port[ok].to_numpy() - X @ coef
    _, sv, vt = np.linalg.svd(centred, full_matrices=False)
    lam = sv**2 / (len(x) - 1) * ppy
    shares = lam * (vt @ w) ** 2 / var
    return {"volatility": np.sqrt(var), "r_squared": coef[1] ** 2 * m[ok].var() / port[ok].var(),
            "idiosyncratic_vol": resid.std(ddof=1) * np.sqrt(ppy), "effective_holdings": 1 / np.sum(w**2),
            "effective_bets": 1 / np.sum(shares**2)}


def report(s, returns, weights, market, ppy, label):
    got = s.call("diversification_report", returns, weights, market, ppy)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`diversification_report({label})` should return a dict with {', '.join(KEYS)}, but it returned {short(got)}.")
    return got


def agrees(got, ref, label):
    for key in KEYS:
        expect.close(got[key], ref[key], rel=1e-8, what=f"diversification_report({label})['{key}']")


def factor_data(n_days, n_assets, seed, ppy_label):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2024-01-05", periods=n_days, freq="W-FRI") if ppy_label == "weekly" else pd.bdate_range("2024-01-01", periods=n_days)
    m = rng.normal(0.001, 0.02, n_days)
    sector = rng.normal(0, 0.012, (n_days, 2))
    beta = rng.uniform(0.6, 1.4, n_assets)
    load = np.zeros((n_assets, 2))
    load[: n_assets // 2, 0] = 1
    load[n_assets // 2:, 1] = 1
    r = np.outer(m, beta) + sector @ load.T + rng.normal(0, 0.03, (n_days, n_assets))
    cols = [f"S{i:02d}" for i in range(n_assets)]
    return pd.DataFrame(r, index=dates, columns=cols), pd.Series(m, index=dates)


@check("The family's portfolio today", concept="port.systematic_idiosyncratic",
       feedback="Volatility and effective bets from the annualised covariance; R-squared and idiosyncratic volatility from "
       "regressing the portfolio's own return series on the market, with an intercept; effective holdings from the weights.")
def family(s):
    agrees(report(s, RET, HOLD["value_zar"], MARKET, 12, "returns, values, market, 12"), reference(RET, CURRENT, MARKET, 12),
           "returns, values, market, 12")


@check("The proposal meets the family's constraints", concept="port.diversification",
       feedback="PROPOSAL must be a Series over the family's 45 tickers: no negative weight, none above 0.05, summing to "
       "one, and with less idiosyncratic volatility than today's portfolio.")
def proposal(s):
    p = s.var("PROPOSAL")
    expect.true(isinstance(p, pd.Series), f"`PROPOSAL` should be a pandas Series of weights, but it is {short(p)}.")
    expect.true(set(p.index) == set(HOLD.index), "`PROPOSAL` should have exactly the family's 45 tickers as its index.")
    expect.true(float(p.min()) >= -1e-12 and float(p.max()) <= 0.05 + 1e-12,
                f"Weights must lie between 0 and 0.05; yours run from {float(p.min()):.4f} to {float(p.max()):.4f}.")
    expect.close(float(p.sum()), 1.0, tol=1e-9, what="PROPOSAL.sum()")
    now = reference(RET, CURRENT, MARKET, 12)["idiosyncratic_vol"]
    new = reference(RET, p, MARKET, 12)["idiosyncratic_vol"]
    expect.true(new < now, f"Your proposal's idiosyncratic volatility is {new:.4f}, not below today's {now:.4f}.")


@check("FINDINGS reproduce both portfolios' figures", concept="port.effective_bets",
       feedback="Each figure in FINDINGS should come from your measure, run on today's weights and on PROPOSAL.")
def findings(s):
    found = s.findings(FIELDS)
    p = s.var("PROPOSAL")
    now, new = reference(RET, CURRENT, MARKET, 12), reference(RET, p, MARKET, 12)
    for key, value in (("current_idiosyncratic", now["idiosyncratic_vol"]), ("proposal_idiosyncratic", new["idiosyncratic_vol"]),
                       ("current_bets", now["effective_bets"]), ("proposal_bets", new["effective_bets"])):
        expect.close(found[key], value, rel=1e-6, what=f'FINDINGS["{key}"]')
    concentrated = HOLD["sector"].isin(["Financials", "Materials"])
    expect.close(found["proposal_banks_and_miners"], float(p[concentrated[concentrated].index].sum()), tol=1e-9,
                 what='FINDINGS["proposal_banks_and_miners"]')


@check("Weights in another order, and amounts instead of weights", category="edge", concept="port.diversification",
       feedback="Match weights to columns by name and scale them to sum to one: rand amounts in any order give the same report.")
def order(s):
    shuffled = HOLD["value_zar"].sample(frac=1.0, random_state=9)
    agrees(report(s, RET, shuffled, MARKET, 12, "returns, shuffled_values, market, 12"), reference(RET, CURRENT, MARKET, 12),
           "returns, shuffled_values, market, 12")


@check("Nothing passed in is changed", category="quality", concept="port.diversification",
       feedback="Scale, align and join into new objects; never write into the caller's weights or returns.")
def no_mutation(s):
    s.expect_no_mutation("diversification_report", RET.copy(), HOLD["value_zar"].copy(), MARKET.copy(), 12)


@check("Hidden check", hidden=True, category="correctness", concept="port.systematic_idiosyncratic",
       feedback="A hidden portfolio of weekly returns with two sector groups is measured with 52 periods a year. Annualise "
       "every figure with the periods_per_year you are given, not with 12.")
def weekly(s):
    r, m = factor_data(150, 12, 20261228, "weekly")
    w = pd.Series(np.linspace(1, 2, 12), index=r.columns)
    agrees(report(s, r, w, m, 52, "hidden weekly data"), reference(r, w, m, 52), "hidden weekly data")


@check("Hidden check", hidden=True, category="edge", concept="port.effective_bets",
       feedback="A hidden portfolio holds a single asset among many. It has one effective holding; its volatility, "
       "R-squared and idiosyncratic volatility are that asset's own, and its variance is still split across the "
       "components of the whole covariance matrix. Assets without a weight count as zero, not as missing.")
def single(s):
    r, m = factor_data(120, 8, 20261229, "daily")
    w = pd.Series({"S03": 1.0})
    got = report(s, r, w, m, 52, "hidden single holding")
    agrees(got, reference(r, w, m, 52), "hidden single holding")
    expect.true(abs(got["effective_holdings"] - 1) < 1e-9, "A single holding should give one effective holding.")


@check("Hidden check", hidden=True, category="edge", concept="fin.indices",
       feedback="In a hidden case the market series covers a longer period than the returns and arrives unsorted. The "
       "regression must use only the dates the two share, matched by date.")
def market_dates(s):
    r, m = factor_data(130, 10, 20261230, "weekly")
    longer = pd.concat([m, pd.Series([0.01, -0.02, 0.005], index=pd.date_range("2023-11-03", periods=3, freq="W-FRI"))])
    w = pd.Series(1.0, index=r.columns[:7])
    agrees(report(s, r, w, longer.sample(frac=1.0, random_state=2), 52, "hidden market"), reference(r, w, m, 52), "hidden market")
