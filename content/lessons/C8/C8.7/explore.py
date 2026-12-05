import numpy as np
import pandas as pd

liquidity = pd.read_parquet("liquidity.parquet")      # the dealing desk's estimates, every company-month
trades = pd.read_parquet("vr_trades.parquet")         # the value-and-reversal portfolio's trades, by decision date
active = pd.read_csv("vr_active.csv", parse_dates=["date"]).set_index("date")["gross_active"]


def annual_cost(trades, liquidity, aum_usd_m, commission_bps=3.0, impact_coef=0.5, spread_mult=1.0, adv_mult=1.0):
    """The strategy's yearly trading cost, a fraction of the portfolio, at a given size in USD millions."""
    t = trades.merge(liquidity, on=["date", "company_id"])
    size = t["trade"].abs()
    adv = t["adv_usd_m"] * adv_mult
    bps = commission_bps + t["spread_bps"] * spread_mult / 2 + 1e4 * impact_coef * t["daily_vol"] * np.sqrt(size * aum_usd_m / adv)
    monthly = (size * bps / 1e4).groupby(t["date"]).sum()
    return 12 * monthly.mean()


gross_active = 12 * active.mean()
cost_10 = annual_cost(trades, liquidity, 10)
print(f"Gross active return {gross_active:.4f} a year; trading costs at USD 10m: {cost_10:.4f} a year")
