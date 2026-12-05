import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
BALANCED = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
R_BAL = _nav[list(BALANCED.index)].pct_change().iloc[1:]
POLICIES = {"monthly": {"kind": "calendar", "every": "M"}, "quarterly": {"kind": "calendar", "every": "Q"},
            "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
            "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"},
            "annual": {"kind": "calendar", "every": "Y"},
            "band 3% to target": {"kind": "band", "band": 0.03, "to": "target"}}
FOUR = ["monthly", "quarterly", "band 2% to edge", "band 5% to edge"]
FIELDS = {"monthly_cost": "number", "edge5_te": "number", "edge5_te95": "number", "history_edge5_te": "number",
          "preferred": tuple(FOUR), "advice": "text"}
COLUMNS = ["cost", "tracking_error", "te_95", "loss"]
# What a correct estimator gives, mean and standard deviation across seeds, at 100 and 200 histories (c5b/c58_truth.py:
# 20,000 histories simulated by the firm's rules, the estimators' spread by subsampling).
FUNDS = {
    100: {"monthly": ([0.0002684776, 0.0025018707, 0.0037447871, 0.000281987], [3.4075e-06, 6.98586e-05, 0.0001775701, 3.8087e-06]),
          "band 5% to edge": ([4.5247e-05, 0.0058253143, 0.0073486919, 0.0001150087], [3.0658e-06, 9.79475e-05, 0.0001859597, 5.0383e-06])},
    200: {"monthly": ([0.0002685318, 0.0025028822, 0.0037664105, 0.0002820508], [2.4102e-06, 4.87305e-05, 0.0001263357, 2.6903e-06]),
          "band 5% to edge": ([4.53253e-05, 0.0058276765, 0.0073707513, 0.0001151389], [2.172e-06, 6.79133e-05, 0.0001311635, 3.5329e-06])},
}
ENVIRONMENT = {"annual": ([0.0003458656, 0.0170408607, 0.0230153605, 0.0009496643], [6.9202e-06, 0.0003416004, 0.0010372042, 3.02391e-05]),
               "band 3% to target": ([0.0007822095, 0.00638426, 0.0071359472, 0.000864149], [1.18154e-05, 4.59308e-05, 0.0001036826, 1.21232e-05])}


def reference_decisions(returns, targets, policy):
    """The policy's decisions as target weights indexed by decision date, for qcheck.backtest. Drift is tracked on
    holdings (a common scale does not change w / sum(w)), so the band test is independent of how costs are paid."""
    t = targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    r = returns.fillna(0.0).to_numpy(float)
    idx = returns.index
    out = {idx[0] - pd.Timedelta(days=1): t.copy()}
    if policy["kind"] == "calendar":
        freq = {"M": "M", "Q": "Q", "Y": "Y"}[policy["every"]]
        ends = set(pd.Series(idx, index=idx).groupby(idx.to_period(freq)).max())
    held = t.copy()
    for i in range(len(idx) - 1):
        held = held * (1 + r[i])
        new = None
        if policy["kind"] == "calendar":
            if idx[i] in ends:
                new = t.copy()
        else:
            share = held / held.sum()
            dev = np.abs(share - t).max()
            if dev > policy["band"]:
                new = t.copy() if policy["to"] == "target" else t + (share - t) * policy["band"] / dev
        if new is not None:
            out[idx[i]] = new
            held = new.copy()
    return pd.DataFrame.from_dict(out, orient="index", columns=returns.columns)


def reference_simulation(returns, targets, policy, cost_bps):
    bt = backtest(reference_decisions(returns, targets, policy), returns, cost_bps)
    return pd.DataFrame({"gross": bt["gross"], "net": bt["net"], "turnover": bt["turnover"]})


def reference_measures(sim, returns, targets):
    daily = returns.fillna(0.0).to_numpy(float) @ targets.reindex(returns.columns).fillna(0.0).to_numpy(float)
    rest = sim.iloc[1:]
    return {"cost": float((rest["gross"] - rest["net"]).mean() * 252),
            "tracking_error": float(np.std(sim["gross"].to_numpy() - daily, ddof=1) * np.sqrt(252)),
            "trades": int((rest["turnover"] > 0).sum()),
            "turnover": float(rest["turnover"].sum() / (len(sim) / 252))}


def judged(s, returns, targets, names, cost_bps, n_paths, seed, truth, label):
    policies = {k: POLICIES[k] for k in names}
    got = s.call("bootstrap_evidence", returns, targets, policies, cost_bps, n_paths, np.random.default_rng(seed))
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == names and set(COLUMNS) <= set(got.columns),
                f"`bootstrap_evidence({label})` should return a DataFrame indexed by the policy names, in the dict's order, "
                f"with columns {COLUMNS}; it returned {short(got)}.")
    for name in names:
        mean, sd = truth[name]
        for column, m, e in zip(COLUMNS, mean, sd):
            expect.estimate(float(got.loc[name, column]), m, e, what=f"bootstrap_evidence({label}).loc['{name}', '{column}']")
    return got


@check("The balanced model over 200 histories", category="numerical", concept="opt.rebalancing_simulation",
       feedback="Each history is a circular block bootstrap of whole rows, 21-day blocks starting anywhere, cut to the "
       "original length and dated like the original; every policy is simulated by the Implement's rules; the columns are "
       "means over histories, the 95th percentile of tracking error, and the mean of cost + delta / 2 TE^2.")
def funds(s):
    judged(s, R_BAL, BALANCED, ["monthly", "band 5% to edge"], 10, 200, 20261213, FUNDS[200], "balanced, 2 policies, 10, 200")


@check("The evidence is reproducible and draws only from rng", category="quality", concept="se.reproducibility",
       feedback="Take rng as the only source of randomness: the same seed gives the same evidence, another seed different "
       "evidence, and nothing comes from np.random's global functions.")
