import pandas as pd

from qcheck import check, expect

PLANS = pd.DataFrame({
    "expected_return": [0.055, 0.062, 0.058, 0.060],
    "income": [0.025, 0.021, 0.028, 0.027],
    "volatility": [0.09, 0.11, 0.12, 0.10],
    "tax_cost": [0.004, 0.006, 0.008, 0.006],
}, index=["one", "two", "three", "four"])


@check("The Alderwick endowment's Pareto set", concept="opt.pareto",
       feedback="A proposal survives if no other is no worse on every maximise and minimise column and strictly better "
       "on at least one. Return survivors in the original index order.")
def endowment(s):
    got = s.call("pareto_names", PLANS,
                 ["expected_return", "income"], ["volatility", "tax_cost"])
    expect.equal(got, ["one", "two", "three", "four"], what="pareto_names(PLANS, maximise, minimise)")


@check("One row dominates a clearly inferior row", category="edge", concept="opt.pareto",
       feedback="Rows can be removed only after another has at least as much of every favourable objective and no more "
       "of every cost objective, with one strict improvement.")
def dominated(s):
    table = pd.DataFrame({"return": [0.08, 0.07, 0.06], "risk": [0.10, 0.11, 0.12]},
                         index=["best", "middle", "worst"])
    got = s.call("pareto_names", table, ["return"], ["risk"])
    expect.equal(got, ["best"], what="pareto_names(an unambiguous chain)")


@check("Exact ties do not dominate each other", category="edge", concept="opt.pareto",
       feedback="Equality on every objective is not strict improvement. Both tied rows survive, and their original "
       "index order is kept.")
def ties(s):
    table = pd.DataFrame({"return": [0.06, 0.06, 0.05], "risk": [0.08, 0.08, 0.08]},
                         index=["a", "b", "lower"])
    got = s.call("pareto_names", table, ["return"], ["risk"])
    expect.equal(got, ["a", "b"], what="pareto_names(tied efficient rows)")
