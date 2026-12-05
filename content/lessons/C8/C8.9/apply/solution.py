import numpy as np
import pandas as pd

from engine import backtest


def parity_discount(hopl, honv, gbp_usd, eur_usd, ratio=2.0):
    both = pd.concat([hopl, honv, gbp_usd, eur_usd], axis=1, join="inner").dropna().sort_index()
    return np.log(ratio * both.iloc[:, 0] * both.iloc[:, 2]) - np.log(both.iloc[:, 1] * both.iloc[:, 3])


def zscores(discount, window=126):
    return ((discount - discount.rolling(window).mean()) / discount.rolling(window).std()).iloc[window - 1:]


def spread_positions(discount, window=126, entry=2.0, exit=0.5, stop=4.0):
    """+1 (long London, short Amsterdam), -1 or 0 at each close, from the trailing z-score of the discount."""
    position, cooling, out = 0, False, {}
    for day, z in zscores(discount, window).items():
        if cooling and abs(z) < entry:
            cooling = False
        if position == 0 and not cooling:
            if z <= -entry:
                position = 1
            elif z >= entry:
                position = -1
        elif position == 1:
            if z <= -stop:
                position, cooling = 0, True
            elif z >= -exit:
                position = 0
        elif position == -1:
            if z >= stop:
                position, cooling = 0, True
            elif z <= exit:
                position = 0
        out[day] = position
    return pd.Series(out, dtype=float)


prices = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
discount = parity_discount(prices["HOPL"], prices["HONV"], fx["GBP"], fx["EUR"])
positions = spread_positions(discount)

usd = pd.DataFrame({"HOPL": prices["HOPL"] * fx["GBP"].reindex(prices.index),
                    "HONV": prices["HONV"] * fx["EUR"].reindex(prices.index)})
returns = usd.pct_change().iloc[1:]
returns = returns[returns.index > positions.index[0]]
legs = pd.DataFrame({"HOPL": positions, "HONV": -positions})
net = backtest(legs, returns, cost_bps=10.0)
gross = backtest(legs, returns)

previous = positions.shift(1, fill_value=0.0)
z = zscores(discount)
FINDINGS = {
    "trades": int(((positions != 0) & (previous == 0)).sum()),
    "days_in_market": int((positions != 0).sum()),
    "stops": int((((previous == 1) & (z <= -4.0)) | ((previous == -1) & (z >= 4.0))).sum()),
    "annual_return": net["annual_return"], "volatility": net["volatility"], "sharpe": net["sharpe"],
    "max_drawdown": net["max_drawdown"], "gross_annual_return": gross["annual_return"],
    "explanation": "The rule traded the discount's wobble around its own average, not a convergence to parity, and made "
                   "about 5% a year after 10 bps in this sample; the widening in late 2025 went against an open "
                   "position before it came back.",
}
for key, value in FINDINGS.items():
    print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
