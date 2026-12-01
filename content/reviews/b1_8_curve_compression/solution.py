import numpy as np
import pandas as pd


def compress(Y, r):
    """The column means plus the best rank-r approximation of the centred Y, and the share it keeps."""
    means = Y.mean(axis=0)
    U, singular, Vt = np.linalg.svd(Y - means, full_matrices=False)
    approximation = means + U[:, :r] * singular[:r] @ Vt[:r]
    return approximation, float((singular[:r] ** 2).sum() / (singular**2).sum())


tenors = ["3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
curves = pd.read_csv("yield_curves.csv")
Y = curves[curves["currency"] == "USD"].pivot(index="date", columns="tenor", values="yield")[tenors].to_numpy()
for r in (1, 2, 3):
    approximation, share = compress(Y, r)
    print(r, "directions keep", round(share, 4), "| largest miss in basis points:", round(float(np.abs(approximation - Y).max() / 0.0001), 1))
