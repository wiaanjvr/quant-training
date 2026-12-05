import pandas as pd


def pareto_names(table, maximise, minimise):
    """Names of rows not dominated by another row, in the table's index order."""
    survivors = []
    for name, row in table.iterrows():
        dominated = False
        for other_name, other in table.iterrows():
            if other_name == name:
                continue
            no_worse = all(other[column] >= row[column] for column in maximise)
            no_worse = no_worse and all(other[column] <= row[column] for column in minimise)
            strict = any(other[column] > row[column] for column in maximise)
            strict = strict or any(other[column] < row[column] for column in minimise)
            if no_worse and strict:
                dominated = True
                break
        if not dominated:
            survivors.append(name)
    return survivors


plans = pd.DataFrame({
    "expected_return": [0.055, 0.062, 0.058, 0.060],
    "income": [0.025, 0.021, 0.028, 0.027],
    "volatility": [0.09, 0.11, 0.12, 0.10],
    "tax_cost": [0.004, 0.006, 0.008, 0.006],
}, index=["one", "two", "three", "four"])
print(pareto_names(plans, ["expected_return", "income"], ["volatility", "tax_cost"]))
