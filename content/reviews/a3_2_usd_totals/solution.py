import numpy as np


def usd_totals(values, usd_per_unit):
    """Each account's total in US dollars: amounts converted at their column's rate, added across."""
    return (values * usd_per_unit).sum(axis=1)  # (m, k) * (k,): each rate applies to its own column
