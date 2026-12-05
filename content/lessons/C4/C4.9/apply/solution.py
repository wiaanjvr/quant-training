import numpy as np
import pandas as pd

from pit import market_cap, momentum, monthly_returns, profitability, six_portfolios, volatility
from screening import load


def style_factors(closes, filings):
    """MOM, QUAL and LOWVOL from 2x3 sorts on size and each signal, formed at month ends, earned the next month."""
    returns = monthly_returns(closes)
    caps = market_cap(closes, filings)
    ends = caps.index
    signals = {"MOM": momentum(closes.loc[ends]), "QUAL": profitability(closes, filings),
               "LOWVOL": volatility(returns).reindex(ends)}
    factors = {}
    for name, signal in signals.items():
        six = six_portfolios(signal, caps, returns)
        high_minus_low = (six["SH"] + six["BH"]) / 2 - (six["SL"] + six["BL"]) / 2
        factors[name] = -high_minus_low if name == "LOWVOL" else high_minus_low
    return pd.DataFrame(factors).rename_axis("date")


def newey_west_t(returns, lags=3):
    """The mean over its Newey-West standard error (Bartlett weights 1 - l/(lags + 1), no small-sample factor)."""
    x = np.asarray(returns, dtype=float)
    deviations = x - x.mean()
    long_run = deviations @ deviations + 2 * sum(
        (1 - lag / (lags + 1)) * (deviations[lag:] @ deviations[:-lag]) for lag in range(1, lags + 1))
    return x.mean() / np.sqrt(long_run / len(x) ** 2)


def factor_report(factors):
    """Each factor's premium, Newey-West t, worst month, worst twelve months, deepest drawdown and hit rate."""
    rows = {}
    for name in factors.columns:
        r = factors[name].dropna()
        growth = (1 + r).cumprod().to_numpy()
        peak = np.maximum.accumulate(np.r_[1.0, growth])[1:]
        rows[name] = {
            "mean": 12 * r.mean(),
            "t": newey_west_t(r),
            "worst_month": r.min(),
            "worst_12m": ((1 + r).rolling(12).apply(np.prod, raw=True) - 1).min(),
            "max_drawdown": (growth / peak - 1).min(),
            "positive_share": (r > 0).mean(),
        }
    return pd.DataFrame(rows).T[["mean", "t", "worst_month", "worst_12m", "max_drawdown", "positive_share"]]


companies, filings, closes, fx = load()
factors = style_factors(closes, filings)
print(factor_report(factors).round(4))
