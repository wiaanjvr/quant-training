"""C5.1 (Mean-variance optimisation): every figure the lesson quotes. Inputs: c5_definitions.md section 1 (capital
market assumptions, 3-year covariance of MWEI, HAEF, SGBE, KGLD, r_f = latest USD 3M yield). Reference solutions by
closed form, active-set enumeration and bisection on delta (no cvxpy except a cross-check of the multiplier)."""
import numpy as np
import pandas as pd

from c5_common import FUNDS, MODELS, abcd, cma, enumerate_box, fund_cov, latest_yield, linprog, max_return_at_vol, utility_weights

mu, S, rf = cma().values, fund_cov().values, latest_yield()
print("cma", dict(zip(FUNDS, mu)), "rf", rf, "vols", np.sqrt(np.diag(S)).round(4))
A, B, C, D = abcd(mu, S)
print(f"B/A {B/A:.5f}  GMV vol {1/np.sqrt(A):.4f}")
for d in (2, 4, 8):
    w = utility_weights(mu, S, d)
    print(f"budget only delta {d}: {np.round(w, 3)} m {w @ mu:.4f} vol {np.sqrt(w @ S @ w):.4f}")
cap = np.full(4, 0.6)
for d in (2, 4, 8):
    w = enumerate_box(S, mu, np.zeros(4), cap, delta=d)[1]
    print(f"long-only cap 0.6 delta {d}: {np.round(w, 4)} m {w @ mu:.5f} vol {np.sqrt(w @ S @ w):.5f} U {w @ mu - d / 2 * w @ S @ w:.6f}")
mvar = enumerate_box(S, lower=np.zeros(4), upper=cap)
print("least vol with the 60% cap", np.sqrt(mvar[0]))
for v in (0.07, 0.08, 0.09):
    w = max_return_at_vol(mu, S, v, np.zeros(4), cap)
    print(f"ceiling {v}: {np.round(w, 4)} m {w @ mu:.5f}")
w8 = max_return_at_vol(mu, S, 0.08, np.zeros(4), cap)
g = S @ w8
free = w8 > 1e-9
i, j = np.where(free)[0][:2]
delta8 = (mu[i] - mu[j]) / (g[i] - g[j])
print("client delta", delta8, "return per point", delta8 * 0.08 * 0.01)
lp = linprog(-mu, A_eq=np.ones((1, 4)), b_eq=[1.0], bounds=[(0, 0.6)] * 4, method="highs")
print("max-return portfolio", lp.x, -lp.fun, np.sqrt(lp.x @ S @ lp.x))
bal = pd.Series(MODELS["balanced"]).reindex(FUNDS).fillna(0).values
print("balanced m", bal @ mu, "vol", np.sqrt(bal @ S @ bal), "implied delta (unconstrained frontier)", D / (A * (bal @ mu - B / A)))
# Master: cash and the five models' volatilities
mu5 = np.r_[mu, rf]
S5 = np.zeros((5, 5)); S5[:4, :4] = S
upper = np.r_[cap, 1.0]
for name, weights in MODELS.items():
    w = pd.Series(weights).reindex(FUNDS).fillna(0).values
    v = np.sqrt(w @ S @ w)
    e = max_return_at_vol(mu5, S5, v, np.zeros(5), upper)
    print(f"{name}: vol {v:.5f} model m {w @ mu:.5f} efficient {np.round(e, 4)} m {e @ mu5:.5f} gap {e @ mu5 - w @ mu:.5f}")
