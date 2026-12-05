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
SCENARIOS = pd.DataFrame([[-0.28, -0.25, -0.03, 0.10],
                          [-0.12, -0.10, 0.02, -0.05],
                          [0.05, 0.04, -0.08, 0.15]],
                         index=["equity sell-off", "rate reversal", "inflation break"],
                         columns=ASSETS.index)
PROFILES = {
    "trust": {"growth_weight": 0.85, "income_weight": 0.15, "risk_aversion": 0.75, "horizon": 3.0},
    "balanced": {"growth_weight": 0.60, "income_weight": 0.40, "risk_aversion": 2.0, "horizon": 2.0},
    "parents": {"growth_weight": 0.25, "income_weight": 0.75, "risk_aversion": 4.0, "horizon": 1.0},
}
MANDATE = {"max_position": 0.55, "income_floor": 0.025, "max_scenario_loss": 0.15}
FIELDS = {"trust_mwei": "number", "balanced_income": "number", "balanced_volatility": "number",
          "balanced_trade_cost": "number", "balanced_scenario_loss": "number",
          "chosen_profile": ("trust", "balanced", "parents"), "advice": "text"}
FEAS, OPT = 2e-4, 1e-4


def reference(assets, covariance, current, scenarios, profile, mandate, kappa):
    """Independent split-trade/scenario QP solved with scipy SLSQP."""
    names = list(assets.index)
    n = len(names)
    S = covariance.loc[names, names].to_numpy(float)
    robust = assets["expected_return"].to_numpy(float) - kappa * assets["return_se"].to_numpy(float)
    income = assets["income"].to_numpy(float)
    costs = assets["trade_cost"].to_numpy(float)
    old = current.reindex(names).to_numpy(float)
    cap = float(mandate.get("max_position", 1.0))
    excluded = set(mandate.get("exclude", []))

    def objective(x):
        w, trade = x[:n], x[n:]
        return -(profile["growth_weight"] * robust @ w
                 + profile["income_weight"] * income @ w
                 - profile["risk_aversion"] / 2 * w @ S @ w
                 - costs @ trade / profile["horizon"])

    constraints = [
        {"type": "eq", "fun": lambda x: x[:n].sum() - 1},
        {"type": "ineq", "fun": lambda x: x[n:] - (x[:n] - old)},
        {"type": "ineq", "fun": lambda x: x[n:] + (x[:n] - old)},
    ]
    if "income_floor" in mandate:
        constraints.append({"type": "ineq", "fun": lambda x: income @ x[:n] - mandate["income_floor"]})
    if "max_scenario_loss" in mandate:
        constraints.append({"type": "ineq",
                            "fun": lambda x: scenarios.reindex(columns=names).to_numpy(float) @ x[:n]
                            + mandate["max_scenario_loss"]})
    bounds = [(0, 0 if name in excluded else cap) for name in names] + [(0, None)] * n
    result = minimize(objective, np.r_[old, np.zeros(n)], method="SLSQP", bounds=bounds,
                      constraints=constraints, options={"ftol": 1e-13, "maxiter": 5000})
    if not result.success:
        raise ValueError(f"infeasible reference: {result.message}")
    return result.x[:n], -float(result.fun)


