import json

import numpy as np
import pandas as pd

from cap04_foundation import bl_inputs, construct_portfolio
from qcheck import check, expect, short


U = pd.read_csv("cap04_universe.csv").set_index("ticker")
C = pd.read_csv("cap04_covariance.csv", index_col=0)
V = pd.read_csv("cap04_views.csv")
M = json.load(open("cap04_mandate.json", encoding="utf-8"))
MU = bl_inputs(C, U, V)["posterior"]
SE = U["standard_error"].astype(float)
T = list(U.index)
_CACHE = {}


def analysis(s):
    if "analysis" not in _CACHE:
        _CACHE["analysis"] = s.call("robustness_analysis", MU, C, U, M, SE)
    return _CACHE["analysis"]


def feasible(weights):
    w = weights.reindex(T).to_numpy(float)
    if abs(w.sum() - 1) > 2e-4 or w.min() < -2e-4 or w.max() > M["max_position"] + 2e-4:
        return False
    for ticker in M["exclude"]:
        if abs(w[T.index(ticker)]) > 2e-4:
            return False
    for sector in set(U["sector"]):
        if w[(U["sector"] == sector).to_numpy()].sum() > M["max_sector"] + 2e-4:
            return False
    beta = w @ U["vendor_beta"].to_numpy(float)
    if not M["beta"][0] - 2e-4 <= beta <= M["beta"][1] + 2e-4:
        return False
    for code, cap in M["max_currency"].items():
        if w[(U["currency"] == code).to_numpy()].sum() > cap + 2e-4:
            return False
    return True


@check("Scenario names and expected-return moves are exact", concept="opt.input_sensitivity",
       feedback="Start with base. For each expected-return label add and subtract one standard error, then append the three correlation-shrink scenarios in the requested order.")
def scenarios(s):
    got = s.call("scenario_inputs", MU, C, SE)
    want = ["base"]
    for ticker in T:
        want += [f"{ticker}_plus", f"{ticker}_minus"]
    want += ["corr_shrink_0.25", "corr_shrink_0.5", "corr_shrink_0.75"]
    expect.equal([row["name"] for row in got], want, what="scenario names")
    by_name = {row["name"]: row for row in got}
    for ticker in T:
        plus = by_name[f"{ticker}_plus"]["expected_returns"]
        minus = by_name[f"{ticker}_minus"]["expected_returns"]
        expect.close(float(plus[ticker] - MU[ticker]), float(SE[ticker]), kind="numerical",
                     what=f"{ticker} plus one standard error")
        expect.close(float(minus[ticker] - MU[ticker]), -float(SE[ticker]), kind="numerical",
                     what=f"{ticker} minus one standard error")
        others = [x for x in T if x != ticker]
        expect.true(np.allclose(plus[others], MU[others], atol=1e-12), f"The {ticker}_plus scenario changed another asset.")


@check("Correlation shrink preserves variances and stays labelled", category="numerical", concept="opt.shrinkage_inputs",
       feedback="Compute correlation from the supplied covariance, shrink only its off-diagonal entries, and restore the original variances. The average pairwise target is one fixed number.")
def correlation(s):
    got = {row["name"]: row for row in s.call("scenario_inputs", MU, C, SE)}
    sd = np.sqrt(np.diag(C.to_numpy()))
    original = C.to_numpy() / np.outer(sd, sd)
    off = original[~np.eye(len(T), dtype=bool)]
    average = off.mean()
    for lam in (.25, .5, .75):
        name = f"corr_shrink_{lam:g}"
        matrix = got[name]["covariance"]
        expect.true(list(matrix.index) == T and list(matrix.columns) == T, f"{name} changed labels.")
        corr = matrix.to_numpy() / np.outer(sd, sd)
        mask = ~np.eye(len(T), dtype=bool)
        expect.seq_close(corr[mask], (1 - lam) * original[mask] + lam * average, tol=1e-10,
                         what=f"{name} off-diagonal correlations")
        expect.seq_close(np.diag(matrix.to_numpy()), np.diag(C.to_numpy()), tol=1e-10, what=f"{name} variances")


@check("Every scenario is mandate-feasible and base matches a direct solve", category="numerical",
       concept="opt.mandate_constraints",
       feedback="Run the same construction method on each scenario and carry its universe labels. The base row is not a special hard-coded portfolio.")
