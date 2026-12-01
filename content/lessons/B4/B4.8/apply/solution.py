import numpy as np
import pandas as pd


def _fit(y, F):
    """OLS of y on an intercept and the columns of F: coefficients, classical standard errors and R-squared."""
    X = np.column_stack([np.ones(len(y)), F])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    n, k = X.shape
    se = np.sqrt(np.diag(resid @ resid / (n - k) * np.linalg.inv(X.T @ X)))
    return coef, se, 1 - resid @ resid / ((y - y.mean()) ** 2).sum()


def vif_table(indices):
    """Variance inflation factor of each column against the others, indexed by column name."""
    F = indices.to_numpy(dtype=float)
    values = [1 / (1 - _fit(F[:, j], np.delete(F, j, axis=1))[2]) for j in range(F.shape[1])]
    return pd.Series(values, index=indices.columns)


def stability(fund, indices):
    """Coefficients without and with the last month, the latest standard errors, and the VIFs."""
    y, F = fund.to_numpy(dtype=float), indices.to_numpy(dtype=float)
    before = _fit(y[:-1], F[:-1])[0]
    after, se, _ = _fit(y, F)
    return pd.DataFrame({"before": before[1:], "after": after[1:], "se_after": se[1:],
                         "vif": vif_table(indices).to_numpy()}, index=indices.columns)


data = pd.read_csv("six_indices.csv").set_index("month")
fund = data["ashby_fund"]
indices = data.drop(columns="ashby_fund")
table = stability(fund, indices)
print(table.round(3))

levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
month_ends = levels.resample("ME").last().pct_change()
september = round(float(month_ends.loc["2026-09"].iloc[0]), 4)

y, F = fund.to_numpy(), indices.to_numpy()
FINDINGS = {
    "flipped": int((np.sign(table["before"]) != np.sign(table["after"])).sum()),
    "largest_vif": float(table["vif"].max()),
    "r2_before": float(_fit(y[:-1], F[:-1])[2]),
    "r2_after": float(_fit(y, F)[2]),
    "sum_before": float(table["before"].sum()),
    "sum_after": float(table["after"].sum()),
    "universe_beta_after": float(_fit(y, F[:, [0]])[0][1]),
    "september_verified": september == indices.loc["2026-09", "universe"],
    "fault": "model",
}
print(FINDINGS)
