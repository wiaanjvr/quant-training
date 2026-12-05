import math
from statistics import NormalDist

import pandas as pd

from qcheck import check, expect, short


COLUMNS = ["hit_rate", "lower_hit_rate", "point_kelly", "lower_kelly", "recommended", "binding"]
EXAMPLE = pd.DataFrame(
    {
        "idea": ["Tamar House", "Oris Logistics", "Vesper Services"],
        "successes": [40, 28, 24],
        "trials": [60, 40, 60],
        "upside": [0.12, 0.12, 0.12],
        "downside": [0.15, 0.15, 0.15],
    }
).set_index("idea")
FIELDS = {
    "tamar_size": "number",
    "oris_size": "number",
    "zero_ideas": "number",
    "largest": ("Tamar House", "Oris Logistics", "Vesper Services"),
    "advice": "text",
}


def reference_lower(successes, trials, confidence):
    p = successes / trials
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    return (
        p + z * z / (2 * trials)
        - z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))
    ) / (1 + z * z / trials)


def reference_row(k, n, u, d, cap, loss, fraction, confidence):
    p = k / n
    lower = reference_lower(k, n, confidence)
    point = max(0.0, p / d - (1 - p) / u)
    robust = max(0.0, lower / d - (1 - lower) / u)
    if robust == 0:
        return p, lower, point, robust, 0.0, "no_edge"
    candidates = [fraction * robust, cap, loss / d]
    pick = min(range(3), key=candidates.__getitem__)
    return p, lower, point, robust, candidates[pick], ("kelly", "position", "loss_budget")[pick]


@check("The committee register keeps its labels and shape", concept="opt.sizing_rules",
       feedback="Return one row for every idea, in the input's index order, with exactly the six result columns named in the brief.")
def shape(s):
    got = s.call("sizing_policy", EXAMPLE, 0.15, 0.03)
    expect.true(isinstance(got, pd.DataFrame), f"sizing_policy(...) should return a DataFrame; it returned {short(got)}.")
    expect.equal(list(got.index), list(EXAMPLE.index), what="list(sizing_policy(...).index)")
    expect.equal(list(got.columns), COLUMNS, what="list(sizing_policy(...).columns)")


@check("Point, lower bound, Kelly and final sizes", category="numerical", concept="opt.kelly",
       feedback="For each row use its own counts and payoffs. Kelly is max(0, p / downside - (1 - p) / upside); fractional lower-bound Kelly is then compared with the two caps.")
def committee_values(s):
    got = s.call("sizing_policy", EXAMPLE.iloc[::-1], 0.15, 0.03, 0.25, 0.90).reindex(EXAMPLE.index)
    for idea, row in EXAMPLE.iterrows():
        ref = reference_row(row.successes, row.trials, row.upside, row.downside, 0.15, 0.03, 0.25, 0.90)
        actual = got.loc[idea]
        for column, value in zip(COLUMNS[:5], ref[:5]):
            expect.close(actual[column], value, tol=1e-12, what=f'sizing_policy(...)["{column}"] for {idea}')
        expect.equal(actual["binding"], ref[5], what=f'sizing_policy(...)["binding"] for {idea}')


@check("A different ledger, position cap and tie order", category="edge", concept="opt.fractional_kelly",
       feedback="Match every result to its idea by row, not by a known committee name. The fractional lower-bound size, the position cap and the loss limit are compared in that order.")
def other_ledger(s):
    records = pd.DataFrame(
        {
            "idea": ["Stone", "Crown", "Vale"],
            "successes": [95, 75, 0],
            "trials": [100, 100, 10],
            "upside": [0.20, 0.08, 0.10],
            "downside": [0.10, 0.20, 0.10],
        }
    ).set_index("idea")
    got = s.call("sizing_policy", records, 0.08, 0.05, 1.0, 0.90)
    for idea, row in records.iterrows():
        ref = reference_row(row.successes, row.trials, row.upside, row.downside, 0.08, 0.05, 1.0, 0.90)
        for column, value in zip(COLUMNS[:5], ref[:5]):
            expect.close(got.loc[idea, column], value, tol=1e-12, what=f'{idea} {column}')
        expect.equal(got.loc[idea, "binding"], ref[5], what=f"{idea} binding")
    expect.equal(got.loc["Stone", "binding"], "position", what='binding for "Stone"')


@check("A loss budget controls a high-conviction row", category="edge", concept="opt.sizing_rules",
       feedback="The portfolio-loss candidate is max_portfolio_loss divided by the row's downside. A high Kelly number does not override that control.")
def loss_budget(s):
    records = EXAMPLE.loc[["Oris Logistics"]].copy()
    got = s.call("sizing_policy", records, 0.40, 0.01, 1.0, 0.90)
    expect.close(got.loc["Oris Logistics", "recommended"], 0.01 / 0.15, tol=1e-12,
                 what='sizing_policy(...)["recommended"] for the loss-budget case')
    expect.equal(got.loc["Oris Logistics", "binding"], "loss_budget",
                 what='sizing_policy(...)["binding"] for the loss-budget case')


@check("Invalid ledgers are refused", category="edge", concept="opt.sizing_rules",
       feedback="Required columns, unique idea names, valid integer counts, positive upside, non-zero downside and legal limits are part of the policy. Raise ValueError instead of producing a row from missing assumptions.")
