"""Every figure in C6.B1: conditions, Monte Carlo truth (closed form), the record, stress, liquidity, credit, currency."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from gen_b1 import BOND, FACE, family, positions  # noqa: E402

pos = positions()
R, V = family(pos)
w = (V / V.sum()).reindex(R.columns)
r = R @ w
reg = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(R.index)
cond = {"calm": R[reg.eq("calm")], "stressed": R[reg.isin(["bear", "high_volatility"])]}
z99 = stats.norm.ppf(0.99)
out = {"value": V.sum()}
for name, X in cond.items():
    p = X @ w
    q = np.quantile(p, 0.01)
    S = X.cov()
    mcr = S @ w / math.sqrt(w @ S @ w)
    C = X.corr().to_numpy()
    out[name] = {"days": len(X), "volatility": p.std() * math.sqrt(252), "var_hist": -q, "es_hist": -p[p <= q].mean(),
                 "var_param": z99 * p.std(), "avg_corr": C[~np.eye(len(C), dtype=bool)].mean(), "top_marginal": mcr.idxmax()}
    print(name, {k: (round(v, 5) if isinstance(v, float) else v) for k, v in out[name].items()})
Xs = cond["stressed"]
sd = Xs.std().to_numpy()
Cc = 0.5 * Xs.corr().to_numpy() + 0.5
Sc = Cc * np.outer(sd, sd)
sig_c = math.sqrt(w.to_numpy() @ Sc @ w.to_numpy())
nu = 5
scale = sig_c * math.sqrt((nu - 2) / nu)
tc = stats.t.ppf(0.99, nu)
var_t = scale * tc
es_t = scale * stats.t.pdf(tc, nu) / 0.01 * (nu + tc ** 2) / (nu - 1)
print("crisis sigma daily", round(sig_c, 6), "annual", round(sig_c * math.sqrt(252), 4), "param VaR", round(z99 * sig_c, 5),
      "t VaR", round(var_t, 5), "t ES", round(es_t, 5))


def mc(weights, cov, c, n, rng, dist="t", nu=5):
    L = np.linalg.cholesky(cov)
    Z = rng.standard_normal((n, len(weights))) @ L.T
    if dist == "t":
        Z = Z * math.sqrt((nu - 2) / nu) / np.sqrt(rng.chisquare(nu, size=(n, 1)) / nu)
    pnl = Z @ weights
    q = np.quantile(pnl, 1 - c)
    return -q, -pnl[pnl <= q].mean()


def se_t(n, c=0.99):
    a = 1 - c
    f = stats.t.pdf(tc, nu) / scale
    se_var = math.sqrt(a * (1 - a) / n) / f
    from scipy import integrate
    m2 = integrate.quad(lambda x: (x * scale) ** 2 * stats.t.pdf(x, nu), tc, np.inf)[0] / a
    var_tail = m2 - es_t ** 2
    se_es = 1.15 * math.sqrt((var_tail + (1 - a) * (es_t - var_t) ** 2) / (n * a))   # 1.15: the sweep shows the formula is 13% short for t tails
    return se_var, se_es


N = 200_000
sv, se = se_t(N)
print("SE var", sv, "SE es", se)
zs = []
for seed in range(20261201, 20261201 + 200):
    v_, e_ = mc(w.to_numpy(), Sc, 0.99, N, np.random.default_rng(seed))
    zs.append(((v_ - var_t) / sv, (e_ - es_t) / se))
zs = np.array(zs)
print("sweep max|z|", np.abs(zs).max(axis=0).round(2), "sd", zs.std(axis=0).round(2), "mean", zs.mean(axis=0).round(2))


def mc_wrong(weights, cov, c, n, rng, nu=5):     # a chi-square per asset
    L = np.linalg.cholesky(cov)
    Z = rng.standard_normal((n, len(weights))) @ L.T * math.sqrt((nu - 2) / nu) / np.sqrt(rng.chisquare(nu, size=(n, len(weights))) / nu)
    pnl = Z @ weights
    q = np.quantile(pnl, 1 - c)
    return -q, -pnl[pnl <= q].mean()


vw, ew = mc_wrong(w.to_numpy(), Sc, 0.99, N, np.random.default_rng(20261201))
print("wrong per-asset chi2: z", round((vw - var_t) / sv, 1), round((ew - es_t) / se, 1))
vn, en = mc(w.to_numpy(), Sc, 0.99, N, np.random.default_rng(20261201), dist="normal")
print("normal mc", vn, "closed", z99 * sig_c, "z", (vn - z99 * sig_c) / (math.sqrt(0.01 * 0.99 / N) / (stats.norm.pdf(z99) / sig_c)))
v_, e_ = mc(w.to_numpy(), Sc, 0.99, N, np.random.default_rng(20261201))
out["crisis"] = {"volatility": sig_c * math.sqrt(252), "var_param": z99 * sig_c, "var_t": var_t, "es_t": es_t,
                 "mc_var_t_seed": v_, "mc_es_t_seed": e_, "se_var": sv, "se_es": se}

# the record
x = r.to_numpy()
f = np.array([-np.quantile(x[t - 250:t], 0.01) for t in range(250, len(x))])
e = x[250:] < -f
n, k = len(e), int(e.sum())
print("backtest days", n, "exceedances", k, "mean loss", round(-x[250:][e].mean(), 5))
print("clustering lag1 r^2", round(pd.Series(x ** 2).autocorr(1), 4), "band", round(1.96 / math.sqrt(len(x)), 4))
growth = np.cumprod(np.r_[1, 1 + x])
month = growth[21:] / growth[:-21] - 1
print("month 95%: scaled", round(-np.quantile(x, 0.05) * math.sqrt(21), 5), "direct", round(-np.quantile(month, 0.05), 5))


def dd_prob(x, threshold, days, block, n, rng):
    T = len(x)
    k = math.ceil(days / block)
    starts = rng.integers(0, T, size=(n, k))
    idx = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :days] % T
    paths = np.cumprod(np.c_[np.ones(n), 1 + x[idx]], axis=1)
    dd = (paths / np.maximum.accumulate(paths, axis=1) - 1).min(axis=1)
    return float((dd <= threshold).mean())


truth = np.mean([dd_prob(x, -0.10, 252, 21, 50_000, np.random.default_rng(s)) for s in range(1, 9)])
print("dd truth (400k paths)", round(truth, 5), "SE at 5000", round(math.sqrt(truth * (1 - truth) / 5000), 5),
      "seeded 5000", dd_prob(x, -0.10, 252, 21, 5000, np.random.default_rng(20261201)))
zz = [(dd_prob(x, -0.10, 252, 21, 5000, np.random.default_rng(s)) - truth) / math.sqrt(truth * (1 - truth) / 5000) for s in range(300, 500)]
print("dd sweep max|z|", round(np.abs(zz).max(), 2), "sd", round(np.std(zz), 2))
out["record"] = {"exceedances": k, "dd_truth": truth}

# stress, liquidity, credit, currency
ccy = pos.set_index("holding")["currency"]
fx = ref.usd_per_unit()
inb = fx.div(fx["ZAR"], axis=0)
env = ref.environment("regime_change").pivot(index="date", columns="ticker", values="close")
a_, b_ = ref.LIBRARY["regime_change"]
shares = pos[pos.kind == "share"].holding.tolist()
turn = sum(V[h] * ((env.loc[b_, h] / env.loc[a_, h]) * (inb.loc[b_, ccy[h]] / inb.loc[a_, ccy[h]]) - 1) for h in shares)
print("turn pnl", round(turn, 0), round(turn / V.sum(), 4))
vol = ref.volumes()
q = pos.set_index("holding")["quantity"]
print("WRW days", math.ceil(q["WRW"] / (0.2 * vol["WRW"].iloc[-20:].mean())), "weight", round(w["WRW"], 4))
el = ref.RATING_PD["BB"] * (V[BOND] - 0.40 * FACE)
print("bond EL", round(el, 0))
usd_exp = w[ccy[w.index] == "USD"].sum()
print("USD exposure", round(usd_exp, 4))

# part 2 and 3 figures quoted in the prose
_, k_, kp_, ip_ = None, k, None, None
p_, n_ = 0.01, n
ll = lambda c, p: c * math.log(p) if c > 0 else 0.0  # noqa: E731
lr = -2 * (ll(n_ - k, 1 - p_) + ll(k, p_) - ll(n_ - k, 1 - k / n_) - ll(k, k / n_))
print("kupiec p", round(stats.chi2.sf(lr, 1), 4))
print("21-day mean of daily returns x 21", round(x.mean() * 21, 5), "variance ratio", round(np.var(month, ddof=1) / (21 * np.var(x, ddof=1)), 3))
iid = dd_prob(x, -0.10, 252, 1, 50_000, np.random.default_rng(20261201))
print("independent days (block 1) probability", round(iid, 4), "against blocks of 21", round(truth, 4))
print("rand price of a dollar: 2025-05-15", round(inb.loc["2025-05-15", "USD"], 4), "2026-07-16", round(inb.loc["2026-07-16", "USD"], 4))
