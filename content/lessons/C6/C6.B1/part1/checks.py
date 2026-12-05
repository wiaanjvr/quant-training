import math

import numpy as np
import pandas as pd
from scipy import integrate, stats

from qcheck import check, expect, short

POS = pd.read_csv("bekker_positions.csv")
PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"])
BR = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
REG = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
FIELDS = {k: "number" for k in ("value", "calm_volatility", "calm_var", "stressed_volatility", "stressed_var", "stressed_es",
                                 "stressed_var_param", "crisis_volatility", "crisis_var_param", "crisis_var_t", "crisis_es_t")}
FIELDS["stressed_top_marginal"] = tuple(POS["holding"])
Z99 = stats.norm.ppf(0.99)


def ref_family(positions, base):
    usd = FX.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    rate = usd.div(usd[base], axis=0)
    closes = PRICES.pivot(index="date", columns="ticker", values="close")
    navs = NAV.pivot(index="date", columns="fund_id", values="nav")
    cols, vals = {}, {}
    for h, k, c, q, cv in positions[["holding", "kind", "currency", "quantity", "custodian_value"]].itertuples(index=False):
        if k == "bond":
            cols[h] = (1 + BR[h]) * (rate[c] / rate[c].shift(1)).reindex(BR.index) - 1
            vals[h] = cv
        else:
            lv = (closes[h] if k == "share" else navs[h]) * rate[c]
            cols[h] = lv / lv.shift(1) - 1
            vals[h] = q * lv.iloc[-1]
    return pd.DataFrame(cols).dropna(), pd.Series(vals)


RET, VAL = ref_family(POS, "ZAR")
W = VAL / VAL.sum()


def ref_condition(X, w):
    a = X.to_numpy()
    wv = w.reindex(X.columns).to_numpy()
    r = a @ wv
    q = np.quantile(r, 0.01)
    S = np.cov(a, rowvar=False)
    C = np.corrcoef(a, rowvar=False)
    return {"volatility": r.std(ddof=1) * math.sqrt(252), "var_hist": -q, "es_hist": -r[r <= q].mean(),
            "var_param": Z99 * r.std(ddof=1), "avg_correlation": C[~np.eye(len(C), dtype=bool)].mean(),
            "top_marginal": X.columns[int(np.argmax(S @ wv))]}


def ref_crisis(X):
    sd = X.std().to_numpy()
    return (0.5 * X.corr().to_numpy() + 0.5) * np.outer(sd, sd)


def t_truth(w, S, nu=5, n=200_000, c=0.99):
    sig = math.sqrt(w @ S @ w)
    sc = sig * math.sqrt((nu - 2) / nu)
    tc = stats.t.ppf(c, nu)
    a = 1 - c
    var, es = sc * tc, sc * stats.t.pdf(tc, nu) / a * (nu + tc ** 2) / (nu - 1)
    se_var = math.sqrt(a * (1 - a) / n) / (stats.t.pdf(tc, nu) / sc)
    m2 = integrate.quad(lambda x: (x * sc) ** 2 * stats.t.pdf(x, nu), tc, np.inf)[0] / a
    se_es = 1.15 * math.sqrt((m2 - es ** 2 + (1 - a) * (es - var) ** 2) / (n * a))
    return var, es, se_var, se_es


STRESS = RET[REG.reindex(RET.index).isin(["bear", "high_volatility"])]
CRISIS = ref_crisis(STRESS)


def compare_condition(s, X, w, label):
    got = s.call("condition_figures", X, w)
    keys = ("volatility", "var_hist", "es_hist", "var_param", "avg_correlation", "top_marginal")
    expect.true(isinstance(got, dict) and all(k in got for k in keys),
                f"`condition_figures({label})` should return a dict with {', '.join(keys)}; it returned {short(got)}.")
    ref = ref_condition(X, w)
    for k in keys[:-1]:
        expect.close(float(got[k]), float(ref[k]), rel=1e-8, what=f'condition_figures({label})["{k}"]')
    expect.equal(got["top_marginal"], ref["top_marginal"], what=f'condition_figures({label})["top_marginal"]')


@check("The trust in rand, and the calm and stressed days", concept="risk.expected_shortfall",
       feedback="Each holding's rand return on the same day's rates (the bond's own return compounded with its currency's "
       "move; here none), today's weights; then each condition's days: sample volatility, the 1% quantile and the average "
       "at or below it, z sigma, the mean off-diagonal correlation, the largest (S w)_i.")
def conditions(s):
    got = s.call("family_returns", POS, PRICES, NAV, BR, FX, "ZAR")
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`family_returns(...)` should return (returns, values); it returned {short(got)}.")
    expect.close(float(got[1].sum()), float(VAL.sum()), kind="money", what="family_returns(...)[1].sum()")
    expect.equal(len(got[0]), len(RET), what="len(family_returns(...)[0])")
    compare_condition(s, RET[REG.reindex(RET.index).eq("calm")], W, "calm days, weights")
    compare_condition(s, STRESS, W, "stressed days, weights")


@check("The crisis covariance", concept="port.correlation_instability",
       feedback="Keep the stressed days' standard deviations and move every correlation halfway to one: "
       "C = 0.5 C_stress + 0.5, covariance = sd_i sd_j C_ij, labelled by holding. A blend of correlation matrices is one.")
def crisis(s):
    got = s.call("crisis_covariance", STRESS)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(STRESS.columns),
                f"`crisis_covariance(stressed)` should be a labelled DataFrame; it is {short(got)}.")
    expect.true(np.allclose(got.to_numpy(dtype=float), CRISIS, rtol=1e-10, atol=1e-14), "crisis_covariance(stressed) differs from the reference.")