def invalid(s):
    duplicate = pd.concat([EXAMPLE.iloc[:1], EXAMPLE.iloc[:1]])
    expect.raises(ValueError, s.fn("sizing_policy"), duplicate, 0.15, 0.03, what="duplicate idea names")
    bad_count = EXAMPLE.copy()
    bad_count.loc["Tamar House", "successes"] = 61
    expect.raises(ValueError, s.fn("sizing_policy"), bad_count, 0.15, 0.03, what="successes above trials")
    bad_downside = EXAMPLE.copy()
    bad_downside.loc["Oris Logistics", "downside"] = 0
    expect.raises(ValueError, s.fn("sizing_policy"), bad_downside, 0.15, 0.03, what="zero downside")


@check("The input ledger is unchanged", category="quality", concept="opt.sizing_rules",
       feedback="Build result objects rather than adding result columns to the caller's ledger or changing its order.")
def no_mutation(s):
    s.expect_no_mutation("sizing_policy", EXAMPLE.copy(), 0.15, 0.03, 0.25, 0.90)


@check("FINDINGS reproduce the three decisions", concept="port.estimation_error",
       feedback="Build the findings from the returned policy: Tamar, Oris, the number of zero recommendations and the largest recommended idea.")
def findings(s):
    found = s.findings(FIELDS)
    ref = pd.DataFrame(
        [reference_row(row.successes, row.trials, row.upside, row.downside, 0.15, 0.03, 0.25, 0.90)
         for _, row in EXAMPLE.iterrows()],
        index=EXAMPLE.index,
        columns=["hit_rate", "lower_hit_rate", "point_kelly", "lower_kelly", "recommended", "binding"],
    )
    expect.close(found["tamar_size"], ref.loc["Tamar House", "recommended"], tol=1e-12, what='FINDINGS["tamar_size"]')
    expect.close(found["oris_size"], ref.loc["Oris Logistics", "recommended"], tol=1e-12, what='FINDINGS["oris_size"]')
    expect.equal(int(found["zero_ideas"]), int((ref["recommended"] == 0).sum()), what='FINDINGS["zero_ideas"]')
    expect.equal(found["largest"], ref["recommended"].idxmax(), what='FINDINGS["largest"]')


@check("report.md: method, results, limitations and matching figures", category="quality", concept="opt.kelly",
       feedback="Write report.md with the three named sections, at least 30 words in each, from the computed sizes. State the limitations of the hit-rate sample and the payoff model, including that Kelly is not a forecast.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Method", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported({
        "Tamar's recommendation": found["tamar_size"],
        "Oris's recommendation": found["oris_size"],
    })


@check("Hidden check", hidden=True, category="numerical", concept="opt.fractional_kelly",
       feedback="A hidden ledger has unfamiliar names, asymmetric payoffs and a different confidence. Compute Wilson and Kelly from each row's own inputs rather than reproducing the committee's numbers.")
def hidden_asymmetric(s):
    records = pd.DataFrame(
        {
            "successes": [7, 19, 51],
            "trials": [20, 30, 80],
            "upside": [0.25, 0.07, 0.11],
            "downside": [0.12, 0.16, 0.09],
        },
        index=["Aster", "Bramble", "Cedar"],
    )
    got = s.call("sizing_policy", records, 0.20, 0.04, 0.4, 0.95)
    for idea, row in records.iterrows():
        ref = reference_row(row.successes, row.trials, row.upside, row.downside, 0.20, 0.04, 0.4, 0.95)
        for column, value in zip(COLUMNS[:5], ref[:5]):
            expect.close(got.loc[idea, column], value, tol=1e-12, what=f"hidden {idea} {column}")
        expect.equal(got.loc[idea, "binding"], ref[5], what=f"hidden {idea} binding")


@check("Hidden check", hidden=True, category="edge", concept="opt.sizing_rules",
       feedback="A hidden ledger contains zero and all successes and exact ties between controls. The Wilson interval must stay bounded, and ties must use Kelly before position before loss budget.")
def hidden_extremes(s):
    records = pd.DataFrame(
        {"successes": [0, 50], "trials": [50, 50], "upside": [0.1, 0.2], "downside": [0.2, 0.1]},
        index=["Empty record", "Perfect record"],
    )
    got = s.call("sizing_policy", records, 0.1, 0.02, 1.0, 0.90)
    expect.close(got.loc["Empty record", "lower_hit_rate"], 0.0, tol=1e-15,
                 what="hidden zero-success lower interval")
    expect.close(got.loc["Empty record", "recommended"], 0.0, tol=0, what="hidden zero-success size")
    expect.equal(got.loc["Perfect record", "binding"], "position", what="hidden tie order")


@check("Hidden check", hidden=True, category="quality", concept="opt.sizing_rules",
       feedback="A hidden call uses an empty ledger and legal controls. Return an empty DataFrame with the six named columns instead of borrowing the committee's rows.")
def hidden_empty(s):
    empty = EXAMPLE.iloc[:0].copy()
    got = s.call("sizing_policy", empty, 0.15, 0.03)
    expect.true(
        isinstance(got, pd.DataFrame) and list(got.index) == [] and list(got.columns) == COLUMNS,
        f"An empty ledger should return an empty DataFrame with the required columns; it returned {short(got)}.",
    )
