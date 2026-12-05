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


def policy_table(returns, targets, policies, cost_bps, delta=4.0):
    """One row per named policy: annual cost, tracking error, trades, turnover a year, and cost + delta/2 TE^2."""
    rows = []
    for policy in policies.values():
        measures = policy_measures(simulate_policy(returns, targets, policy, cost_bps), returns, targets)
        measures["loss"] = measures["cost"] + delta / 2 * measures["tracking_error"] ** 2
        rows.append(measures)
    return pd.DataFrame(rows, index=list(policies), columns=["cost", "tracking_error", "trades", "turnover", "loss"])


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

nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
tables = {name: policy_table(nav[list(t.index)].pct_change().iloc[1:], t, POLICIES, 10) for name, t in MODELS.items()}
balanced = tables["balanced"]
average_loss = sum(table["loss"] for table in tables.values()) / len(tables)

FINDINGS = {
    "balanced_monthly_cost": float(balanced.loc["monthly", "cost"]),
    "balanced_monthly_te": float(balanced.loc["monthly", "tracking_error"]),
    "balanced_preferred": balanced["loss"].idxmin(),
    "edge5_worst_te": float(max(table.loc["band 5% to edge", "tracking_error"] for table in tables.values())),
    "growth_band_trades": int(tables["growth"].loc["band 5% to target", "trades"]),
    "firm_preferred": average_loss.idxmin(),
    "advice": (
        "On the firm's three years, a 5% band traded only to its edge costs a fraction of a basis point a year and keeps "
        "every model within about half a point of tracking error, which monthly rebalancing buys for about 2.8 bp. This is "
        "one history in a rising market; it does not show how far portfolios could drift in a different one."
    ),
}
for name, table in tables.items():
    print(name)
    print(table.round(6))
print({k: v for k, v in FINDINGS.items() if k != "advice"})