def judged(s, assets=ASSETS, covariance=COV, current=CURRENT, scenarios=SCENARIOS,
           profile=PROFILES["balanced"], mandate=MANDATE, kappa=1.0, label="balanced"):
    got = s.call("allocate_goal", assets, covariance, current, scenarios, profile, mandate, kappa)
    keys = {"weights", "robust_growth", "income", "volatility", "trade_cost", "score",
            "scenario_returns", "worst_scenario_loss"}
    expect.true(isinstance(got, dict) and set(got) == keys,
                f"`allocate_goal({label})` should return exactly {sorted(keys)}; it returned {short(got)}.")
    expect.true(isinstance(got["weights"], pd.Series) and list(got["weights"].index) == list(assets.index),
                f"`allocate_goal({label})['weights']` should be a Series indexed like assets.")
    expect.true(isinstance(got["scenario_returns"], pd.Series)
                and list(got["scenario_returns"].index) == list(scenarios.index),
                f"`allocate_goal({label})['scenario_returns']` should be indexed like the scenarios.")
    w = got["weights"].reindex(assets.index).to_numpy(float)
    ref, best = reference(assets, covariance, current, scenarios, profile, mandate, kappa)
    cap = float(mandate.get("max_position", 1.0))
    expect.true(w.min() >= -FEAS and w.max() <= cap + FEAS and abs(w.sum() - 1) <= FEAS,
                f"`allocate_goal({label})` breaks the budget or cap.")
    income = assets["income"].to_numpy(float)
    if "income_floor" in mandate:
        expect.true(income @ w >= mandate["income_floor"] - FEAS, f"`allocate_goal({label})` misses the income floor.")
    scenario_values = scenarios.reindex(columns=assets.index).to_numpy(float) @ w
    if "max_scenario_loss" in mandate:
        expect.true(scenario_values.min() >= -mandate["max_scenario_loss"] - FEAS,
                    f"`allocate_goal({label})` breaches the named-scenario loss limit.")
    for i, ticker in enumerate(assets.index):
        if ticker in mandate.get("exclude", []):
            expect.close(w[i], 0.0, tol=FEAS, what=f"excluded {ticker}")
    robust = assets["expected_return"].to_numpy(float) - kappa * assets["return_se"].to_numpy(float)
    S = covariance.loc[assets.index, assets.index].to_numpy(float)
    costs = assets["trade_cost"].to_numpy(float)
    old = current.reindex(assets.index).to_numpy(float)
    variance = float(w @ S @ w)
    trade = float(costs @ np.abs(w - old))
    score = (profile["growth_weight"] * robust @ w + profile["income_weight"] * income @ w
             - profile["risk_aversion"] / 2 * variance - trade / profile["horizon"])
    expect.true(score >= best - OPT, f"`allocate_goal({label})` has score {score:.8f}; the optimum is {best:.8f}.")
    expect.close(got["robust_growth"], robust @ w, tol=1e-10, what="robust_growth")
    expect.close(got["income"], income @ w, tol=1e-10, what="income")
    expect.close(got["volatility"], np.sqrt(max(variance, 0.0)), tol=1e-10, what="volatility")
    expect.close(got["trade_cost"], trade, tol=1e-10, what="trade_cost")
    expect.close(got["score"], score, tol=1e-8, what="score")
    for name, value in got["scenario_returns"].items():
        expect.close(value, scenario_values[list(scenarios.index).index(name)], tol=1e-10,
                     what=f"scenario return {name!r}")
    expect.close(got["worst_scenario_loss"], max(0.0, -scenario_values.min()), tol=1e-10,
                 what="worst_scenario_loss")
    return got


@check("The balanced allocation meets every hard goal", concept="opt.goal_based",
       feedback="The budget, long-only rule, position cap, income floor and every named-scenario row are constraints on "
       "the weights; no post-solve clipping can replace them.")
def balanced(s):
    judged(s)


@check("The scalar objective uses all five terms correctly", category="numerical", concept="opt.scalarisation",
       feedback="Robust growth uses mu - kappa x return_se, income gets its own profile weight, risk is delta/2 times "
       "variance and the one-off absolute-trade cost is divided by the holding horizon.")
def objective(s):
    judged(s)


@check("The trust profile binds the named sell-off limit", concept="opt.mandate_constraints",
       feedback="The growth preference is allowed to take as much MWEI as it can afford, but the equity sell-off row and "
       "the 55% position cap remain binding hard rules.")
def trust(s):
    got = judged(s, profile=PROFILES["trust"], label="trust")
    expect.close(got["worst_scenario_loss"], 0.15, tol=FEAS, what="trust worst scenario loss")
    expect.close(got["weights"]["MWEI"], 0.48, tol=2e-3, what="trust MWEI weight")


@check("Robustness is the given uncertainty radius", category="edge", concept="opt.uncertainty_sets",
       feedback="A box of kappa standard errors changes each expected-return input by exactly kappa x its standard "
       "error. The weights and the reported robust growth both use the same haircut.")
def uncertainty(s):
    zero = judged(s, kappa=0.0, profile=PROFILES["trust"], label="no uncertainty haircut")
    one = judged(s, kappa=1.0, profile=PROFILES["trust"], label="one-standard-error haircut")
    expect.true(one["robust_growth"] < zero["robust_growth"], "A larger box should lower the reported robust return.")


