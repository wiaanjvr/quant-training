"""The reviewed C8.7 liquidity cost model."""
import numpy as np
import pandas as pd


def trade_cost_bps(trade_usd_m, adv_usd_m, spread_bps, daily_vol, commission_bps=3.0, impact_coef=0.5):
    q = np.asarray(trade_usd_m, dtype=float)
    adv = np.asarray(adv_usd_m, dtype=float)
    cost = (
        commission_bps
        + np.asarray(spread_bps, dtype=float) / 2
        + 1e4 * impact_coef * np.asarray(daily_vol, dtype=float) * np.sqrt(q / adv)
    )
    return float(cost) if cost.ndim == 0 else cost


def portfolio_costs(trades, liquidity, aum_usd_m, commission_bps=3.0, impact_coef=0.5):
    if not np.isfinite(aum_usd_m) or aum_usd_m <= 0:
        raise ValueError("AUM must be positive.")
    t = trades.loc[trades["trade"] != 0, ["date", "company_id", "trade"]]
    t = t.merge(
        liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]],
        on=["date", "company_id"],
        how="left",
    )
    required = ["adv_usd_m", "spread_bps", "daily_vol"]
    values = t[required].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (t["adv_usd_m"] <= 0).any():
        raise ValueError("Every trade needs a dated, finite, positive-ADV liquidity row.")
    size = t["trade"].abs()
    bps = trade_cost_bps(
        size * aum_usd_m,
        t["adv_usd_m"],
        t["spread_bps"],
        t["daily_vol"],
        commission_bps,
        impact_coef,
    )
    return (size * bps / 1e4).groupby(t["date"]).sum().sort_index()
