import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

BACKTESTS = pd.read_csv("screen_backtests.csv")
RULES = pd.read_csv("screen_rules.csv")
COLUMNS = ["gross_annual", "net_annual", "p_value", "raw", "bonferroni", "holm", "bh"]


def t_p(x):
    """Two-sided one-sample t p-value, written out."""
    x = np.asarray(x, float)
    t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    return 2 * stats.t.sf(abs(t), len(x) - 1)


def reference(backtests, rules):
    ids = [c for c in backtests.columns if c != "month"]
    cost = dict(zip(rules["rule_id"], rules["annual_cost"]))
    p = np.array([t_p(backtests[c]) for c in ids])
    m = len(ids)
    order = sorted(range(m), key=lambda i: p[i])
    holm = [False] * m
    for k, i in enumerate(order):
        if p[i] > 0.05 / (m - k):
            break
        holm[i] = True
    adjusted = stats.false_discovery_control(p)          # scipy's Benjamini-Hochberg, an independent route
    return ids, {
        "gross_annual": [backtests[c].mean() * 12 for c in ids],
        "net_annual": [backtests[c].mean() * 12 - cost[c] for c in ids],
        "p_value": list(p),
        "raw": list(p < 0.05),
        "bonferroni": list(p <= 0.05 / m),
        "holm": holm,
        "bh": list(adjusted <= 0.05),
    }


def report(s, backtests, rules, label):
    got = s.call("screen_report", backtests, rules)
    expect.true(isinstance(got, pd.DataFrame), f"`screen_report({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.columns) == COLUMNS, f"`screen_report({label})` should have the columns {COLUMNS}, but it has {list(got.columns)}.")
    return got


def compare(s, backtests, rules, label, columns):
    got = report(s, backtests, rules, label)
    ids, ref = reference(backtests, rules)
    expect.true(list(got.index) == ids, f"`screen_report({label})` should be indexed by the rule ids in column order.")
    for column in columns:
        if isinstance(ref[column][0], (bool, np.bool_)):
            flags = [bool(v) for v in got[column]]
            wrong = [i for i, (a, b) in enumerate(zip(flags, ref[column])) if a != bool(b)]
            expect.true(not wrong, f"`screen_report({label})['{column}']` is wrong for {ids[wrong[0]]}: it is {flags[wrong[0]]}"
                        if wrong else "")
        else:
            expect.seq_close(got[column].to_numpy(), ref[column], tol=1e-12, what=f"screen_report({label})['{column}']")


def synthetic():
    """Twenty rules, six with real edges, chosen so that Bonferroni, Holm and BH reject 4, 5 and 7, and BH keeps one
    p-value that is above its own step but below a later one."""
    rng = np.random.default_rng(20266002)
    edges = np.array([0.012, 0.010, 0.009, 0.008, 0.007, 0.006] + [0.0] * 14)
    data = rng.normal(edges, 0.0115, (36, 20)).round(5)
    ids = [f"S{k + 1:02d}" for k in range(20)]
    frame = pd.DataFrame(data, columns=ids)
    frame.insert(0, "month", pd.period_range("2023-11", periods=36, freq="M").strftime("%Y-%m"))
    return frame, pd.DataFrame({"rule_id": ids, "name": ids, "annual_cost": np.linspace(0.002, 0.02, 20)})


@check("Gross and net annual edge for every rule", concept="stat.economic_significance",
       feedback="Annualise the mean monthly active return by multiplying by 12, then subtract that rule's annual trading "
       "cost, matched by rule id.")
def edges(s):
    compare(s, BACKTESTS, RULES, "backtests, rules", ["gross_annual", "net_annual"])


@check("Two-sided p-values, and two raw discoveries", concept="stat.multiple_testing",
       feedback="Test each rule's monthly active returns against a mean of zero with a two-sided one-sample t-test.")
def pvalues(s):
    compare(s, BACKTESTS, RULES, "backtests, rules", ["p_value", "raw"])


@check("None of the forty survives a correction", concept="stat.multiple_testing",
       feedback="With forty tests, Bonferroni's threshold is 0.05 / 40 = 0.00125, Holm's first threshold is the same, and "
       "Benjamini-Hochberg's is 0.05 x 1 / 40 for the smallest p-value. Research's best is 0.021.")
def corrected(s):
    compare(s, BACKTESTS, RULES, "backtests, rules", ["bonferroni", "holm", "bh"])


@check("Holm rejects more than Bonferroni, and Benjamini-Hochberg more again, when there are real edges",
       concept="stat.multiple_testing",
       feedback="Holm compares the k-th smallest p-value with alpha / (m - k + 1) and stops at the first failure. "
       "Benjamini-Hochberg finds the largest k with p_(k) <= k alpha / m and rejects all k smallest, even those above "
       "their own step. Set each flag at the rule's original position, not its sorted one.")
def procedures(s):
    frame, costs = synthetic()
    compare(s, frame, costs, "twenty rules, six with real edges", ["bonferroni", "holm", "bh"])


@check("What chance alone produces", concept="stat.multiple_testing",
       feedback="m tests of true nulls at alpha produce m x alpha false positives on average, and at least one with "
       "probability 1 - (1 - alpha) ** m.")
def chance(s):
    for args, expected in [((40,), (2.0, 1 - 0.95**40)), ((200, 0.01), (2.0, 1 - 0.99**200))]:
        got = s.call("chance_discoveries", *args)
        expect.true(isinstance(got, tuple) and len(got) == 2, f"`chance_discoveries{args}` should return a tuple of two numbers.")
        expect.close(got[0], expected[0], kind="closed_form", what=f"chance_discoveries{args}[0]")
        expect.close(got[1], expected[1], kind="closed_form", what=f"chance_discoveries{args}[1]")


@check("Costs are matched by rule id, whatever the order of the rules table", category="edge",
       concept="stat.economic_significance",
       feedback="Look each rule's cost up by its id (`set_index(\"rule_id\")`), never by position: the rules table may "
       "list the rules in a different order from the backtest columns.")
def cost_order(s):
    compare(s, BACKTESTS, RULES.iloc[::-1].reset_index(drop=True), "backtests, rules in reverse order", ["net_annual"])


@check("Neither table is changed", category="quality", concept="stat.multiple_testing",
       feedback="Work on new objects: drop the month column into a new frame rather than in place.")
def no_mutation(s):
    s.expect_no_mutation("screen_report", BACKTESTS.copy(), RULES.copy())