@check("The parents' plan keeps the short-horizon sale decision", category="numerical", concept="opt.cost_aware_objective",
       feedback="A one-year horizon divides the one-off trading and tax estimate by one. HAEF's high sale cost can be "
       "worth retaining even when the unconstrained target would sell it.")
def parents(s):
    got = judged(s, profile=PROFILES["parents"], label="parents")
    expect.close(got["weights"]["HAEF"], 0.15, tol=2e-3, what="parents HAEF weight")
    expect.close(got["trade_cost"], 0.00375, tol=1e-3, what="parents one-off trade cost")


@check("FINDINGS come from the three plans", concept="opt.goal_based",
       feedback="Compute all three profiles under the one mandate and build the figures from their returned metrics. "
       "The selected profile is the client's fixed choice, not the one with the highest reported number.")
def findings(s):
    found = s.findings(FIELDS)
    plans = {name: s.call("allocate_goal", ASSETS, COV, CURRENT, SCENARIOS, profile, MANDATE, 1.0)
             for name, profile in PROFILES.items()}
    expect.close(found["trust_mwei"], plans["trust"]["weights"]["MWEI"], rel=1e-6, what='FINDINGS["trust_mwei"]')
    expect.close(found["balanced_income"], plans["balanced"]["income"], rel=1e-6, what='FINDINGS["balanced_income"]')
    expect.close(found["balanced_volatility"], plans["balanced"]["volatility"], rel=1e-6, what='FINDINGS["balanced_volatility"]')
    expect.close(found["balanced_trade_cost"], plans["balanced"]["trade_cost"], rel=1e-6, what='FINDINGS["balanced_trade_cost"]')
    expect.close(found["balanced_scenario_loss"], plans["balanced"]["worst_scenario_loss"], rel=1e-6,
                 what='FINDINGS["balanced_scenario_loss"]')
    expect.equal(found["chosen_profile"], "balanced", what='FINDINGS["chosen_profile"]')


@check("report.md: question, method, results and limits", category="quality", concept="opt.goal_based",
       feedback="Write the four named sections from the computed FINDINGS. State the balanced plan's income and worst "
       "named-scenario loss, then distinguish a finite scenario constraint from a forecast or guaranteed drawdown.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Question", "Method", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported({
        "balanced income": found["balanced_income"],
        "balanced worst named-scenario loss": found["balanced_scenario_loss"],
    })


@check("Inputs remain unchanged", category="quality", concept="opt.goal_based",
       feedback="Work from labelled arrays and copies. A call must not change the caller's assets, covariance, current "
       "weights or scenarios.")
def no_mutation(s):
    s.expect_no_mutation("allocate_goal", ASSETS.copy(), COV.copy(), CURRENT.copy(), SCENARIOS.copy(),
                         dict(PROFILES["balanced"]), dict(MANDATE), 1.0)


@check("Hidden check", hidden=True, category="edge", concept="opt.mandate_constraints",
       feedback="A hidden case reorders assets and scenarios and adds an exclusion. Match every row and column by label, "
       "keep the hard rules and return the weights and scenario returns in the caller's original index order.")
def hidden_alignment(s):
    order = ["KGLD", "MWEI", "SGBE", "HAEF"]
    assets = ASSETS.loc[order].copy()
    covariance = COV.loc[["HAEF", "MWEI", "KGLD", "SGBE"], ["HAEF", "MWEI", "KGLD", "SGBE"]].copy()
    scenarios = SCENARIOS.loc[list(reversed(SCENARIOS.index)), list(reversed(ASSETS.index))].copy()
    mandate = {"max_position": 0.48, "income_floor": 0.028, "max_scenario_loss": 0.15, "exclude": ["HAEF"]}
    judged(s, assets, covariance, CURRENT.iloc[::-1], scenarios, PROFILES["balanced"],
           mandate, 0.5, "hidden label order")


@check("Hidden check", hidden=True, category="edge", concept="opt.goal_based",
       feedback="A hidden hard scenario ceiling that no allowed portfolio meets: do not soften a goal, clip weights or "
       "return the closest portfolio. Raise ValueError beginning 'infeasible'.")
def hidden_infeasible(s):
    mandate = {"max_position": 0.45, "income_floor": 0.03, "max_scenario_loss": 0.01}
    expect.raises(ValueError, s.fn("allocate_goal"), ASSETS, COV, CURRENT, SCENARIOS,
                  PROFILES["balanced"], mandate, 1.0)