def portfolios(s):
    got = analysis(s)
    weights = got["weights"]
    expect.equal(list(weights.columns), T, what="robustness weights columns")
    expect.true(len(weights) == 2 * len(T) + 4, f"The analysis should hold {2 * len(T) + 4} scenarios.")
    for name, row in weights.iterrows():
        expect.true(feasible(row), f"The {name} scenario breaks a mandate rule.")
    direct = construct_portfolio(MU, C, U, M, SE, method="utility", delta=8.0)
    expect.seq_close(weights.loc["base"].to_numpy(), direct.to_numpy(), tol=2e-6,
                     what="the base scenario against a direct construction")


@check("Weight ranges and largest turnover reproduce", category="numerical", concept="port.estimation_error",
       feedback="The range is max minus min over scenario rows. Mean absolute change is measured from base, and largest turnover sums absolute changes across holdings in one scenario.")
def summary(s):
    got = analysis(s)
    weights, summary = got["weights"], got["summary"]
    base = weights.loc["base"]
    want = pd.DataFrame({
        "base_weight": base,
        "min_weight": weights.min(),
        "max_weight": weights.max(),
        "weight_range": weights.max() - weights.min(),
        "mean_absolute_change": weights.sub(base).abs().mean(),
    }, index=T)
    expect.true(list(summary.index) == T and list(summary.columns) == list(want.columns),
                f"The summary should be indexed by ticker with columns {list(want.columns)}.")
    expect.true(np.allclose(summary, want, rtol=1e-8, atol=1e-10), "The weight sensitivity summary does not reproduce.")
    distances = weights.sub(base).abs().sum(axis=1)
    expect.close(got["largest_turnover"], float(distances.max()), kind="closed_form", what="largest turnover")


@check("Binding-rule frequencies reproduce from scenario weights", concept="opt.mandate_constraints",
       feedback="A rule binds if its exposure is within 2e-4 of a limit. Count it once per scenario, not once per holding or solver row.")
def bindings(s):
    got = analysis(s)
    counts = got["rule_counts"]
    weights = got["weights"]
    independent = {rule: 0 for rule in counts.index}
    for _, row in weights.iterrows():
        w = row.reindex(T).to_numpy()
        found = set()
        for i, ticker in enumerate(T):
            if ticker in M["exclude"] and abs(w[i]) <= 2e-4:
                found.add("exclude")
            if w[i] >= M["max_position"] - 2e-4:
                found.add("max_position")
        for sector in set(U["sector"]):
            if w[(U["sector"] == sector).to_numpy()].sum() >= M["max_sector"] - 2e-4:
                found.add("max_sector")
                break
        beta = w @ U["vendor_beta"].to_numpy()
        if beta <= M["beta"][0] + 2e-4:
            found.add("beta_floor")
        if beta >= M["beta"][1] - 2e-4:
            found.add("beta_ceiling")
        for code, cap in M["max_currency"].items():
            key = f"max_currency:{code}"
            if w[(U["currency"] == code).to_numpy()].sum() >= cap - 2e-4:
                found.add(key)
        for rule in found:
            independent.setdefault(rule, 0)
            independent[rule] += 1
    for rule, row in counts.iterrows():
        expect.equal(int(row["scenarios"]), int(independent.get(rule, 0)),
                     what=f"{rule} scenario count")
        expect.close(float(row["share"]), int(row["scenarios"]) / len(weights), kind="closed_form",
                     what=f"{rule} scenario share")
    required = {"max_position", "exclude", "max_sector", "beta_floor", "beta_ceiling",
                *(f"max_currency:{code}" for code in M["max_currency"])}
    expect.equal(set(counts.index), required,
                 "rule_counts must retain every rule group, including rules that bind zero times")


@check("FINDINGS reproduces from the sensitivity table", concept="se.reproducibility",
       feedback="The scenario count, largest turnover, most sensitive ticker and most frequent rule are computed from the returned tables. Limitations must describe the scenario set, not promise a future result.")
