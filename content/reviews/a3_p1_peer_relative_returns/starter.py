import numpy as np
import pandas as pd


def profile_zscores(clients):
    """Each client's one-year return, winsorised across all clients, as a z-score within their risk profile."""
    ...


clients = pd.DataFrame(
    {
        "risk_profile": ["cautious", "balanced", "cautious", "adventurous", "balanced", "cautious", "adventurous"],
        "one_year_return": [0.041, 0.063, 0.028, 0.094, np.nan, 0.035, 0.612],
    },
    index=pd.Index(["C001", "C002", "C003", "C004", "C005", "C006", "C007"], name="client_id"),
)
