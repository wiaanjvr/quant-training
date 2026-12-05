import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

_nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
MODELS = {
    "cautious": pd.Series({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}),
    "balanced": pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}),
    "growth": pd.Series({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}),
    "flagship": pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}),
}
POLICIES = {
    "monthly": {"kind": "calendar", "every": "M"},
    "quarterly": {"kind": "calendar", "every": "Q"},
    "annual": {"kind": "calendar", "every": "Y"},
    "band 2% to target": {"kind": "band", "band": 0.02, "to": "target"},
    "band 5% to target": {"kind": "band", "band": 0.05, "to": "target"},
    "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
    "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"},
}
FIELDS = {"balanced_monthly_cost": "number", "balanced_monthly_te": "number", "balanced_preferred": tuple(POLICIES),
          "edge5_worst_te": "number", "growth_band_trades": "number", "firm_preferred": tuple(POLICIES), "advice": "text"}


def returns_of(targets):
    return _nav[list(targets.index)].pct_change().iloc[1:]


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


def reference_table(returns, targets, policies, cost_bps, delta=4.0):
    rows = []
    for policy in policies.values():
        m = reference_measures(reference_simulation(returns, targets, policy, cost_bps), returns, targets)
        m["loss"] = m["cost"] + delta / 2 * m["tracking_error"] ** 2
        rows.append(m)
    return pd.DataFrame(rows, index=list(policies))


def compared(s, returns, targets, policies, cost_bps, label, **kwargs):
    got = s.call("policy_table", returns, targets, policies, cost_bps, **kwargs)
    ref = reference_table(returns, targets, policies, cost_bps, **kwargs)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(policies)
                and {"cost", "tracking_error", "trades", "turnover", "loss"} <= set(got.columns),
                f"`policy_table({label})` should return a DataFrame indexed by the policy names in the dict's order, with "
                f"cost, tracking_error, trades, turnover and loss; it returned {short(got)}.")
    for name in policies:
        for column in ("cost", "tracking_error", "turnover", "loss"):
            expect.close(float(got.loc[name, column]), float(ref.loc[name, column]), rel=1e-8, tol=1e-12,
                         what=f"policy_table({label}).loc['{name}', '{column}']")
        expect.equal(int(got.loc[name, "trades"]), int(ref.loc[name, "trades"]), what=f"policy_table({label}).loc['{name}', 'trades']")
    return got


@check("The balanced model under seven policies", concept="opt.rebalancing_simulation",
       feedback="Each row is the Implement's simulation and measures for one policy, with loss = cost + delta / 2 x "
       "tracking_error^2, in the order of the policies dict.")
def balanced(s):
    compared(s, returns_of(MODELS["balanced"]), MODELS["balanced"], POLICIES, 10, "balanced returns, targets, POLICIES, 10")


@check("Another model, another delta", concept="opt.cost_aware_objective",
       feedback="The loss prices drift with the delta it is given: cost + delta / 2 x TE^2.")
def flagship_delta(s):
    compared(s, returns_of(MODELS["flagship"]), MODELS["flagship"], POLICIES, 10, "flagship, POLICIES, 10, delta=10.0", delta=10.0)


@check("FINDINGS: the firm's history", concept="opt.no_trade_region",
       feedback="Each model's table at 10 bp; the preferred policy has the lowest loss (for the balanced model, and averaged "
       "over the four models for the firm); the growth model's 5% band to target counts its trades.")
def findings(s):
    found = s.findings(FIELDS)
    tables = {name: reference_table(returns_of(t), t, POLICIES, 10) for name, t in MODELS.items()}
    expect.close(found["balanced_monthly_cost"], tables["balanced"].loc["monthly", "cost"], rel=1e-8, what='FINDINGS["balanced_monthly_cost"]')
    expect.close(found["balanced_monthly_te"], tables["balanced"].loc["monthly", "tracking_error"], rel=1e-8, what='FINDINGS["balanced_monthly_te"]')
    expect.equal(found["balanced_preferred"], tables["balanced"]["loss"].idxmin(), what='FINDINGS["balanced_preferred"]')
    expect.close(found["edge5_worst_te"], max(t.loc["band 5% to edge", "tracking_error"] for t in tables.values()), rel=1e-8,
                 what='FINDINGS["edge5_worst_te"]')
    expect.equal(int(found["growth_band_trades"]), int(tables["growth"].loc["band 5% to target", "trades"]), what='FINDINGS["growth_band_trades"]')
    average = sum(t["loss"] for t in tables.values()) / len(tables)
    expect.equal(found["firm_preferred"], average.idxmin(), what='FINDINGS["firm_preferred"]')


@check("Free trading", category="edge", concept="opt.cost_aware_objective",
       feedback="At zero cost every policy's cost is zero and its loss is the price of drift alone, delta / 2 x TE^2.")
def free(s):
    compared(s, returns_of(MODELS["cautious"]), MODELS["cautious"], POLICIES, 0, "cautious, POLICIES, 0")


@check("Inputs are left unchanged", category="quality", concept="port.weight_drift",
       feedback="Work on copies of the returns, targets and policies.")
def no_mutation(s):
    s.expect_no_mutation("policy_table", returns_of(MODELS["growth"]), MODELS["growth"].copy(), dict(POLICIES), 10)


def environment():
    env = pd.read_parquet("high_volatility_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    closes = env.pivot(index="date", columns="ticker", values="close")
    names = ["ALD", "BSA", "EMW", "LDR", "OKG", "THB"]
    return closes[names].pct_change().iloc[1:], pd.Series([0.25, 0.15, 0.15, 0.15, 0.15, 0.15], index=names)


@check("Hidden check", hidden=True, category="numerical", concept="opt.calendar_threshold",
       feedback="A hidden market three times as volatile as the firm's, six shares with unequal targets and dearer trading. "
       "Every policy's measures must match the firm's reference simulation.")
def hidden_environment(s):
    returns, targets = environment()
    names = ["quarterly", "band 2% to edge", "band 5% to target"]
    compared(s, returns, targets, {k: POLICIES[k] for k in names}, 20, "hidden market")


@check("Hidden check", hidden=True, category="edge", concept="opt.no_trade_region",
       feedback="A hidden table with one policy under another name, and targets in a different order from the returns' "
       "columns: name the rows by the dict's keys and match assets by name.")
def hidden_single(s):
    returns, targets = environment()
    compared(s, returns, targets.iloc[::-1], {"house rule": {"kind": "band", "band": 0.04, "to": "edge"}}, 30, "hidden table")
