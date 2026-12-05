"""Every figure in C6.P1's acceptance lines and debriefs, from the pack's reference code (part 3's solution), run on the
v1 data from the repository root."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

code = (ref.ROOT / "content/lessons/C6/C6.P1/part3/solution.py").read_text().split("\n\nholdings = pd.read_csv")[0]
namespace = {}
exec(code, namespace)
M = ref.V1 / "market"
holdings, accounts, clients = (pd.read_csv(M / f) for f in ("holdings.csv", "accounts.csv", "clients.csv"))
prices = pd.read_csv(M / "prices.csv", parse_dates=["date"])
fx = pd.read_csv(M / "fx_rates.csv", parse_dates=["date"])
market = pd.read_csv(M / "index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
histories = {n: ref.environment(n) for n in ref.LIBRARY}
abiodun = holdings.merge(accounts, on="account_id").query("client_id == 'C030'")[["ticker", "quantity", "currency"]]
pack = namespace["risk_pack"](abiodun, prices, fx, "USD")
print({k: v for k, v in pack.items() if k != "contributions"})
r, _, _ = namespace["portfolio_returns"](abiodun, prices, fx, "USD")
print({k: v for k, v in namespace["var_backtest"](r).items() if k != "forecasts"})
print(namespace["scenario_pack"](abiodun, prices, fx, "USD", histories))
print(namespace["sensitivities"](abiodun, prices, fx, "USD", market))
print(namespace["hypothetical"](abiodun, prices, fx, "USD", market, -0.30, {"GBP": -0.10}))
table = namespace["pack_all"](holdings, accounts, clients, prices, fx, histories)
usd = fx.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0).iloc[-1]
base = clients.set_index("client_id")["base_currency"]
print("clients", len(table), "USD total", round(float((table["value"] * base[table.index].map(usd)).sum())),
      "largest VaR", table["var_99"].idxmax(), round(table["var_99"].max(), 4), "median", round(table["var_99"].median(), 4),
      "more than 10 exceedances", list(table.index[table["exceedances"] > 10]),
      "worst replay", table["worst_scenario_pnl"].idxmin(), round(table["worst_scenario_pnl"].min(), 4))
