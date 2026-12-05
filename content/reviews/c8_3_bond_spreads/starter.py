import pandas as pd

bonds = pd.DataFrame({
    "date": pd.to_datetime(["2026-09-30"] * 8),
    "rating": ["A", "A", "A", "BBB", "BBB", "BBB", "BBB", "BB"],
    "spread_bp": [95.0, 110.0, 140.0, 160.0, 175.0, 190.0, 235.0, 410.0],
})

# spread_score(bonds)
