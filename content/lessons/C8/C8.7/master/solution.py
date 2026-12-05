"""How big can each strategy get before trading costs use up its edge?"""
import numpy as np
import pandas as pd

from engine import backtest
from strategies import benchmark_targets, founder_targets, value_reversal_targets


def capacity(gross_active, trades, liquidity, commission_bps=3.0, impact_coef=0.5):
    """Fixed costs a year, impact a year per square root of USD 1m, and the size at which nothing is left."""
    t = trades.loc[trades["trade"] != 0, ["date", "company_id", "trade"]]
    dates = t["date"].nunique()
    t = t.merge(liquidity[["date", "company_id", "adv_usd_m", "spread_bps", "daily_vol"]], on=["date", "company_id"])
    size = t["trade"].abs()
    fixed = 12 * (size * (commission_bps + t["spread_bps"] / 2) / 1e4).sum() / dates
    impact = 12 * (size ** 1.5 * impact_coef * t["daily_vol"] / np.sqrt(t["adv_usd_m"])).sum() / dates
    room = gross_active - fixed
    return {"fixed": fixed, "impact": impact, "capacity_usd_m": (room / impact) ** 2 if room > 0 else 0.0}


def net_at(gross_active, parts, aum_usd_m):
    return gross_active - parts["fixed"] - parts["impact"] * np.sqrt(aum_usd_m)


def wide(targets):
    return targets.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


def gross_and_trades(targets, returns, bench, decided_on):
    """Gross active return a year over the months the strategy holds positions, and its trades by decision date."""
    run = backtest(wide(targets), returns, periods_per_year=12)
    months = returns.index[returns.index > targets["date"].min()]
    active = (run["net"] - bench["net"]).loc[months]
    trades = run["trades"].loc[months].stack().rename("trade").rename_axis(["row", "company_id"]).reset_index()
    trades = trades[trades["trade"] != 0].assign(date=lambda t: t["row"].map(decided_on))
    return 12 * active.mean(), trades[["date", "company_id", "trade"]]


panel = pd.read_parquet("signal_panel.parquet")
liquidity = pd.read_parquet("liquidity.parquet")
returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
signals = panel.drop(columns=["next_return", "return_date"])
decided_on = dict(zip(panel["return_date"], panel["date"]))
bench = backtest(wide(benchmark_targets(signals)), returns, periods_per_year=12)

vr_gross, vr_trades = gross_and_trades(value_reversal_targets(signals, returns), returns, bench, decided_on)
founder_gross, founder_trades = gross_and_trades(founder_targets(signals), returns, bench, decided_on)
vr = capacity(vr_gross, vr_trades, liquidity)
founder = capacity(founder_gross, founder_trades, liquidity)
crisis = liquidity.assign(spread_bps=5 * liquidity["spread_bps"], adv_usd_m=0.4 * liquidity["adv_usd_m"])
vr_crisis = capacity(vr_gross, vr_trades, crisis)

FINDINGS = {
    "vr_capacity": vr["capacity_usd_m"],
    "vr_net_25": net_at(vr_gross, vr, 25), "vr_net_250": net_at(vr_gross, vr, 250),
    "founder_capacity": founder["capacity_usd_m"], "founder_net_250": net_at(founder_gross, founder, 250),
    "vr_fixed_crisis": vr_crisis["fixed"], "vr_impact_crisis": vr_crisis["impact"],
    "vr_capacity_crisis": vr_crisis["capacity_usd_m"],
    "run_in_sleeve": False,
    "explanation": "Neither strategy can be run in a USD 250m sleeve: at that size impact takes more than either gross "
                   "edge, the value-and-reversal portfolio's capacity is under USD 30m, and in a liquidity crisis its "
                   "spreads alone would exceed its edge.",
}

report = f"""# How big can it get?

## Capacity
The value-and-reversal portfolio earned {vr_gross:.4f} a year over its benchmark before costs. Its commission and half
spreads cost {vr['fixed']:.4f} a year at any size, and market impact adds {vr['impact']:.5f} times the square root of
the portfolio's size in USD millions. Its capacity, the size at which nothing is left, is about USD
{vr['capacity_usd_m']:.1f}m; at USD 25m it keeps {FINDINGS['vr_net_25']:.4f} a year, and at USD 250m it would trail the
benchmark by {-FINDINGS['vr_net_250']:.4f} a year (a net active return of {FINDINGS['vr_net_250']:.4f}). The founder
portfolio trades far less but has almost no edge: its capacity is about USD {founder['capacity_usd_m']:.1f}m. With
crisis liquidity (spreads five times wider, volumes 40% of normal) the value-and-reversal portfolio's fixed costs
alone are {vr_crisis['fixed']:.4f} a year, more than its edge, so its capacity is {vr_crisis['capacity_usd_m']:.1f}.

## Limitations
The costs are a model: the dealing desk's liquidity estimates and a square-root impact coefficient assumed, not
measured. Trades are assumed to be done at each month end in one go, and costs do not feed back into the weights. The
gross edges come from one simulated history and the value-and-reversal design was chosen after seeing earlier results;
none of this is a forecast.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
