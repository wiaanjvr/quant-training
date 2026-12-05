import numpy as np
import pandas as pd

from qcheck import check, expect

LIQ = pd.read_parquet("liquidity.parquet")
TRADES = pd.read_parquet("vr_trades.parquet")


def cost(aum, y=0.5, spread=1.0, adv=1.0):
    t = TRADES.merge(LIQ, on=["date", "company_id"])
    a = t["trade"].abs().to_numpy()
    c = 3.0 + t["spread_bps"].to_numpy() * spread / 2 + 1e4 * y * t["daily_vol"].to_numpy() * np.sqrt(a * aum / (t["adv_usd_m"].to_numpy() * adv))
    return 12 * pd.Series(a * c / 1e4).groupby(t["date"].to_numpy()).sum().mean()


@check("cost_100 computed")
def e1(s):
    expect.close(s.var("cost_100"), cost(100), rel=1e-6, what="cost_100")


@check("cost_fixed computed")
def e2(s):
    expect.close(s.var("cost_fixed"), cost(100, y=0.0), rel=1e-6, what="cost_fixed")


@check("cost_1000 computed")
def e3(s):
    expect.close(s.var("cost_1000"), cost(1000), rel=1e-6, what="cost_1000")


@check("cost_crisis computed")
def e4(s):
    expect.close(s.var("cost_crisis"), cost(100, spread=5.0, adv=0.4), rel=1e-6, what="cost_crisis")
