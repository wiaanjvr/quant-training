import json

import numpy as np
import pandas as pd

from qcheck import check, expect


U = pd.read_csv("family_universe.csv").set_index("ticker")
LOTS = pd.read_csv("legacy_lots.csv")
COSTS = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
M = json.load(open("mandate.json"))
P = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
TODAY = P.iloc[-1]
COV = P[U.index].pct_change().iloc[1:].cov() * 252
T = list(U.index)
FIELDS = {
    "selected_horizon": "number",
    "selected_tax": "number",
    "selected_cost": "number",
    "selected_turnover": "number",
    "selected_tracking_error": "number",
    "expected_return": "number",
    "income": "number",
    "volatility": "number",
    "goals_met": "bool",
    "assumptions": "text",
    "limitations": "text",
}
SECTIONS = ["Family goals", "Target", "Transition choices", "Recommendation", "Assumptions", "Limitations"]

# Part 1's target, re-derived independently from its KKT-active solution and rounded only here.
TARGET = pd.Series(
    [0.003474326, 0.0, 0.17999992, 0.08646907, 0.17999995, 0.0, 0.07353085, 0.18000000, 0.17163421, 0.12489167],
    index=T,
)
# Independently cross-checked target figures: KKT certificate in Part 1 and exact lot QP in Part 2.
EXPECTED = {
    "selected_horizon": 3.0,
    "selected_tax": 165_997.3,
    "selected_cost": 10_548.4,
    "selected_turnover": 0.6442530,
    "selected_tracking_error": 0.0196403,
    "expected_return": 0.0700887,
    "income": 0.0185905,
    "volatility": 0.1684288,
}


def posterior_reference():
    S = COV.to_numpy(float)
    market = U["market_weight"].to_numpy(float)
    market /= market.sum()
    delta = 0.05 / (market @ S @ market)
    prior = delta * S @ market
    views = pd.read_csv("views.csv")
    Pview = np.array([
        [1.0 if ticker == row.long else -1.0 if isinstance(row.short, str) and ticker == row.short else 0.0
         for ticker in T]
        for row in views.itertuples()
    ])
    confidence = views["confidence"].to_numpy(float)
    omega = np.diag((1 - confidence) / confidence * np.einsum("ij,jk,ik->i", Pview, 0.05 * S, Pview))
    posterior = prior + 0.05 * S @ Pview.T @ np.linalg.solve(
        Pview @ (0.05 * S) @ Pview.T + omega, views["q"].to_numpy(float) - Pview @ prior
    )
    return pd.Series(posterior, index=T)


POSTERIOR = posterior_reference()


@check("The four paths expose the cost and tracking trade-off", concept="opt.pareto",
       feedback="Build one transition at each horizon and sort by the horizon. One-off is tax plus cost; as the horizon "
       "rises the objective may close more of the target gap because the same one-off charge is divided over more years.")
def paths(s):
    table = s.call("pareto_paths", LOTS, TODAY, TARGET, COV, U, COSTS, M, [5, 1, 3, 2])
    expect.true(isinstance(table, pd.DataFrame) and list(table.index) == [1.0, 2.0, 3.0, 5.0],
                f"`pareto_paths(...)` should be indexed by 1, 2, 3, 5 in order; it is {table}.")
    expect.equal(list(table.columns), ["tax", "cost", "turnover", "tracking_error", "one_off", "objective"],
                 what="list(pareto_paths(...).columns)")
    expect.seq_close(table["one_off"].to_numpy(float), (table["tax"] + table["cost"]).to_numpy(float), tol=1e-6,
                     what="pareto one_off = tax + cost")
    expect.true(np.all(np.diff(table["tracking_error"]) <= 1e-5),
                "A longer horizon should not leave more tracking error under the same convex cost-aware problem.")


@check("Choose under the hard budget before scalarising", concept="opt.scalarisation",
       feedback="Filter rows whose one-off is at or below the budget, normalise cost and tracking error over the "
       "feasible rows, add the weighted terms and use the shorter horizon for an exact tie.")
def choice(s):
    toy = pd.DataFrame(
        {"one_off": [80.0, 100.0, 160.0], "tracking_error": [0.10, 0.06, 0.04]},
        index=[1.0, 2.0, 3.0],
    )
    mandate = {"one_off_budget": 120.0}
    expect.equal(s.call("choose_path", toy, mandate, 0.40), 2.0, what="choose_path(toy, budget=120, cost_weight=0.40)")
    table = s.call("pareto_paths", LOTS, TODAY, TARGET, COV, U, COSTS, M, [1, 2, 3, 5])
    expect.equal(s.call("choose_path", table, M, 0.40), 3.0, what="choose_path(Bellweather paths, ...)")


@check("Goal metrics use posterior excess return and the USD 3M rate", concept="opt.goal_based",
       feedback="Expected return is 0.03303 plus w' posterior. Income is w' income yield and volatility is sqrt(w' Sigma w).")
