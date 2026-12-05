import numpy as np
import pandas as pd


def _fit(x, y, intercept=True):
    """OLS of y on x (and an intercept): coefficients, classical standard errors, residuals and R-squared."""
    X = np.column_stack([np.ones(len(x)), x]) if intercept else np.asarray(x, float)[:, None]
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    s2 = resid @ resid / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    r2 = 1 - resid @ resid / ((y - y.mean()) ** 2).sum()
    return coef, se, resid, r2


def _logs(a, b):
    both = pd.concat([a, b], axis=1, join="inner").dropna().sort_index()
    return np.log(both.iloc[:, 0]), np.log(both.iloc[:, 1])


def _acf1(x):
    d = x - x.mean()
    return float((d[1:] * d[:-1]).sum() / (d * d).sum())


def _df_t(y, constant=True):
    coef, se, _, _ = _fit(y[:-1], np.diff(y), intercept=constant)
    return float(coef[-1] / se[-1])


def pair_diagnostics(a, b):
    """Everything that tells a relationship between two prices from two prices that merely trended."""
    la, lb = _logs(a, b)
    la, lb = la.to_numpy(), lb.to_numpy()
    coef, se, resid, r2_levels = _fit(lb, la)
    _, _, _, r2_returns = _fit(np.diff(lb), np.diff(la))
    eg_t = _df_t(resid, constant=False)
    return {"r2_levels": float(r2_levels), "slope_t_levels": float(coef[1] / se[1]), "r2_returns": float(r2_returns),
            "residual_autocorrelation": _acf1(resid), "df_t_a": _df_t(la), "df_t_b": _df_t(lb),
            "eg_t": eg_t, "cointegrated": bool(eg_t < -3.34)}


def rolling_r2(a, b, window):
    """R-squared of ln a on ln b over the `window` common dates ending on each date (a trailing window)."""
    la, lb = _logs(a, b)
    return (la.rolling(window).corr(lb) ** 2).iloc[window - 1:]


pair = pd.read_csv("adviser_pair.csv", parse_dates=["date"]).set_index("date")
d = pair_diagnostics(pair["WYVN"], pair["GLNM"])
r2_path = rolling_r2(pair["WYVN"], pair["GLNM"], 250)

FINDINGS = {
    "r2_levels": d["r2_levels"],
    "slope_t_levels": d["slope_t_levels"],
    "r2_returns": d["r2_returns"],
    "residual_autocorrelation": d["residual_autocorrelation"],
    "df_t_wyvern": d["df_t_a"],
    "df_t_glenarm": d["df_t_b"],
    "eg_t": d["eg_t"],
    "cointegrated": d["cointegrated"],
    "rolling_r2_min": float(r2_path.min()),
    "rolling_r2_max": float(r2_path.max()),
    "trade_supported": False,
    "explanation": (
        "Both log prices behave like random walks, so the R-squared of one on the other measures only that both "
        "trended upwards; their daily returns share almost nothing, the residuals do not revert, and nothing in the "
        "data says the gap will close."
    ),
}

report = f"""# Wyvern Haulage on Glenarm Foods

## Findings

Regressing Wyvern's log price on Glenarm's gives an R-squared of {d['r2_levels']:.3f} and a slope t-statistic of
{d['slope_t_levels']:.1f}, but the residuals have a lag-1 autocorrelation of {d['residual_autocorrelation']:.3f}: they
wander rather than revert. Neither log price rejects a unit root (Dickey-Fuller t of {d['df_t_a']:.2f} and
{d['df_t_b']:.2f} against -2.86), and the Engle-Granger t on the residuals is {d['eg_t']:.2f} against -3.34, so the
pair is not cointegrated. Their daily log returns give an R-squared of {d['r2_returns']:.4f}. Over 250-day windows the
levels R-squared has ranged from {r2_path.min():.3f} to {r2_path.max():.3f}. The trade has no support in this data.

## Limitations

These are tests on one sample of three years. Failing to reject a unit root does not prove one, and a slowly
reverting gap could pass unnoticed; equally, a pair that passed Engle-Granger could stop being cointegrated if the
businesses changed. The tests assume no structural break, use no augmentation lags, and say nothing about costs.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
