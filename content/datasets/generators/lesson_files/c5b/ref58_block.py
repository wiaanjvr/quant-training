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