def goals(s):
    got = s.call("goal_metrics", TARGET, POSTERIOR, COV, U, M)
    expect.close(got["expected_return"], 0.03303 + float(TARGET @ POSTERIOR), kind="numerical",
                 what="goal_metrics(...)[expected_return]")
    expect.close(got["income"], float(TARGET @ U["income_yield"]), kind="numerical", what="goal_metrics(...)[income]")
    expect.close(got["volatility"], float(np.sqrt(TARGET @ COV @ TARGET)), kind="numerical",
                 what="goal_metrics(...)[volatility]")
    expect.true(got["goals_met"], "The fixed Bellweather target meets the three model input floors.")


@check("FINDINGS: the Bellweather decision", concept="opt.goal_based",
       feedback="Use the selected row of the Pareto table and goal_metrics on the target. The selected horizon is three "
       "years because the one-off budget removes five years and the scalarised score then favours three.")
def findings(s):
    found = s.findings(FIELDS, min_words=30)
    for key, want in EXPECTED.items():
        expect.close(found[key], want, rel=2e-2 if key not in {"selected_horizon"} else 1e-9, tol=2e-4,
                     what=f'FINDINGS["{key}"]')
    expect.true(found["goals_met"], "The target's model goals are all met.")


@check("The report has every required section", category="quality", concept="opt.pareto",
       feedback="Write report.md from the code with headings Family goals, Target, Transition choices, Recommendation, "
       "Assumptions and Limitations, each at least 30 words.")
def report(s):
    s.report(SECTIONS, min_words=30)


@check("The report's figures match the computed decision", category="quality", concept="port.estimation_error",
       feedback="Write the horizon, tax, cost, tracking error, posterior expected return, income and volatility as values "
       "from the computed frontier and goal metrics, not as constants in prose.")
def report_figures(s):
    found = s.findings(FIELDS, min_words=30)
    s.report(SECTIONS, min_words=30)
    s.expect_figures_reported(
        {
            "the selected horizon": found["selected_horizon"],
            "the selected tax": found["selected_tax"],
            "the selected cost": found["selected_cost"],
            "the selected tracking error": found["selected_tracking_error"],
            "the posterior expected return": found["expected_return"],
            "the income": found["income"],
            "the volatility": found["volatility"],
        },
        rel=1e-5,
    )


@check("The family caveats are present in the report and findings", concept="port.estimation_error",
       feedback="Use 'forecast' and 'drawdown' explicitly to say what the posterior and volatility do not show; 'optimal' "
       "is not a substitute for an assumption and a limitation.")
def caveats(s):
    found = s.findings(FIELDS, min_words=30)
    with open("report.md", encoding="utf-8") as handle:
        report_text = handle.read().lower()
    text = report_text + " " + found["assumptions"].lower() + " " + found["limitations"].lower()
    expect.true("not a forecast" in text and "not a maximum drawdown" in text,
                "The report must explicitly say that posterior return is not a forecast and volatility is not a maximum-drawdown limit.")


@check("Hidden check", hidden=True, category="edge", concept="opt.goal_based",
       feedback="A hidden one-off budget leaves only the shortest path. Apply the budget before scalarisation, rather "
       "than letting a cheap normalisation pull in a path the family cannot fund.")
def hidden_budget(s):
    table = s.call("pareto_paths", LOTS, TODAY, TARGET, COV, U, COSTS, M, [1, 2, 3, 5])
    first_only = dict(M)
    first_only["one_off_budget"] = float(table.loc[1.0, "one_off"])
    expect.equal(s.call("choose_path", table, first_only, 0.4), 1.0, what="choose_path with only the first path affordable")


@check("Hidden check", hidden=True, category="edge", concept="opt.scalarisation",
       feedback="A hidden budget admits no path. Raise ValueError beginning 'infeasible' instead of returning an index "
       "outside the table or relaxing the family limit.")
def hidden_no_budget(s):
    table = s.call("pareto_paths", LOTS, TODAY, TARGET, COV, U, COSTS, M, [1, 2, 3])
    err = expect.raises(ValueError, s.fn("choose_path"), table, {"one_off_budget": 1.0}, 0.4,
                        what="choose_path(..., impossible budget)")
    expect.true(str(err).lower().startswith("infeasible"), "The infeasibility message must begin 'infeasible'.")


@check("Hidden check", hidden=True, category="numerical", concept="port.estimation_error",
       feedback="A hidden portfolio at another risk-free rate must derive expected return from that argument and the "
       "same posterior, and must not reuse the Bellweather printed answer.")
def hidden_goals(s):
    got = s.call("goal_metrics", TARGET, POSTERIOR, COV, U, M, 0.02)
    expect.close(got["expected_return"], 0.02 + float(TARGET @ POSTERIOR), kind="numerical",
                 what="goal_metrics(..., risk_free=0.02)['expected_return']")
    expect.equal(got["goals_met"], False, what="the hidden goal result below the 7% growth floor")
