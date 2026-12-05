import numpy as np
import pandas as pd
from scipy import stats


def window_moves(prices, start, end):
    """Each ticker's close on `end` over its close on `start`, minus one."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    return closes.loc[pd.Timestamp(end)] / closes.loc[pd.Timestamp(start)] - 1


def replay(values, moves, currencies, fx_moves):
    """P&L by holding when each moves by its local move and its currency's move, compounded."""
    m = moves.reindex(values.index).fillna(0.0)
    x = currencies.reindex(values.index).map(fx_moves).fillna(0.0)
    return values * ((1 + m) * (1 + x) - 1)


def share_betas(local_returns, market):
    """OLS slope (with an intercept) of each column on the market, on the dates both have."""
    out = {}
    for name in local_returns.columns:
        both = pd.concat([local_returns[name], market], axis=1).dropna()
        out[name] = both.cov().iloc[0, 1] / both.iloc[:, 1].var()
    return pd.Series(out)


def reverse_stress(sensitivities, cov, loss):
    """The most likely factor moves that lose `loss` under a linear P&L, and how many standard deviations away."""
    s = sensitivities.reindex(cov.index).to_numpy(dtype=float)
    S = cov.to_numpy(dtype=float)
    variance = float(s @ S @ s)
    k = loss / np.sqrt(variance)
    return {"moves": pd.Series(-loss * S @ s / variance, index=cov.index), "distance": float(k),
            "probability": float(stats.norm.sf(k))}


def repair_correlation(C, floor=1e-6):
    """B1.6: clip eigenvalues at a floor, rebuild, restore the unit diagonal."""
    values, vectors = np.linalg.eigh(np.asarray(C, dtype=float))
    B = vectors @ np.diag(np.maximum(values, floor)) @ vectors.T
    d = np.sqrt(np.diag(B))
    fixed = B / np.outer(d, d)
    return pd.DataFrame(fixed, index=C.index, columns=C.columns) if isinstance(C, pd.DataFrame) else fixed


holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
quantity = holdings[holdings["client_id"] == "C038"].groupby("ticker")["quantity"].sum()
prices = pd.read_csv("prices.csv", parse_dates=["date"])
values = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"][quantity.index] * quantity
currencies = pd.Series("USD", index=values.index)
for name, (start, end) in {"bear": ("2023-11-08", "2026-02-10"), "regime_change": ("2025-05-15", "2026-07-16")}.items():
    moves = window_moves(pd.read_parquet(f"{name}_prices.parquet"), start, end)
    pnl = replay(values, moves, currencies, pd.Series(dtype=float))
    print(f"Haddad family, {name} replay: USD {pnl.sum():,.0f} ({pnl.sum() / values.sum():.1%})")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
print(share_betas(prices.pivot(index="date", columns="ticker", values="close")[quantity.index].pct_change(), index).round(3))
