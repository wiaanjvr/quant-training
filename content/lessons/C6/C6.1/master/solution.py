import numpy as np
import pandas as pd

LAM = 0.94


def vol_forecast(returns):
    """The firm's EWMA (lambda 0.94, seeded with the first squared return, no mean): tomorrow's annualised volatility,
    known at each date's close."""
    variance = returns.pow(2).ewm(alpha=1 - LAM, adjust=False).mean()
    return np.sqrt(252 * variance)


levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
returns = levels.pct_change().iloc[1:]
forecast = vol_forecast(returns)

FINDINGS = {
    "friday": float(forecast.loc["2025-10-10"]),
    "storm": float(forecast.loc["2025-10-24"]),
    "january": float(forecast.loc["2026-01-30"]),
    "method": "An exponentially weighted moving average of squared returns with lambda 0.94, a half-life of about 11 "
              "days: fast enough to notice a new regime within days, smooth enough not to chase single days.",
}

report = f"""# Equity sleeve volatility forecast

## Method
The forecast is the firm's EWMA: an exponentially weighted average of squared daily returns of the universe index
with decay 0.94 (half-life 11.2 days), no mean subtracted, seeded with the first squared return and annualised with
the square root of 252. The value dated each day uses returns up to that close and forecasts the next day.

## Results
On Friday 10 October 2025 the forecast was {FINDINGS['friday']:.2%}. On 24 October 2025, two weeks into the
high-volatility spell, it was {FINDINGS['storm']:.2%}, and on 30 January 2026 it had eased to {FINDINGS['january']:.2%}.

## Limitations
The forecast describes the market it has already seen: it cannot anticipate a regime change, and on the Friday before
the spell it was as calm as every other estimate. It forecasts one day ahead and overstates or understates longer
horizons because volatility drifts back towards its long-run level. Lambda is a judgement, and the figure says nothing
about the size of tail losses beyond volatility.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
