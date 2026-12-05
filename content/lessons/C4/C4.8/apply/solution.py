import numpy as np
import pandas as pd

from pit import book_to_market, market_cap, monthly_returns
from screening import load


def value_weighted(returns, weights, mask):
    """The return of the companies in `mask`, each weighted by its market cap."""
    return (returns[mask] * weights[mask]).sum() / weights[mask].sum()


def size_value_factors(closes, filings, companies, fx):
    """MKT, SMB and HML: Fama-French 2x3 sorts formed at each month end, earned over the following month."""
    returns = monthly_returns(closes)
    caps = market_cap(closes, filings)
    bm = book_to_market(closes, filings, companies, fx)
    first = bm.notna().any(axis=1).idxmax()
    ends = caps.index[caps.index >= first]
    rows = {}
    for formation, earned in zip(ends[:-1], ends[1:]):
        weights = caps.loc[formation].dropna()
        r = returns.loc[earned].reindex(weights.index)
        small = weights <= weights.median()
        value = bm.loc[formation].reindex(weights.index)
        sorted_ = value.notna()
        low, high = value[sorted_].quantile([0.3, 0.7])
        groups = {"L": sorted_ & (value <= low), "M": sorted_ & (value > low) & (value < high), "H": sorted_ & (value >= high)}
        six = {size + level: value_weighted(r, weights, in_size & mask)
               for size, in_size in (("S", small), ("B", ~small)) for level, mask in groups.items()}
        rows[earned] = {
            "MKT": value_weighted(r, weights, pd.Series(True, index=weights.index)),
            "SMB": (six["SL"] + six["SM"] + six["SH"]) / 3 - (six["BL"] + six["BM"] + six["BH"]) / 3,
            "HML": (six["SH"] + six["BH"]) / 2 - (six["SL"] + six["BL"]) / 2,
        }
    return pd.DataFrame(rows).T.rename_axis("date")


companies, filings, closes, fx = load()
factors = size_value_factors(closes, filings, companies, fx)
for name, series in factors.items():
    t = series.mean() / series.std() * np.sqrt(len(series))
    print(f"{name}: {12 * series.mean():.4f} a year, t = {t:.2f}, {len(series)} months")
print(f"correlation of SMB with HML: {factors['SMB'].corr(factors['HML']):.3f}")
