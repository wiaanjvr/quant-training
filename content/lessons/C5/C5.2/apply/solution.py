import cvxpy as cp
import numpy as np
import pandas as pd


def max_sharpe(m, S, rf, cap=1.0):
    """Long-only, capped maximum-Sharpe weights (y-transform)."""
    y = cp.Variable(len(m))
    cp.Problem(cp.Minimize(cp.quad_form(y, cp.psd_wrap(S))), [(m - rf) @ y == 1, y >= 0, y <= cap * cp.sum(y)]).solve()
    w = np.clip(y.value / y.value.sum(), 0.0, cap)
    return w / w.sum()


def weight_path(mu, cov, rf, asset, shifts, cap=1.0):
    """Maximum-Sharpe weights, and their Sharpe ratio, as one asset's expected return is shifted."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    k = list(mu.index).index(asset)
    rows = []
    for shift in shifts:
        m = mu.to_numpy(dtype=float).copy()
        m[k] += shift
        w = max_sharpe(m, S, rf, cap)
        rows.append(np.r_[w, (w @ m - rf) / np.sqrt(w @ S @ w)])
    return pd.DataFrame(rows, index=list(shifts), columns=list(mu.index) + ["sharpe"])


def break_even(mu, S, rf, k, held_before, fund, lo, hi):
    """Smallest shift of asset k at which `fund`'s held status (weight > 1e-6) differs from held_before."""
    while hi - lo > 1e-8:
        mid = (lo + hi) / 2
        m = mu.copy()
        m[k] += mid
        if (max_sharpe(m, S, rf)[fund] > 1e-6) == held_before:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
rf = 0.03303
S, m = cov.to_numpy(), mu.to_numpy()

path = weight_path(mu, cov, rf, "HAEF", [0.0, 0.005, 0.01, 0.015, 0.02])
print(path.round(4))
base = max_sharpe(m, S, rf)
enters = break_even(m, S, rf, 1, False, 1, 0.0, 0.05)
leaves = break_even(m, S, rf, 1, True, 0, 0.0, 0.05)
raised = m.copy()
raised[1] += leaves
after = max_sharpe(raised, S, rf)


def ratio(w, means):
    return (w @ means - rf) / np.sqrt(w @ S @ w)


FINDINGS = {
    "mwei_weight": float(base[0]),
    "sharpe": float(ratio(base, m)),
    "haef_enters": float(enters),
    "mwei_leaves": float(leaves),
    "sharpe_gain": float(ratio(after, raised) - ratio(base, raised)),
    "in_standard_errors": float(leaves / 0.0234),
    "advice": "The maximum-Sharpe portfolio swaps MWEI for Halberd only if Halberd earns about 1.6 points more than we "
              "assume, well inside the uncertainty of its measured alpha, and the swap barely changes the Sharpe "
              "ratio. The weights rest on assumptions nobody can pin down this finely, so choose the equity fund on "
              "cost and conviction rather than on the optimiser.",
}
print({k: round(v, 6) if isinstance(v, float) else v for k, v in FINDINGS.items()})
