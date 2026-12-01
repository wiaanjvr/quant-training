# Explore: six indices that are nearly one. Nothing here is graded.
import numpy as np
import pandas as pd

data = pd.read_csv("six_indices.csv").set_index("month")
fund = data["ashby_fund"]                       # the client's fund, monthly returns
indices = data.drop(columns="ashby_fund")       # six market indices, monthly returns in USD


def coefficients(y, F):
    X = np.column_stack([np.ones(len(y)), F])
    return np.linalg.lstsq(X, y, rcond=None)[0]


august = coefficients(fund.iloc[:33].to_numpy(), indices.iloc[:33].to_numpy())
september = coefficients(fund.to_numpy(), indices.to_numpy())
print(pd.DataFrame({"august": august[1:], "september": september[1:]}, index=indices.columns).round(3))
print(f"correlation of universe with large_cap: {indices['universe'].corr(indices['large_cap']):.3f}")

index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
