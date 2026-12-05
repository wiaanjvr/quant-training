import numpy as np
import pandas as pd

from costs import break_even_bps, portfolio_costs
from engine import backtest


def zscore(x):
    """Winsorise at the 1st and 99th percentiles, then standardise (ddof=1)."""
    x = x.clip(x.quantile(0.01), x.quantile(0.99))
    return (x - x.mean()) / x.std(ddof=1)


def value_reversal_targets(panel, returns):
    """Top fifth of z(ln bm) + z(-last month's return), equally weighted, in long format."""
    last = returns.stack().rename("last").rename_axis(["date", "company_id"]).reset_index()
    d = panel[["date", "company_id", "bm"]].merge(last, on=["date", "company_id"], how="left")
    d = d[(d["bm"] > 0) & d["last"].notna()].sort_values(["date", "company_id"], kind="stable")
    by_date = d.groupby("date")
    d["composite"] = by_date["bm"].transform(lambda b: zscore(np.log(b))) + by_date["last"].transform(lambda r: zscore(-r))
    quintile = d.groupby("date")["composite"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[quintile == 5]
    weight = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"], "company_id": top["company_id"], "weight": weight}).reset_index(drop=True)


def wide(targets):
    return targets.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


panel = pd.read_parquet("research_panel.parquet")
liquidity = pd.read_parquet("liquidity.parquet")
returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
rf = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")["RF"]
signals = panel.drop(columns=["next_return", "return_date"])

targets = value_reversal_targets(signals, returns)
strategy = backtest(wide(targets), returns, risk_free=rf, periods_per_year=12)
everyone = signals[["date", "company_id"]].assign(weight=1.0 / signals.groupby("date")["company_id"].transform("count"))
bench = backtest(wide(everyone), returns, risk_free=rf, periods_per_year=12)

months = returns.index[returns.index > targets["date"].min()]       # the months the strategy holds positions
active = (strategy["net"] - bench["net"]).loc[months]
turnover = strategy["turnover"].loc[months]

decided_on = dict(zip(panel["return_date"], panel["date"]))          # the trade on row T was decided a month earlier
trades = strategy["trades"].loc[months].stack().rename("trade").rename_axis(["row", "company_id"]).reset_index()
trades = trades[trades["trade"] != 0].assign(date=lambda t: t["row"].map(decided_on))
monthly_cost = portfolio_costs(trades, liquidity, 100.0)

earned_in = dict(zip(panel["date"], panel["return_date"]))
net = active - monthly_cost.rename(index=earned_in).reindex(months).fillna(0.0)
gross_active = 12 * active.mean()
FINDINGS = {
    "gross_active": gross_active,
    "gross_active_t": active.mean() / active.std(ddof=1) * np.sqrt(len(active)),
    "turnover": turnover.mean(),
    "break_even_bps": break_even_bps(gross_active, turnover),
    "annual_cost": 12 * monthly_cost.mean(),
    "cost_bps": monthly_cost.mean() / turnover.mean() * 1e4,
    "net_active": 12 * net.mean(),
    "net_active_t": net.mean() / net.std(ddof=1) * np.sqrt(len(net)),
    "survives_costs": bool(net.mean() > 0),
    "explanation": "Gross of costs the portfolio beat the benchmark by about 4% a year, but it trades about 14.6 times "
                   "its value a year at about 41 bps per unit at USD 100m: costs of about 6% a year leave it about 2% "
                   "a year behind the benchmark.",
}
for key, value in FINDINGS.items():
    print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
