import numpy as np
import pandas as pd
from scipy.optimize import minimize

from qcheck import check, expect, short

ASSETS = pd.DataFrame({
    "expected_return": [0.082, 0.072, 0.0385, 0.023],
    "income": [0.018, 0.010, 0.042, 0.002],
    "return_se": [0.060, 0.080, 0.040, 0.050],
    "trade_cost": [0.012, 0.030, 0.003, 0.008],
}, index=["MWEI", "HAEF", "SGBE", "KGLD"])
VOL = np.array([0.18, 0.16, 0.07, 0.10])
CORR = np.array([[1.0, 0.82, 0.20, 0.05],
                 [0.82, 1.0, 0.15, 0.03],
                 [0.20, 0.15, 1.0, -0.15],
                 [0.05, 0.03, -0.15, 1.0]])
COV = pd.DataFrame(np.outer(VOL, VOL) * CORR, index=ASSETS.index, columns=ASSETS.index)
CURRENT = pd.Series([0.45, 0.15, 0.30, 0.10], index=ASSETS.index)
PROFILES = {
    "trust": {"growth_weight": 0.85, "income_weight": 0.15, "risk_aversion": 0.75, "horizon": 3.0},
    "balanced": {"growth_weight": 0.60, "income_weight": 0.40, "risk_aversion": 2.0, "horizon": 2.0},
    "parents": {"growth_weight": 0.25, "income_weight": 0.75, "risk_aversion": 4.0, "horizon": 1.0},
}
MANDATE = {"max_position": 0.55, "income_floor": 0.025}
FIELDS = {"trust_mwei": "number", "balanced_income": "number", "parents_trade_cost": "number",
          "lowest_cost_profile": ("trust", "balanced", "parents"), "advice": "text"}
FEAS, OPT = 2e-4, 1e-4


def reference(assets, covariance, current, profile, mandate, kappa):
    """Independent split-trade QP solved with scipy SLSQP, not the player's formulation."""
    names = list(assets.index)
    n = len(names)
    S = covariance.loc[names, names].to_numpy(float)
    mu = assets["expected_return"].to_numpy(float) - kappa * assets["return_se"].to_numpy(float)
    income = assets["income"].to_numpy(float)
    costs = assets["trade_cost"].to_numpy(float)
    old = current.reindex(names).to_numpy(float)
    cap = float(mandate.get("max_position", 1.0))
    excluded = set(mandate.get("exclude", []))

    def objective(x):
        w, trade = x[:n], x[n:]
        score = (profile["growth_weight"] * mu @ w + profile["income_weight"] * income @ w
                 - profile["risk_aversion"] / 2 * w @ S @ w
                 - costs @ trade / profile["horizon"])
        return -score

    constraints = [
        {"type": "eq", "fun": lambda x: x[:n].sum() - 1},
        {"type": "ineq", "fun": lambda x: x[n:] - (x[:n] - old)},
        {"type": "ineq", "fun": lambda x: x[n:] + (x[:n] - old)},
    ]
    if "income_floor" in mandate:
        constraints.append({"type": "ineq", "fun": lambda x: income @ x[:n] - mandate["income_floor"]})
    bounds = [(0, 0 if name in excluded else cap) for name in names] + [(0, None)] * n
    result = minimize(objective, np.r_[old, np.zeros(n)], method="SLSQP", bounds=bounds,
                      constraints=constraints, options={"ftol": 1e-13, "maxiter": 4000})
    if not result.success:
        raise ValueError(f"infeasible reference: {result.message}")
    return result.x[:n], -float(result.fun)


def judged(s, assets=ASSETS, covariance=COV, current=CURRENT, profiles=PROFILES, mandate=MANDATE, kappa=1.0, label="family"):
    got = s.call("goal_frontier", assets, covariance, current, profiles, mandate, kappa)
    columns = ["profile", *list(assets.index), "robust_growth", "income",
               "volatility", "trade_cost", "score", "pareto"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == columns,
                f"`goal_frontier({label})` should return exactly {columns}; it returned {short(got)}.")
    expect.equal(list(got["profile"]), list(profiles), what="goal_frontier profile order")
    rows = got.set_index("profile")
    S = covariance.loc[assets.index, assets.index].to_numpy(float)
    robust = assets["expected_return"].to_numpy(float) - kappa * assets["return_se"].to_numpy(float)
    income = assets["income"].to_numpy(float)
    costs = assets["trade_cost"].to_numpy(float)
    old = current.reindex(assets.index).to_numpy(float)
    cap = float(mandate.get("max_position", 1.0))
    for name, profile in profiles.items():
        row = rows.loc[name]
        w = row[list(assets.index)].to_numpy(float)
        ref, best = reference(assets, covariance, current, profile, mandate, kappa)
        expect.true(w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS,
                    f"`goal_frontier({label})[{name!r}]` breaks the budget or position cap.")
        if "income_floor" in mandate:
            expect.true(income @ w >= mandate["income_floor"] - FEAS,
                        f"`goal_frontier({label})[{name!r}]` misses the income floor.")
        for i, ticker in enumerate(assets.index):
            if ticker in mandate.get("exclude", []):
                expect.close(w[i], 0.0, tol=FEAS, what=f"{name} excluded holding {ticker}")
        variance = float(w @ S @ w)
        trade = float(costs @ np.abs(w - old))
        score = (profile["growth_weight"] * robust @ w + profile["income_weight"] * income @ w
                 - profile["risk_aversion"] / 2 * variance - trade / profile["horizon"])
        expect.true(score >= best - OPT,
                    f"`goal_frontier({label})[{name!r}]` has score {score:.8f}; its optimum is {best:.8f}.")
        expect.close(row["robust_growth"], robust @ w, tol=1e-10, what=f"{name} robust_growth")
        expect.close(row["income"], income @ w, tol=1e-10, what=f"{name} income")
        expect.close(row["volatility"], np.sqrt(max(variance, 0.0)), tol=1e-10, what=f"{name} volatility")
        expect.close(row["trade_cost"], trade, tol=1e-10, what=f"{name} trade_cost")
        expect.close(row["score"], score, tol=1e-8, what=f"{name} score")
    return got


