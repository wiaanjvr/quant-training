import numpy as np
import pandas as pd


def curve_pca(changes):
    """Each principal component's share of the variance, and the first component's signed loadings."""
    centred = changes - changes.mean(axis=0)
    _, singular, Vt = np.linalg.svd(centred, full_matrices=False)
    ratios = singular**2 / (singular**2).sum()
    first = Vt[0] if Vt[0].sum() > 0 else -Vt[0]
    return ratios, first


tenors = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
curves = pd.read_csv("yield_curves.csv")
dollar = curves[curves["currency"] == "USD"].pivot(index="date", columns="tenor", values="yield")[tenors]
ratios, first = curve_pca(dollar.diff().iloc[1:].to_numpy())
print("shares:", ratios.round(3))
print("first component:", dict(zip(tenors, first.round(2))))
