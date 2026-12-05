import numpy as np


def sale_cost(value_usd_m, adv_usd_m, spread_bps, daily_vol, days, commission_bps=3.0, impact_coef=0.5):
    """Cost in USD millions of selling value_usd_m in equal parts over `days` days, with the firm's cost model."""
    daily = value_usd_m / days
    bps = commission_bps + spread_bps / 2 + 1e4 * impact_coef * daily_vol * np.sqrt(daily / adv_usd_m)
    return days * daily * bps / 1e4


for days in (1, 5, 20):
    print(f"Over {days:2d} day(s): USD {sale_cost(3.0, 1.2, 35.0, 0.025, days) * 1e6:,.0f}")
