"""C5.8 (Rebalancing): expectations for the Master's sampled checks and the lesson's prose. 20,000 circular block
bootstrap paths (21-day blocks, rows whole, original dates kept) for each case, every policy simulated by the firm's
rules (c5_definitions.md section 10, c5b_common.simulate_paths, verified against qcheck.backtest), and the sampling
spread of a player's estimates at 100 and 200 paths by subsampling the stored per-path measures."""
import numpy as np
import pandas as pd

from c5b_common import D, block_paths, path_measures, simulate_paths

POLICIES = {"monthly": {"kind": "calendar", "every": "M"}, "quarterly": {"kind": "calendar", "every": "Q"},
            "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
            "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"},
            "annual": {"kind": "calendar", "every": "Y"},
            "band 3% to target": {"kind": "band", "band": 0.03, "to": "target"}}


def case_funds():
    nav = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
    t = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
    return nav[list(t.index)].pct_change().iloc[1:], t, ["monthly", "quarterly", "band 2% to edge", "band 5% to edge"], 10


def case_environment():
    env = pd.read_parquet(D / "environments/regime_change_prices.parquet")
    env["date"] = pd.to_datetime(env["date"])
    closes = env.pivot(index="date", columns="ticker", values="close")
    t = pd.Series({"BMH": 0.25, "CGP": 0.15, "ELB": 0.15, "IRA": 0.15, "MMU": 0.15, "QLN": 0.15})
    return closes[list(t.index)].pct_change().iloc[1:], t, ["annual", "band 3% to target"], 20


def run(case, n=20000, seed=20261202):
    R, t, names, cost = case
    idx = R.index
    paths = block_paths(R.to_numpy(), n, np.random.default_rng(seed))
    out = {}
    for name in names:
        policy = POLICIES[name]
        ends = idx.isin(pd.Series(idx, index=idx).groupby(idx.to_period(policy.get("every", "M"))).max())
        g, nt, tu = simulate_paths(paths, t.to_numpy(), policy, cost, ends)
        out[name] = path_measures(paths, t.to_numpy(), g, nt, tu)
    return out


def spread(values, B, reps=4000, seed=7):
    rng = np.random.default_rng(seed)
    cost, te, loss = values
    sims = []
    for _ in range(reps):
        k = rng.integers(0, len(cost), B)
        sims.append((cost[k].mean(), te[k].mean(), np.percentile(te[k], 95), loss[k].mean()))
    sims = np.array(sims)
    return sims.mean(axis=0), sims.std(axis=0, ddof=1)


if __name__ == "__main__":
    for label, case in (("funds", case_funds()), ("environment", case_environment())):
        res = run(case)
        R, t, names, cost = case
        print(label)
        for name, values in res.items():
            print(f"  {name}: truth cost {values[0].mean():.8e} te {values[1].mean():.8e} te95 {np.percentile(values[1], 95):.8e} "
                  f"loss {values[2].mean():.8e}")
            for B in (100, 200):
                m, s = spread(values, B)
                print(f"    B={B}: means {np.round(m, 10).tolist()} sds {np.round(s, 10).tolist()}")
