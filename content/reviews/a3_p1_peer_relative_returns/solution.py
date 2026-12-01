import numpy as np
import pandas as pd


def profile_zscores(clients):
    """Each client's one-year return, winsorised across all clients, as a z-score within their risk profile."""
    returns = clients["one_year_return"].astype(float)
    clipped = returns.clip(returns.quantile(0.05), returns.quantile(0.95))
    by_profile = clipped.groupby(clients["risk_profile"])
    spread = by_profile.transform("std")
    return ((clipped - by_profile.transform("mean")) / spread).where(spread > 0).rename("z")


clients = pd.DataFrame(
    {
        "risk_profile": ["cautious", "balanced", "cautious", "adventurous", "balanced", "cautious", "adventurous"],
        "one_year_return": [0.041, 0.063, 0.028, 0.094, np.nan, 0.035, 0.612],
    },
    index=pd.Index(["C001", "C002", "C003", "C004", "C005", "C006", "C007"], name="client_id"),
)
print(profile_zscores(clients))