def reproducible(s):
    small = {"monthly": POLICIES["monthly"]}
    a = s.call("bootstrap_evidence", R_BAL, BALANCED, small, 10, 3, np.random.default_rng(1))
    b = s.call("bootstrap_evidence", R_BAL, BALANCED, small, 10, 3, np.random.default_rng(1))
    c = s.call("bootstrap_evidence", R_BAL, BALANCED, small, 10, 3, np.random.default_rng(2))
    expect.true(np.allclose(a[COLUMNS].to_numpy(float), b[COLUMNS].to_numpy(float), rtol=1e-12), "The same seed gave different evidence.")
    expect.true(not np.allclose(a[COLUMNS].to_numpy(float), c[COLUMNS].to_numpy(float), rtol=1e-9), "Two seeds gave the same evidence.")
    expect.true(not s.uses_global_random(within="bootstrap_evidence"), "`bootstrap_evidence` draws from np.random's global state.")


@check("One history, read without resampling", category="edge", concept="port.weight_drift",
       feedback="A block as long as the data, starting on the first row, is the original history: with one history and that "
       "start, the evidence must equal the policy's measures on the actual returns.")
def one_history(s):
    class FirstRow:
        """A generator stand-in whose every draw is the first row: integers and choices are zero, uniforms are low."""
        def integers(self, low, high=None, size=None, *args, **kwargs):
            return np.zeros(size, dtype=int) if size is not None else 0

        def choice(self, a, size=None, *args, **kwargs):
            return np.zeros(size, dtype=int) if size is not None else 0

        def random(self, size=None, *args, **kwargs):
            return np.zeros(size) if size is not None else 0.0

        def uniform(self, low=0.0, high=1.0, size=None):
            return np.full(size, float(low)) if size is not None else float(low)
    got = s.call("bootstrap_evidence", R_BAL, BALANCED, {"q": POLICIES["quarterly"]}, 10, 1, FirstRow(), block=len(R_BAL))
    m = reference_measures(reference_simulation(R_BAL, BALANCED, POLICIES["quarterly"], 10), R_BAL, BALANCED)
    expect.close(float(got.loc["q", "cost"]), m["cost"], rel=1e-9, what="bootstrap_evidence(one history).loc['q', 'cost']")
    expect.close(float(got.loc["q", "tracking_error"]), m["tracking_error"], rel=1e-9, what="bootstrap_evidence(one history).loc['q', 'tracking_error']")


@check("FINDINGS: the committee's evidence", concept="opt.no_trade_region",
       feedback="The figures come from your evidence for the four policies with 100 histories and the brief's seed; the "
       "history figure is the 5% band's tracking error on the actual returns; preferred is the lowest mean loss in your "
       "evidence.")
def findings(s):
    found = s.findings(FIELDS)
    mean, sd = FUNDS[100]["monthly"]
    expect.estimate(found["monthly_cost"], mean[0], sd[0], what='FINDINGS["monthly_cost"]')
    mean, sd = FUNDS[100]["band 5% to edge"]
    expect.estimate(found["edge5_te"], mean[1], sd[1], what='FINDINGS["edge5_te"]')
    expect.estimate(found["edge5_te95"], mean[2], sd[2], what='FINDINGS["edge5_te95"]')
    m = reference_measures(reference_simulation(R_BAL, BALANCED, POLICIES["band 5% to edge"], 10), R_BAL, BALANCED)
    expect.close(found["history_edge5_te"], m["tracking_error"], rel=1e-8, what='FINDINGS["history_edge5_te"]')
    own = s.call("bootstrap_evidence", R_BAL, BALANCED, {k: POLICIES[k] for k in FOUR}, 10, 100, np.random.default_rng(20261202))
    expect.equal(found["preferred"], own["loss"].idxmin(), what='FINDINGS["preferred"] (the lowest loss in your own evidence)')


@check("report.md: four sections and its figures", category="quality", concept="opt.calendar_threshold",
       feedback="Write report.md from your computed values, with sections Question, Method, Results and Limitations, and "
       "state the monthly mean cost and the 5% band's 95th-percentile tracking error as decimals or percentages.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Question", "Method", "Results", "Limitations"], min_words=30)
    s.expect_figures_reported({"the monthly policy's mean cost": found["monthly_cost"],
                               "the 5% band's 95th-percentile tracking error": found["edge5_te95"]})


@check("Inputs are left unchanged", category="quality", concept="opt.rebalancing_simulation",
       feedback="Work on copies of the returns, targets and policies.")
def no_mutation(s):
    s.expect_no_mutation("bootstrap_evidence", R_BAL.copy(), BALANCED.copy(), {"m": dict(POLICIES["monthly"])}, 10, 2,
                         np.random.default_rng(3))


@check("Hidden check", hidden=True, category="numerical", concept="stat.block_bootstrap",
       feedback="A hidden market the code never saw, six shares, an annual calendar and a band to target, dearer trading and "
       "100 histories. Means and percentiles must agree with the bootstrap's within sampling error: check the blocks wrap "
       "around, rows stay whole and the histories keep the original dates.")
def hidden_environment(s):
    env = pd.read_parquet("regime_change_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    closes = env.pivot(index="date", columns="ticker", values="close")
    targets = pd.Series({"BMH": 0.25, "CGP": 0.15, "ELB": 0.15, "IRA": 0.15, "MMU": 0.15, "QLN": 0.15})
    returns = closes[list(targets.index)].pct_change().iloc[1:]
    judged(s, returns, targets.iloc[::-1], ["annual", "band 3% to target"], 20, 100, 20261214, ENVIRONMENT, "hidden market")
