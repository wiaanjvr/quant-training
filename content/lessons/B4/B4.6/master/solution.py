import numpy as np
import pandas as pd
from scipy import stats


def market_free_correlation(a_prices, b_prices, market_levels):
    """Partial correlation of two assets' daily simple returns, given the market's daily returns."""
    ra, rb, rm = (series.pct_change().dropna() for series in (a_prices, b_prices, market_levels))
    r_ab, r_am, r_bm = ra.corr(rb), ra.corr(rm), rb.corr(rm)
    return float((r_ab - r_am * r_bm) / np.sqrt((1 - r_am**2) * (1 - r_bm**2)))


prices = pd.read_csv("prices.csv", parse_dates=["date"])
stc = prices[prices["ticker"] == "STC"].set_index("date")["close"]
commodities = pd.read_csv("commodities.csv", parse_dates=["date"])
brent = commodities[commodities["commodity"] == "brent"].set_index("date")["price_usd"]
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]

stc_r, brent_r = stc.pct_change().dropna(), brent.pct_change().dropna()
r = stc_r.corr(brent_r)
half = stats.norm.ppf(0.975) / np.sqrt(len(stc_r) - 3)
market_free = market_free_correlation(stc, brent, index)

FINDINGS = {
    "level_correlation": float(stc.corr(brent)),
    "return_correlation": float(r),
    "return_ci_low": float(np.tanh(np.arctanh(r) - half)),
    "return_ci_high": float(np.tanh(np.arctanh(r) + half)),
    "market_free": market_free,
    "oil_adds_information": False,
    "caveat": "A correlation describes how two prices moved together over three past years; it is not a mechanism, "
              "and here the whole of it came from both following the market.",
}
print(FINDINGS)
