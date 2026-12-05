# Explore: mean-variance optimisation on the committee's assumptions. Nothing here is graded.
import cvxpy as cp
import numpy as np
import pandas as pd

delta = 4.0            # risk aversion for the utility problem
max_vol = 0.08         # the volatility ceiling for the target-volatility problem
long_only = True       # False: the closed form with only the budget constraint (short positions allowed)
cap = 0.6              # largest weight in any fund (with long_only)

funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
mu = pd.read_csv("capital_market_assumptions.csv").set_index("fund")["expected_return"].reindex(funds)
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
cov = nav[funds].pct_change().iloc[1:].cov() * 252
m, S = mu.to_numpy(), cov.to_numpy()


def show(label, w):
    print(f"{label}: " + ", ".join(f"{f} {x:6.1%}" for f, x in zip(funds, w))
          + f"  | return {w @ m:.2%}, volatility {np.sqrt(w @ S @ w):.2%}")


if long_only:
    w = cp.Variable(len(funds))
    mandate = [cp.sum(w) == 1, w >= 0, w <= cap]
    cp.Problem(cp.Maximize(m @ w - delta / 2 * cp.quad_form(w, S)), mandate).solve()
    show(f"utility, delta = {delta}", w.value)
    problem = cp.Problem(cp.Maximize(m @ w), mandate + [cp.quad_form(w, S) <= max_vol ** 2])
    problem.solve()
    if problem.status == "optimal":
        show(f"most return with volatility at most {max_vol:.1%}", w.value)
    else:
        print(f"target volatility {max_vol:.1%}: the solver reports {problem.status}")
else:
    n = len(funds)
    K = np.block([[delta * S, np.ones((n, 1))], [np.ones((1, n)), np.zeros((1, 1))]])
    show(f"budget only, delta = {delta}", np.linalg.solve(K, np.r_[m, 1.0])[:n])