@check("Three labelled family profiles", concept="opt.goal_based",
       feedback="Solve one constrained problem for each profile, in the dict's order; a profile row contains the solved "
       "weights and metrics, not a hard-coded example from another case.")
def profiles(s):
    judged(s)


@check("Each scalarisation is optimal within the mandate", category="numerical", concept="opt.scalarisation",
       feedback="The growth term uses mu minus kappa times the standard error, income is a second return objective, "
       "risk aversion prices the covariance and each one-off trade cost is divided by that profile's horizon.")
def optimal(s):
    judged(s)


@check("Reported metrics reproduce from the solved weights", concept="opt.cost_aware_objective",
       feedback="Calculate robust growth, income, annual volatility, the one-off cost and the scalar score from the "
       "returned weights. Do not report the optimiser variable for one profile against another profile's weights.")
def metrics(s):
    judged(s)


@check("The returned table's Pareto flags", concept="opt.pareto",
       feedback="A row is dominated only when another has no worse robust growth or income, no greater volatility or "
       "trade cost, and is strictly better on at least one. The screen applies only to these returned profiles.")
def pareto_table(s):
    got = judged(s)
    for i, row in got.iterrows():
        dominated = any(
            j != i
            and got.loc[j, "robust_growth"] >= row["robust_growth"]
            and got.loc[j, "income"] >= row["income"]
            and got.loc[j, "volatility"] <= row["volatility"]
            and got.loc[j, "trade_cost"] <= row["trade_cost"]
            and (got.loc[j, "robust_growth"] > row["robust_growth"]
                 or got.loc[j, "income"] > row["income"]
                 or got.loc[j, "volatility"] < row["volatility"]
                 or got.loc[j, "trade_cost"] < row["trade_cost"])
            for j in got.index
        )
        expect.equal(bool(row["pareto"]), not dominated, what=f"the {row['profile']} Pareto flag")
    expect.true(got["pareto"].all(), "The three committee profiles should each survive at least one objective.")


@check("FINDINGS: Camille's profile comparison", concept="opt.goal_based",
       feedback="Use the computed three-profile table: trust-first MWEI weight, balanced income, parents-first one-off "
       "cost and the profile with the smallest trade cost. Advice must state the trade and its assumptions.")
def findings(s):
    found = s.findings(FIELDS)
    own = s.call("goal_frontier", ASSETS, COV, CURRENT, PROFILES, MANDATE, 1.0)
    own = own.set_index("profile")
    expect.close(found["trust_mwei"], float(own.loc["trust", "MWEI"]), rel=1e-6, what='FINDINGS["trust_mwei"]')
    expect.close(found["balanced_income"], float(own.loc["balanced", "income"]), rel=1e-6, what='FINDINGS["balanced_income"]')
    expect.close(found["parents_trade_cost"], float(own.loc["parents", "trade_cost"]), rel=1e-6, what='FINDINGS["parents_trade_cost"]')
    expect.equal(found["lowest_cost_profile"], str(own["trade_cost"].idxmin()), what='FINDINGS["lowest_cost_profile"]')


@check("A changed kappa and tighter mandate", category="edge", concept="opt.uncertainty_sets",
       feedback="Kappa is the radius of the box in standard-error units. A tighter cap or exclusion is part of the "
       "mandate, not a post-processing cleanup, and all profile objectives are solved again.")
def changed_case(s):
    mandate = {"max_position": 0.50, "income_floor": 0.030, "exclude": ["HAEF"]}
    one = {"balanced": PROFILES["balanced"]}
    judged(s, profiles=one, mandate=mandate, kappa=1.5, label="a tighter mandate and larger uncertainty set")


@check("Inputs remain unchanged", category="quality", concept="opt.goal_based",
       feedback="Align all Series and DataFrames by label on copies; never reorder or edit the caller's objects.")
def no_mutation(s):
    s.expect_no_mutation("goal_frontier", ASSETS.copy(), COV.copy(), CURRENT.copy(), dict(PROFILES), dict(MANDATE), 1.0)


@check("Hidden check", hidden=True, category="edge", concept="opt.mandate_constraints",
       feedback="A hidden case with a different asset order, one exclusion and a lower cap. Match every mean, covariance, "
       "cost and current weight by label, apply the exclusion as a bound and preserve profile order.")
def hidden_alignment(s):
    order = ["KGLD", "SGBE", "MWEI", "HAEF"]
    assets = ASSETS.loc[order].copy()
    covariance = COV.loc[list(reversed(ASSETS.index)), list(reversed(ASSETS.index))].copy()
    profiles = {"one": PROFILES["parents"], "two": PROFILES["trust"]}
    judged(s, assets, covariance, CURRENT.iloc[::-1], profiles,
           {"max_position": 0.48, "income_floor": 0.028, "exclude": ["HAEF"]}, 0.5, "hidden alignment")


@check("Hidden check", hidden=True, category="edge", concept="opt.mandate_constraints",
       feedback="A hidden infeasible income floor and position-cap combination: do not silently lower the floor or "
       "return a near portfolio; raise ValueError beginning 'infeasible'.")
def hidden_infeasible(s):
    mandate = {"max_position": 0.30, "income_floor": 0.045}
    expect.raises(ValueError, s.fn("goal_frontier"), ASSETS, COV, CURRENT,
                  {"one": PROFILES["balanced"]}, mandate, 1.0)
