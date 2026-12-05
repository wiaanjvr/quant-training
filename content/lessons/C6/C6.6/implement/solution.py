import numpy as np
import pandas as pd


def factor_model(returns, factors):
    """OLS of every holding on all the factors (with an intercept), on common dates; annualised by 252."""
    data = pd.concat([returns, factors], axis=1, join="inner").dropna()
    Y = data[returns.columns].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(data)), data[factors.columns].to_numpy(dtype=float)])
    coef = np.linalg.lstsq(X, Y, rcond=None)[0]
    residuals = Y - X @ coef
    specific = pd.Series(residuals.var(axis=0, ddof=1) * 252, index=returns.columns)
    total = pd.Series(Y.var(axis=0, ddof=1) * 252, index=returns.columns)
    return {
        "loadings": pd.DataFrame(coef[1:].T, index=returns.columns, columns=factors.columns),
        "factor_cov": data[factors.columns].cov() * 252,
        "specific": specific,
        "r_squared": 1 - specific / total,
    }


def model_covariance(model):
    """B Sigma_f B' + diag(specific), labelled by holding."""
    B = model["loadings"]
    return B @ model["factor_cov"] @ B.T + np.diag(model["specific"].to_numpy())


def _aligned(weights, names):
    unknown = set(weights.index) - set(names)
    if unknown:
        raise KeyError(f"no risk figures for {sorted(unknown)}")
    return weights.reindex(names).fillna(0.0).astype(float)


def risk_contributions(weights, cov):
    """Marginal and component contributions to volatility; the components add up to it."""
    w = _aligned(weights, cov.index)
    sigma = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w / sigma
    return pd.DataFrame({"weight": w, "marginal": marginal, "component": w * marginal, "share": w * marginal / sigma})


def factor_contributions(weights, model):
    """The model's volatility split into one component per factor and a specific component."""
    w = _aligned(weights, model["loadings"].index)
    b = model["loadings"].T @ w
    specific = float((w ** 2 * model["specific"]).sum())
    sigma = float(np.sqrt(b @ model["factor_cov"] @ b + specific))
    parts = b * (model["factor_cov"] @ b) / sigma
    return pd.concat([parts, pd.Series({"specific": specific / sigma})])


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
funds = nav[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
factors = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]
model = factor_model(funds, factors)
flagship = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
print(model["loadings"].round(3))
print(risk_contributions(flagship, funds.cov() * 252).round(4))
print(factor_contributions(flagship, model).round(5))