@check("The simulation agrees with the closed forms", category="numerical", concept="risk.monte_carlo_var",
       feedback="Under the normal model VaR is z sigma; under the multivariate t with one chi-square per scenario a linear "
       "portfolio is a scaled t_5, so VaR = sigma sqrt(3/5) t_5^-1(0.99). Your simulation is more than four standard errors "
       "from one of them: check the Cholesky factor, the scaling and the shared chi-square.")
def closed_forms(s):
    cov = pd.DataFrame(CRISIS, index=STRESS.columns, columns=STRESS.columns)
    w = W.reindex(cov.index).to_numpy()
    sig = math.sqrt(w @ CRISIS @ w)
    got = s.call("mc_var", W, cov, 0.99, 200_000, np.random.default_rng(20270105), dist="normal")
    se = math.sqrt(0.01 * 0.99 / 200_000) / (stats.norm.pdf(Z99) / sig)
    expect.estimate(float(got["var"]), Z99 * sig, se, what='mc_var(..., dist="normal")["var"]')
    var, es, sv, se_ = t_truth(w, CRISIS)
    got = s.call("mc_var", W, cov, 0.99, 200_000, np.random.default_rng(20270106), dist="t")
    expect.estimate(float(got["var"]), var, sv, what='mc_var(..., dist="t")["var"]')
    expect.estimate(float(got["es"]), es, se_, what='mc_var(..., dist="t")["es"]')


@check("Reproducible, from the generator it is given", category="quality", concept="se.reproducibility",
       feedback="Draw only from the rng argument (rng.standard_normal, rng.chisquare): the same seed must give the same "
       "figures and nothing may come from np.random's global state.")
def reproducible(s):
    cov = pd.DataFrame(CRISIS, index=STRESS.columns, columns=STRESS.columns)
    s.expect_reproducible("mc_var", W, cov, 0.99, 20_000)
    expect.true(not s.uses_global_random(within="mc_var"), "mc_var draws from global random state.")


@check("FINDINGS for the partners", concept="risk.coherence",
       feedback="The calm and stressed figures from condition_figures; the crisis volatility and parametric VaR from the "
       "crisis covariance; the t figures from mc_var with 200,000 scenarios and default_rng(20261201).")
def findings(s):
    f = s.findings(FIELDS)
    calm, st = ref_condition(RET[REG.reindex(RET.index).eq("calm")], W), ref_condition(STRESS, W)
    expect.close(f["value"], float(VAL.sum()), kind="money", what='FINDINGS["value"]')
    for key, value in (("calm_volatility", calm["volatility"]), ("calm_var", calm["var_hist"]), ("stressed_volatility", st["volatility"]),
                       ("stressed_var", st["var_hist"]), ("stressed_es", st["es_hist"]), ("stressed_var_param", st["var_param"])):
        expect.close(f[key], float(value), rel=1e-8, what=f'FINDINGS["{key}"]')
    w = W.reindex(STRESS.columns).to_numpy()
    sig = math.sqrt(w @ CRISIS @ w)
    expect.close(f["crisis_volatility"], sig * math.sqrt(252), rel=1e-8, what='FINDINGS["crisis_volatility"]')
    expect.close(f["crisis_var_param"], Z99 * sig, rel=1e-8, what='FINDINGS["crisis_var_param"]')
    var, es, sv, se_ = t_truth(w, CRISIS)
    expect.estimate(f["crisis_var_t"], var, sv, what='FINDINGS["crisis_var_t"]')
    expect.estimate(f["crisis_es_t"], es, se_, what='FINDINGS["crisis_es_t"]')
    expect.true(f["crisis_es_t"] >= f["crisis_var_t"], "ES is an average beyond the VaR: it cannot be smaller.")
    expect.equal(f["stressed_top_marginal"], st["top_marginal"], what='FINDINGS["stressed_top_marginal"]')


@check("Hidden check", hidden=True, category="correctness", concept="risk.marginal_contribution",
       feedback="A hidden family in another base currency, with its own bond and fund, on another set of days: your figures "
       "differ from the reference. Nothing may assume rand, the Bekkers' holdings or the regimes' dates.")
def other_family(s):
    pos = pd.DataFrame({"holding": ["BWS", "ALD", "HLD", "VHB019", "KGLD"], "kind": ["share", "share", "share", "bond", "fund"],
                        "currency": ["GBP", "USD", "EUR", "GBP", "USD"], "quantity": [50_000, 4_000, 6_000, 1_000_000, 8_000],
                        "custodian_value": [np.nan, np.nan, np.nan, 1_002_421.0, np.nan]})
    got = s.call("family_returns", pos, PRICES, NAV, BR, FX, "GBP")
    ref_r, ref_v = ref_family(pos, "GBP")
    for h in pos["holding"]:
        expect.close(float(got[0][h].std()), float(ref_r[h].std()), rel=1e-9, what="a hidden family's returns")
        expect.close(float(got[1][h]), float(ref_v[h]), rel=1e-9, what="a hidden family's values")
    w = ref_v / ref_v.sum()
    compare_condition(s, ref_r.iloc[-300:], w, "a hidden family's last 300 days")


@check("Nothing it is given changes", category="quality", concept="risk.expected_shortfall",
       feedback="Pivot, select and compute on copies; positions, prices, NAVs, bond returns and rates must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("family_returns", POS.copy(), PRICES.copy(), NAV.copy(), BR.copy(), FX.copy(), "ZAR")
