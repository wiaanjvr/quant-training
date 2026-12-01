import numpy as np
import pandas as pd


def factor_regression(asset_returns, factors):
    """Regress an asset on every factor at once, with an intercept, on the dates all of them share."""
    data = pd.concat([asset_returns.rename("__asset__"), factors], axis=1).dropna()
    y = data["__asset__"].to_numpy(float)
    names = list(factors.columns)
    X = np.column_stack([np.ones(len(data))] + [data[name].to_numpy(float) for name in names])
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    s2 = residuals @ residuals / (n - k)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return {"alpha": 252 * coef[0], "alpha_t": coef[0] / se[0],
            "betas": {name: float(value) for name, value in zip(names, coef[1:])},
            "r2": 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum(),
            "residuals": pd.Series(residuals, index=data.index)}


navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
sgbe = navs["SGBE"].pct_change()
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
ten_year = curves[(curves["currency"] == "USD") & (curves["tenor"] == "10Y")].set_index("date")["yield"]

alone = factor_regression(sgbe, market.to_frame("index"))
both = factor_regression(sgbe, pd.DataFrame({"index": market, "yield_change": ten_year.diff()}))
residual_corr = alone["residuals"].corr(ten_year.diff())

FINDINGS = {
    "alpha_vs_index": float(alone["alpha"]),
    "alpha_t_vs_index": float(alone["alpha_t"]),
    "residual_yield_correlation": float(residual_corr),
    "equity_beta_with_yields": both["betas"]["index"],
    "alpha_with_yields": float(both["alpha"]),
    "r2_with_yields": float(both["r2"]),
    "alpha_is_skill": False,
    "explanation": "SGBE is a passive government bond fund measured against a share index; its leftover is the bond "
                   "market, which its residuals track almost exactly, and what remains once yields are included is "
                   "the bonds' interest income, not skill.",
}
print(FINDINGS)
