import numpy as np
import pandas as pd


def days_to_sell(quantities, advs, participation=0.2):
    """Whole business days to sell each holding at the desk's pace."""
    return np.ceil(quantities / (participation * advs.reindex(quantities.index))).astype(int)


def cash_within(values, quantities, advs, horizon, participation=0.2):
    """Share of the total value sold within `horizon` days, each holding in equal daily slices."""
    days = days_to_sell(quantities, advs, participation).reindex(values.index)
    return float((values * np.minimum(1.0, horizon / days)).sum() / values.sum())


def effective_number(values):
    w = values / values.sum()
    return float(1 / (w ** 2).sum())
