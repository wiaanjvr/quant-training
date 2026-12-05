import pandas as pd

bonds = pd.DataFrame({
    "date": pd.to_datetime(["2026-09-30"] * 8),
    "rating": ["A", "A", "A", "BBB", "BBB", "BBB", "BBB", "BB"],
    "spread_bp": [95.0, 110.0, 140.0, 160.0, 175.0, 190.0, 235.0, 410.0],
})


def spread_score(bonds):
    """Within date and rating, the z-score (ddof=1) of the credit spread; NaN in groups of fewer than three."""
    g = bonds.groupby(["date", "rating"])["spread_bp"]
    return ((bonds["spread_bp"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 3)


print(spread_score(bonds).round(2).tolist())
