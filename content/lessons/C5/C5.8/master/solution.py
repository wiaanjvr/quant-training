import numpy as np
import pandas as pd


def period_ends(index, every):
    """The last date of each month ("M"), quarter ("Q") or year ("Y") present in the index."""
    return set(pd.Series(index, index=index).groupby(index.to_period(every)).max())


def simulate_policy(returns, targets, policy, cost_bps):
    """Daily gross and net returns and turnover of a policy, by the firm's reference rules."""
    t = targets.reindex(returns.columns).fillna(0.0).to_numpy(dtype=float)
    r = returns.fillna(0.0).to_numpy(dtype=float)
    ends = period_ends(returns.index, policy["every"]) if policy["kind"] == "calendar" else set()
    w, pending = np.zeros(len(t)), t.copy()
    gross, net, turnover = np.zeros(len(r)), np.zeros(len(r)), np.zeros(len(r))
    for i, date in enumerate(returns.index):
        if pending is not None:
            turnover[i] = np.abs(pending - w).sum()
            w, pending = pending, None
        gross[i] = w @ r[i]
        net[i] = gross[i] - turnover[i] * cost_bps / 1e4
        w = w * (1 + r[i]) / (1 + net[i])
        if i == len(r) - 1:
            break
        if policy["kind"] == "calendar":
            if date in ends:
                pending = t.copy()
        else:
            share = w / w.sum()
            deviation = np.abs(share - t).max()
            if deviation > policy["band"]:
                pending = t.copy() if policy["to"] == "target" else t + (share - t) * policy["band"] / deviation
    return pd.DataFrame({"gross": gross, "net": net, "turnover": turnover}, index=returns.index)


def policy_measures(simulation, returns, targets):
    """Annual cost, tracking error against the targets rebalanced daily, number of trades and turnover a year."""
    daily = returns.fillna(0.0).to_numpy(dtype=float) @ targets.reindex(returns.columns).fillna(0.0).to_numpy(dtype=float)
    later = simulation.iloc[1:]
    return {"cost": float((later["gross"] - later["net"]).mean() * 252),
            "tracking_error": float(np.std(simulation["gross"].to_numpy() - daily, ddof=1) * np.sqrt(252)),
            "trades": int((later["turnover"] > 0).sum()),
            "turnover": float(later["turnover"].sum() / (len(simulation) / 252))}


def bootstrap_evidence(returns, targets, policies, cost_bps, n_paths, rng, block=21, delta=4.0):
    """Each policy's mean cost, mean tracking error, 95th-percentile tracking error and mean loss over circular
    block-bootstrap histories of the returns (rows whole, original dates kept)."""
    R = returns.to_numpy(dtype=float)
    n = len(R)
    results = {name: {"cost": [], "te": []} for name in policies}
    for _ in range(n_paths):
        starts = rng.integers(0, n, -(-n // block))
        rows = ((starts[:, None] + np.arange(block)).ravel() % n)[:n]
        history = pd.DataFrame(R[rows], index=returns.index, columns=returns.columns)
        for name, policy in policies.items():
            measures = policy_measures(simulate_policy(history, targets, policy, cost_bps), history, targets)
            results[name]["cost"].append(measures["cost"])
            results[name]["te"].append(measures["tracking_error"])
    table = {}
    for name, r in results.items():
        cost, te = np.array(r["cost"]), np.array(r["te"])
        table[name] = {"cost": cost.mean(), "tracking_error": te.mean(), "te_95": np.percentile(te, 95),
                       "loss": (cost + delta / 2 * te ** 2).mean()}
    return pd.DataFrame.from_dict(table, orient="index")[["cost", "tracking_error", "te_95", "loss"]]


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
balanced = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
returns = nav[list(balanced.index)].pct_change().iloc[1:]
POLICIES = {"monthly": {"kind": "calendar", "every": "M"}, "quarterly": {"kind": "calendar", "every": "Q"},
            "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
            "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"}}
evidence = bootstrap_evidence(returns, balanced, POLICIES, 10, 100, np.random.default_rng(20261202))
history = policy_measures(simulate_policy(returns, balanced, POLICIES["band 5% to edge"], 10), returns, balanced)

FINDINGS = {
    "monthly_cost": float(evidence.loc["monthly", "cost"]),
    "edge5_te": float(evidence.loc["band 5% to edge", "tracking_error"]),
    "edge5_te95": float(evidence.loc["band 5% to edge", "te_95"]),
    "history_edge5_te": history["tracking_error"],
    "preferred": evidence["loss"].idxmin(),
    "advice": (
        "Across histories resampled from three years, a 5% band traded to its edge costs a fraction of monthly "
        "rebalancing for a modest increase in drift, and it has the lowest loss. The actual history was a calm one for it, "
        "and none of this reaches regimes the three years never contained."
    ),
}
print(evidence)

report = f"""# Rebalancing policy for the balanced model

## Question
How often, and how far, should the balanced model be allowed to drift before it is traded back? The firm compares
monthly and quarterly calendar rebalancing with 2% and 5% tolerance bands traded only to their edge, at 10 bp per unit
of turnover, on cost and on how far drift takes the client from the mix they chose.

## Method
The daily NAV returns of MWEI, SGBE and KGLD from 2023-11-02 to 2026-10-30 were resampled into 100 histories by a
circular block bootstrap with 21-day blocks, keeping each day's returns together and the original dates. Each policy
was simulated on every history by the firm's reference rules, and its annual cost, its tracking error against the
targets rebalanced daily, and the loss (cost plus two times the squared tracking error) were averaged.

## Results
Monthly rebalancing costs {FINDINGS['monthly_cost']:.6f} a year on average. The 5% band traded to its edge has a mean
tracking error of {FINDINGS['edge5_te']:.4%} and a 95th-percentile tracking error of {FINDINGS['edge5_te95']:.4%},
against {FINDINGS['history_edge5_te']:.4%} on the actual history. The lowest mean loss belongs to {FINDINGS['preferred']}.

## Limitations
The histories are rearrangements of three years in which equities mostly rose; a regime the data never contained
cannot appear in them. Costs are a flat 10 bp, though spreads widen in a crisis. The loss prices drift with one
risk aversion, and a client might weigh it differently. Nothing here is about returns, and no rebalancing rule can
promise them.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
