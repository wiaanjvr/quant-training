"""C4.5 (Modern Portfolio Theory and the efficient frontier): every figure the lesson quotes, from the frozen data.

Inputs (c4_definitions.md section 6): daily NAV returns of MWEI, HAEF, SGBE and KGLD dated 2023-11-02 to 2026-10-30;
mu = mean x 252; Sigma = sample covariance x 252; r_f = mean of the USD 3M yield on the same dates. The constrained
frontier is solved by enumerating active sets (each asset at zero, at the cap or free), an independent formulation.
Run with the sandbox interpreter. No files are written.
"""
import itertools

import numpy as np
import pandas as pd

D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
MODELS = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
          "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
          "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}


def inputs():
    nav = pd.read_csv(D + "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
    r = nav[FUNDS].pct_change().iloc[1:]
    y = pd.read_csv(D + "finance/yield_curves.csv", parse_dates=["date"])
    y3 = y[(y.currency == "USD") & (y.tenor == "3M")].set_index("date")["yield"]
    return r, r.mean() * 252, r.cov() * 252, float(y3.reindex(r.index).mean())


def closed(mu, S):
    one = np.ones(len(mu))
    a = np.linalg.solve(S, one)
    b = np.linalg.solve(S, mu)
    A, B, C = one @ a, one @ b, mu @ b
    return A, B, C, A * C - B * B


def frontier_vol(mu, S, m):
    A, B, C, Dd = closed(mu, S)
    return np.sqrt((A * m * m - 2 * B * m + C) / Dd)


def tangency(mu, S, rf):
    x = np.linalg.solve(S, mu - rf)
    return x / x.sum(), x.sum()


def constrained_min_var(mu, S, target, cap):
    """Active-set enumeration: each asset at 0, at cap or free; the free ones solve the equality-constrained problem."""
    n = len(mu)
    best = None
    for state in itertools.product((0, 1, 2), repeat=n):          # 0 at zero, 1 free, 2 at cap
        free = [i for i in range(n) if state[i] == 1]
        fixed = np.array([0.0 if state[i] == 0 else cap for i in range(n)])
        fixed[free] = 0.0
        rest_sum = 1 - fixed.sum()
        rest_ret = None if target is None else target - fixed @ mu
        if not free:
            w = fixed
        else:
            Sf = S[np.ix_(free, free)]
            # minimise 1/2 x' Sf x + x' S[free, fixed] f  s.t. 1'x = rest_sum (and mu_f'x = rest_ret)
            g = S[np.ix_(free, range(n))] @ fixed
            cons = [np.ones(len(free))] + ([] if target is None else [mu[free]])
            Aeq = np.array(cons)
            beq = np.array([rest_sum] + ([] if target is None else [rest_ret]))
            K = np.block([[Sf, Aeq.T], [Aeq, np.zeros((len(cons), len(cons)))]])
            try:
                sol = np.linalg.solve(K, np.r_[-g, beq])
            except np.linalg.LinAlgError:
                continue
            w = fixed.copy()
            w[free] = sol[: len(free)]
        if np.any(w < -1e-10) or np.any(w > cap + 1e-10) or abs(w.sum() - 1) > 1e-9:
            continue
        if target is not None and abs(w @ mu - target) > 1e-9:
            continue
        v = w @ S @ w
        if best is None or v < best[0] - 1e-15:
            best = (v, w)
    return best


if __name__ == "__main__":
    r, mu_s, S_df, rf = inputs()
    mu, S = mu_s.to_numpy(), S_df.to_numpy()
    print("n", len(r), "rf", round(rf, 5), "mu", mu_s.round(4).to_dict(), "vol", np.sqrt(np.diag(S)).round(4))
    print("corr", r.corr().round(3).to_numpy().tolist())
    A, B, C, Dd = closed(mu, S)
    gmv = np.linalg.solve(S, np.ones(4)) / A
    print("GMV", dict(zip(FUNDS, gmv.round(4))), "return", round(B / A, 5), "vol", round(1 / np.sqrt(A), 5))
    wt, den = tangency(mu, S, rf)
    st = np.sqrt((mu - rf) @ np.linalg.solve(S, mu - rf))
    print("tangency", dict(zip(FUNDS, wt.round(4))), "return", round(wt @ mu, 5), "vol", round(np.sqrt(wt @ S @ wt), 5),
          "sharpe", round(st, 4), "den", round(den, 3), "cond", round(np.linalg.cond(S), 1))
    years = len(r) / 252
    se = np.sqrt(np.diag(S)) / np.sqrt(years)
    print("SE of mu", dict(zip(FUNDS, se.round(4))), "years", round(years, 3))
    for i, f in enumerate(FUNDS):
        for sign in (+1, -1):
            m2 = mu.copy()
            m2[i] += sign * se[i]
            A2, B2, _, _ = closed(m2, S)
            w2, d2 = tangency(m2, S, rf)
            print(f"  nudge {f} {sign:+d} SE: gmv return {B2 / A2:.4f} {'tangency' if B2 / A2 > rf else 'NO TANGENCY'} "
                  f"weights {dict(zip(FUNDS, w2.round(2)))}")
    # models on the plane
    for name, wd in MODELS.items():
        w = pd.Series(wd).reindex(FUNDS).fillna(0).to_numpy()
        m, v = w @ mu, np.sqrt(w @ S @ w)
        fv = frontier_vol(mu, S, m)
        cmin = constrained_min_var(mu, S, m, 1.0)
        print(f"{name:9s} return {m:.4f} vol {v:.4f} frontier vol {fv:.4f} long-only frontier vol {np.sqrt(cmin[0]):.4f} "
              f"sharpe {(m - rf) / v:.3f}")
    # constrained: long-only, cap 0.6
    cg = constrained_min_var(mu, S, None, 0.6)
    print("long-only cap 0.6 GMV", dict(zip(FUNDS, cg[1].round(4))), "vol", round(np.sqrt(cg[0]), 5), "return", round(cg[1] @ mu, 5))
    for m in (0.045, 0.05, 0.052, 0.053, 0.054):
        c = constrained_min_var(mu, S, m, 0.6)
        print(f"  target {m}: ", None if c is None else (dict(zip(FUNDS, c[1].round(4))), round(np.sqrt(c[0]), 5)))
    print("max return with cap 0.6:", round(0.6 * np.sort(mu)[-1] + 0.4 * np.sort(mu)[-2], 5))
    # bootstrap (block) of the tangency SGBE weight and existence
    rng = np.random.default_rng(20261201)
    x = r.to_numpy()
    n = len(x)
    exists, w_sgbe = 0, []
    for _ in range(1000):
        k = -(-n // 21)
        idx = ((rng.integers(0, n, k)[:, None] + np.arange(21)) % n).ravel()[:n]
        xb = x[idx]
        mb, Sb = xb.mean(0) * 252, np.cov(xb, rowvar=False) * 252
        Ab, Bb, _, _ = closed(mb, Sb)
        if Bb / Ab > rf:
            exists += 1
            w_sgbe.append(tangency(mb, Sb, rf)[0][2])
    print("bootstrap: tangency exists in", exists / 1000, "SGBE weight quantiles", np.quantile(w_sgbe, [0.05, 0.5, 0.95]).round(2))
    # MWEF near-duplicate conditioning
    nav = pd.read_csv(D + "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
    r5 = nav[FUNDS + ["MWEF"]].pct_change().iloc[1:]
    print("cond with MWEF", round(np.linalg.cond(r5.cov().to_numpy() * 252)))
    w5, _ = tangency(r5.mean().to_numpy() * 252, r5.cov().to_numpy() * 252, rf)
    print("tangency with MWEF", dict(zip(FUNDS + ["MWEF"], w5.round(2))))
