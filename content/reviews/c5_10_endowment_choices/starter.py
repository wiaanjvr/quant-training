import pandas as pd


def pareto_names(table, maximise, minimise):
    """Names of rows not dominated by another row, in the table's index order."""
    pass


plans = pd.DataFrame({
    "expected_return": [0.055, 0.062, 0.058, 0.060],
    "income": [0.025, 0.021, 0.028, 0.027],
    "volatility": [0.09, 0.11, 0.12, 0.10],
    "tax_cost": [0.004, 0.006, 0.008, 0.006],
}, index=["one", "two", "three", "four"])