def findings(s):
    fields = {
        "scenarios": "number",
        "largest_turnover": "number",
        "most_sensitive": tuple(T),
        "most_frequent_rule": tuple(analysis(s)["rule_counts"].index),
        "limitations": "text",
    }
    found = s.findings(fields, min_words=30)
    got = analysis(s)
    expect.equal(found["scenarios"], len(got["weights"]), what="FINDINGS['scenarios']")
    expect.close(found["largest_turnover"], got["largest_turnover"], kind="numerical",
                 what="FINDINGS['largest_turnover']")
    expect.equal(found["most_sensitive"], got["summary"]["weight_range"].idxmax(),
                 what="FINDINGS['most_sensitive']")
    top = got["rule_counts"].sort_values(["share", "scenarios"], ascending=False)
    expect.equal(found["most_frequent_rule"], top.index[0], what="FINDINGS['most_frequent_rule']")


@check("Inputs are unchanged and output remains deterministic", category="quality", concept="se.reproducibility",
       feedback="Construct on copies and align by label. Given the same scenario set, no random draw or in-place mutation can change the answer.")
def no_mutation(s):
    s.expect_no_mutation("scenario_inputs", MU.copy(), C.copy(), SE.copy())
    a = s.call("scenario_inputs", MU, C, SE)
    b = s.call("scenario_inputs", MU, C, SE)
    expect.equal([x["name"] for x in a], [x["name"] for x in b], what="deterministic scenario order")
    expect.true(all(np.allclose(x["expected_returns"], y["expected_returns"], atol=1e-14)
                    for x, y in zip(a, b)), "The same input data produced different return scenarios.")


@check("Invalid covariance and uncertainty fail clearly", category="edge", concept="la.nearest_psd",
       feedback="The covariance arrives as input, not as a matrix to disguise. Detect negative eigenvalues and finite, non-negative standard errors before solving.")
def invalid(s):
    bad_cov = C.copy()
    bad_cov.iloc[0, 0] = -0.1
    err = expect.raises(ValueError, s.fn("scenario_inputs"), MU, bad_cov, SE,
                        what="scenario_inputs with a negative covariance diagonal")
    expect.true(str(err).lower().startswith("invalid"), f"The covariance error is {err!r}.")
    bad_se = SE.copy()
    bad_se.iloc[0] = -0.01
    err = expect.raises(ValueError, s.fn("scenario_inputs"), MU, C, bad_se,
                        what="scenario_inputs with negative uncertainty")
    expect.true(str(err).lower().startswith("invalid"), f"The uncertainty error is {err!r}.")


@check("Hidden check: differently ordered labels align by ticker", hidden=True, category="edge",
       concept="opt.input_sensitivity",
       feedback="Return order, covariance labels and standard-error labels need not be in the same order. Reindex by ticker, never by position.")
def hidden_order(s):
    got = s.call("scenario_inputs", MU[::-1], C.loc[T[::-1], T[::-1]], SE.sample(frac=1, random_state=3))
    expected = list(MU.index[::-1])
    by_name = {row["name"]: row for row in got}
    expect.equal(list(by_name["base"]["expected_returns"].index), expected,
                 what="the scenario expected-return order")
    expect.equal(list(by_name["base"]["covariance"].index), expected, what="the scenario covariance order")
    plus = by_name[f"{expected[0]}_plus"]["expected_returns"]
    expect.close(float(plus.iloc[0] - MU[expected[0]]), float(SE[expected[0]]), kind="numerical",
                 what="a reordered plus scenario")


@check("Hidden check: one small custom universe follows the same contract", hidden=True, category="numerical",
       concept="port.estimation_error",
       feedback="Scenario construction is data-driven. The same one-standard-error and covariance formulas must work for any labelled finite universe.")
def hidden_small(s):
    mu = pd.Series([.04, .06, .07], index=pd.Index(["A", "B", "C"], name="ticker"))
    cov = pd.DataFrame([[.04, .01, .008], [.01, .06, .012], [.008, .012, .03]],
                       index=mu.index, columns=mu.index)
    se = pd.Series([.01, .02, .015], index=mu.index)
    got = s.call("scenario_inputs", mu, cov, se, (.5,))
    expect.equal([x["name"] for x in got],
                 ["base", "A_plus", "A_minus", "B_plus", "B_minus", "C_plus", "C_minus", "corr_shrink_0.5"],
                 what="custom scenario names")
    expect.true(len(got) == 8 and all(np.linalg.eigvalsh(x["covariance"]).min() > -1e-10 for x in got),
                "The custom covariance scenarios are not PSD.")
