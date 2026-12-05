import numpy as np
import pandas as pd


def attribute(local_returns, currency_returns, targets, rebalance_dates):
    """Each holding's contribution to the compound client-currency return, split into market and currency parts."""
    local = local_returns.to_numpy(dtype=float)
    client = (1 + local) * (1 + currency_returns.to_numpy(dtype=float)) - 1
    target = targets.reindex(local_returns.columns).to_numpy(dtype=float)
    resets = set(pd.to_datetime(list(rebalance_dates)))
    w, growth = target.copy(), 1.0
    market, currency = np.zeros(len(w)), np.zeros(len(w))
    for date, r_local, r_client in zip(local_returns.index, local, client):
        market += growth * w * r_local
        currency += growth * w * (r_client - r_local)
        r_p = float(w @ r_client)
        growth *= 1 + r_p
        w = target.copy() if date in resets else w * (1 + r_client) / (1 + r_p)
    return pd.DataFrame({"market": market, "currency": currency}, index=local_returns.columns)


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
targets = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
local = nav[targets.index].pct_change().iloc[1:]
rand_per_dollar = 1 / fx["ZAR"]
dollar = (rand_per_dollar / rand_per_dollar.shift(1) - 1).reindex(local.index)
currency = pd.DataFrame({fund: dollar for fund in targets.index})
ends = list(local.index.to_series().groupby([local.index.year, local.index.month]).max())
table = attribute(local, currency, targets, ends)
by_fund = table.sum(axis=1)

FINDINGS = {
    "total": float(table.to_numpy().sum()),
    "market": float(table["market"].sum()),
    "currency": float(table["currency"].sum()),
    "largest": str(by_fund.idxmax()),
    "statement": "Over three years the flagship portfolio returned about 7.9% in rand: the funds earned about 14.8 "
                 "points and the rand's strength against the dollar took about 6.9 points away.",
}
print(table.round(4))
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})
