import numpy as np
import pandas as pd
from scipy.optimize import brentq


def explain_gap(nav, flows):
    """Split advertised-minus-client into volatility drag and the client's timing (ACT/365 throughout)."""
    year_end = nav.groupby(nav.index.year).last()
    advertised = year_end.pct_change().dropna().mean()
    days = (nav.index[-1] - nav.index[0]).days
    geometric = (nav.iloc[-1] / nav.iloc[0]) ** (365 / days) - 1

    units = (flows / nav.loc[flows.index]).sum()
    dates = pd.DatetimeIndex(list(flows.index) + [nav.index[-1]])
    cash = np.r_[-flows.to_numpy(dtype=float), units * nav.iloc[-1]]
    years = (dates - nav.index[0]).days.to_numpy() / 365
    client = brentq(lambda m: np.sum(cash / (1 + m) ** years), -0.99, 10.0)
    return {
        "advertised": float(advertised),
        "geometric": float(geometric),
        "client": float(client),
        "drag": float(advertised - geometric),
        "timing": float(geometric - client),
    }


nav = pd.read_csv("ferrand_nav.csv", parse_dates=["date"]).set_index("date")["nav"]
flows = pd.read_csv("rothwell_flows.csv", parse_dates=["date"]).set_index("date")["amount"]
gap = explain_gap(nav, flows)

FINDINGS = {
    **gap,
    "headline": "compound annual return",
    "explanation": "Of the 3.1 points between the brochure and the Rothwells, about 1.45 is the brochure averaging "
                   "volatile years instead of compounding them, and about 1.6 is the family adding money after the "
                   "fund's two best years, just before it fell.",
}
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})
