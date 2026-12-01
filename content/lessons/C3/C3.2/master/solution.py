import numpy as np
import pandas as pd


def convert_rate(rate, rf_from, rf_to):
    """The discount rate in another currency for the same risk: swap the risk-free rate, keep the rest."""
    return (1 + rate) * (1 + rf_to) / (1 + rf_from) - 1


def dollar_values(cash_flows, spot, rate_local, rf_local, rf_usd):
    """Value local-currency cash flows in US dollars three ways. `spot` is dollars per unit of local currency."""
    flows = np.array(cash_flows, dtype=float)
    k = np.arange(1, len(flows) + 1)
    forwards = spot * ((1 + rf_usd) / (1 + rf_local)) ** k
    r_usd = convert_rate(rate_local, rf_local, rf_usd)
    return {
        "local_route": float(spot * (flows / (1 + rate_local) ** k).sum()),
        "dollar_route": float((flows * forwards / (1 + r_usd) ** k).sum()),
        "dollar_at_local_rate": float((flows * forwards / (1 + rate_local) ** k).sum()),
    }


# Scratch area: Yarrow Provisions on 30 October 2026.
curves = pd.read_csv("yield_curves.csv")
fx = pd.read_csv("fx_rates.csv")
on_day = curves[(curves["date"] == "2026-10-30") & (curves["tenor"] == "10Y")].set_index("currency")["yield"]
rf_zar = (1 + on_day["ZAR"] / 2) ** 2 - 1
rf_usd = (1 + on_day["USD"] / 2) ** 2 - 1
spot = float(fx.loc[(fx["date"] == "2026-10-30") & (fx["currency"] == "ZAR"), "usd_per_unit"].iloc[0])
r_e = rf_zar + 0.56 * 0.05

forecast = [7.80, 8.30, 8.85, 9.40, 9.95 + 145.00]
print("Cost of equity: rand", round(r_e, 5), "| dollars", round(convert_rate(r_e, rf_zar, rf_usd), 5))
for route, value in dollar_values(forecast, spot, r_e, rf_zar, rf_usd).items():
    print(f"{route:<22} USD {value:.4f}")
