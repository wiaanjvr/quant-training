import numpy as np
import pandas as pd


def trade_cost_bps(trade_usd_m, adv_usd_m, spread_bps, daily_vol, commission_bps=3.0, impact_coef=0.5):
    """Cost of a trade in bps of the value traded: commission + half the spread + square-root market impact."""
    q = np.asarray(trade_usd_m, dtype=float)
    adv = np.asarray(adv_usd_m, dtype=float)
    cost = commission_bps + np.asarray(spread_bps, dtype=float) / 2 + 1e4 * impact_coef * np.asarray(daily_vol, dtype=float) * np.sqrt(q / adv)
    return float(cost) if cost.ndim == 0 else cost


def portfolio_costs(trades, liquidity, aum_usd_m, commission_bps=3.0, impact_coef=0.5):
    """Cost of each date's trades as a fraction of the portfolio: sum of |trade| x cost / 10,000."""
    t = trades.loc[trades["trade"] != 0, ["date", "company_id", "trade"]]
    t = t.merge(liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]], on=["date", "company_id"], how="left")
    size = t["trade"].abs()
    bps = trade_cost_bps(size * aum_usd_m, t["adv_usd_m"], t["spread_bps"], t["daily_vol"], commission_bps, impact_coef)
    return (size * bps / 1e4).groupby(t["date"]).sum().sort_index()


def break_even_bps(gross_active_annual, monthly_turnover):
    """The cost per unit traded, in bps, at which costs take the whole gross active return."""
    return gross_active_annual / (12 * pd.Series(monthly_turnover, dtype=float).mean()) * 1e4


liquidity = pd.read_parquet("liquidity.parquet")
day = liquidity[liquidity["date"] == "2026-09-30"]
one_million = trade_cost_bps(1.0, day["adv_usd_m"], day["spread_bps"], day["daily_vol"])
print(f"A USD 1m trade on 2026-09-30: median cost {np.median(one_million):.1f} bps, "
      f"95th percentile {np.percentile(one_million, 95):.1f} bps, across {len(day)} companies")
print(f"Break-even for a 4% gross edge turning over 1.2 a month: {break_even_bps(0.04, [1.2] * 12):.1f} bps per unit traded")
