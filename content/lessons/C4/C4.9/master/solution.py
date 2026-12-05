import numpy as np
import pandas as pd

FACTOR_NAMES = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]


def regression(y, factors, lags=3):
    """OLS of y on the factors (an intercept first), with Newey-West standard errors, on the months all share.
    Returns a table of coefficients, standard errors and t-statistics, and the months used."""
    data = pd.concat([y.rename("__y__"), factors], axis=1).dropna()
    values = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(values)), data.to_numpy(float)])
    coef = np.linalg.lstsq(X, values, rcond=None)[0]
    scores = X * (values - X @ coef)[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ meat @ inv))
    table = pd.DataFrame({"coef": coef, "se": se, "t": coef / se}, index=["alpha"] + list(data.columns))
    return table, data.index


def rolling_loading(excess_returns, factors, name, window=36):
    """The loading on `name` from the regression on all factors over the `window` months ending at each date."""
    data = pd.concat([excess_returns.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    column = 1 + list(data.columns).index(name)
    values = [np.linalg.lstsq(X[end - window:end], y[end - window:end], rcond=None)[0][column]
              for end in range(window, len(y) + 1)]
    return pd.Series(values, index=data.index[window - 1:], name=name)


factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
returns = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
excess = returns.sub(factors["RF"], axis=0)

qual = factors["QUAL"].dropna()
premium, _ = regression(qual, pd.DataFrame(index=qual.index))       # a constant alone: the mean and its t
worst_12m = ((1 + qual).rolling(12).apply(np.prod, raw=True) - 1).min()
quality, months = regression(excess["Vale Quality Equity"], factors[FACTOR_NAMES])
core, _ = regression(excess["Vale Core Equity"], factors[FACTOR_NAMES])
rolling = rolling_loading(excess["Vale Quality Equity"], factors[FACTOR_NAMES], "QUAL")

FINDINGS = {
    "qual_premium": float(12 * premium.loc["alpha", "coef"]),
    "qual_premium_t": float(premium.loc["alpha", "t"]),
    "qual_worst_12m": float(worst_12m),
    "quality_loading": float(quality.loc["QUAL", "coef"]),
    "quality_loading_t": float(quality.loc["QUAL", "t"]),
    "core_quality_loading": float(core.loc["QUAL", "coef"]),
    "quality_tilt_contribution": float(quality.loc["QUAL", "coef"] * 12 * factors.loc[months, "QUAL"].mean()),
    "rolling_quality_min": float(rolling.min()),
    "rolling_quality_max": float(rolling.max()),
    "measurable_tilt": bool(abs(quality.loc["QUAL", "t"]) > 2),
    "reliable_premium": bool(abs(premium.loc["alpha", "t"]) > 2),
    "explanation": "Vale Quality Equity measurably owns quality, with a loading near 0.8 that is far from zero, while "
                   "Vale Core Equity does not. The quality factor itself has paid little that this record can tell from "
                   "luck and lost about a tenth in its worst year, so quality is a preference we act on, not a promised "
                   "source of return.",
}
report = f"""# Quality in the firm's equity strategies

## Findings

Vale Quality Equity carries a measurable quality tilt: its loading on QUAL is {FINDINGS['quality_loading']:.2f} with a
Newey-West t-statistic of {FINDINGS['quality_loading_t']:.1f}, while Vale Core Equity's is {FINDINGS['core_quality_loading']:.2f}.
Over the 36-month windows the loading moved between {FINDINGS['rolling_quality_min']:.2f} and {FINDINGS['rolling_quality_max']:.2f}.
The quality factor itself returned {100 * FINDINGS['qual_premium']:.2f}% a year with a t-statistic of
{FINDINGS['qual_premium_t']:.2f}, and lost {100 * FINDINGS['qual_worst_12m']:.1f}% in its worst 12 months; the tilt added about
{100 * FINDINGS['quality_tilt_contribution']:.2f}% a year that this record cannot tell from luck.

## Limitations

Four and a half years of one simulated market, with factors whose premia vary from period to period. A measurable tilt
is not a source of return, and a premium the record cannot detect is not proof that none exists. Nothing here is a
forecast, and the rolling loading mixes real drift with estimation noise.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
for key, value in FINDINGS.items():
    print(f"{key}: {value}")
