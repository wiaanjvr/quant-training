"""The firm's reviewed cost model (lesson C8.7, Implement; c8_definitions.md section 10)."""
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
