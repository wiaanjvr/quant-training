import numpy as np
import pandas as pd


def inflation_factors(regressors, threshold=10):
    """Variance inflation factors by column, and the columns whose VIF exceeds the threshold."""
    vifs = pd.Series(np.diag(np.linalg.inv(regressors.corr().to_numpy())), index=regressors.columns)
    return vifs, [name for name in vifs.index if vifs[name] > threshold]


curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
gbp = curves[curves["currency"] == "GBP"].pivot(index="date", columns="tenor", values="yield")
changes = gbp[["3M", "2Y", "5Y", "10Y", "30Y"]].diff().dropna()
print(inflation_factors(changes))
