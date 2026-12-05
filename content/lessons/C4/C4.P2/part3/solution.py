import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

# Parts 1 and 2 (reference): the exposure engine.


def exposures(excess_returns, factors, periods_per_year, lags):
    """Alpha and loadings on all factors at once, with Newey-West (lags > 0) or White (lags = 0) standard errors."""
    data = pd.concat([excess_returns.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    scores = X * residuals[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ meat @ inv))
    t = coef / se
    names = list(data.columns)
    return {"alpha": periods_per_year * coef[0], "alpha_se": periods_per_year * se[0], "alpha_t": t[0],
            "alpha_p": 2 * stats.t.sf(abs(t[0]), n - k), "betas": dict(zip(names, coef[1:])),
            "beta_t": dict(zip(names, t[1:])), "r2": 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum(),
            "residual_vol": np.sqrt(residuals @ residuals / (n - k) * periods_per_year), "n": n}


def rolling_exposures(excess_returns, factors, window):
    """Each factor's loading over the `window` periods ending at each date (classical OLS, all factors together)."""
    data = pd.concat([excess_returns.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    rows = [np.linalg.lstsq(X[end - window:end], y[end - window:end], rcond=None)[0][1:] for end in range(window, len(y) + 1)]
    return pd.DataFrame(rows, index=data.index[window - 1:], columns=data.columns)


def holm(p_values, alpha=0.05):
    """Holm's step-down procedure at family-wise level alpha: True where the hypothesis is rejected, in the given order."""
    p = pd.Series(p_values, dtype=float)
    reject = pd.Series(False, index=p.index)
    for k, label in enumerate(p.sort_values(kind="mergesort").index):
        if p[label] > alpha / (len(p) - k):
            break
        reject[label] = True
    return reject


SIX = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
ASSET = ["EQUITY", "BOND", "GOLD"]

factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
fund = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
strategies = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
books = pd.concat([fund.rename("Wrenfield Smaller Companies Fund"), strategies], axis=1).sub(factors["RF"], axis=0)
assets = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
models = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date").sub(assets["RF"], axis=0)

book_fits = {name: exposures(books[name], factors[SIX], 12, 3) for name in books}
model_fits = {name: exposures(models[name], assets[ASSET], 252, 0) for name in models}
survivors = holm(pd.Series({name: fit["alpha_p"] for name, fit in book_fits.items()}))
rolling = {name: rolling_exposures(books[name], factors[SIX], 36) for name in books}
ranges = pd.DataFrame({name: table.max() - table.min() for name, table in rolling.items()}).T
residual = pd.Series({name: fit["residual_vol"] for name, fit in {**book_fits, **model_fits}.items()})

wrenfield, quality, flagship = book_fits["Wrenfield Smaller Companies Fund"], book_fits["Vale Quality Equity"], model_fits["flagship"]
FINDINGS = {
    "wrenfield_alpha": float(wrenfield["alpha"]),
    "wrenfield_alpha_t": float(wrenfield["alpha_t"]),
    "quality_qual_loading": float(quality["betas"]["QUAL"]),
    "quality_qual_range": float(ranges.loc["Vale Quality Equity", "QUAL"]),
    "flagship_equity_loading": float(flagship["betas"]["EQUITY"]),
    "flagship_bond_loading": float(flagship["betas"]["BOND"]),
    "flagship_alpha": float(flagship["alpha"]),
    "holm_survivors": int(survivors.sum()),
    "least_explained": str(residual.idxmax()),
    "limitations": "These are estimates from four to five years of monthly data for the equity books and three years of "
                   "daily data for the model portfolios, one period in one simulated market; the factors' own premia vary "
                   "and Wrenfield's alpha depends on which factors are in the model. Nothing here forecasts a return.",
}

loadings = pd.DataFrame({name: fit["betas"] for name, fit in book_fits.items()}).T[SIX]
fig, ax = plt.subplots(figsize=(8, 3.5))
image = ax.imshow(loadings.to_numpy(), cmap="RdBu_r", vmin=-1.2, vmax=1.2, aspect="auto")
ax.set_xticks(range(len(SIX)), SIX)
ax.set_yticks(range(len(loadings)), loadings.index)
for i in range(loadings.shape[0]):
    for j in range(loadings.shape[1]):
        ax.text(j, i, f"{loadings.iat[i, j]:+.2f}", ha="center", va="center", fontsize=8)
fig.colorbar(image, ax=ax, label="loading")
ax.set_title("Equity books: loadings on the six factors")


def pct(x):
    return f"{100 * x:.2f}%"


book_lines = "\n".join(
    f"| {name} | {pct(fit['alpha'])} | {fit['alpha_t']:.2f} | {fit['alpha_p']:.3f} | "
    + " | ".join(f"{fit['betas'][f]:+.2f}" for f in SIX) + f" | {fit['r2']:.3f} | {pct(fit['residual_vol'])} |"
    for name, fit in book_fits.items())
model_lines = "\n".join(
    f"| {name} | {pct(fit['alpha'])} | {fit['alpha_t']:.2f} | "
    + " | ".join(f"{fit['betas'][f]:+.3f}" for f in ASSET) + f" | {fit['r2']:.4f} | {pct(fit['residual_vol'])} |"
    for name, fit in model_fits.items())

report = f"""# Factor analysis: the equity books and the model portfolios

## Summary

Every portfolio is explained mostly by what it holds. Vale Quality Equity carries a quality loading of
{quality['betas']['QUAL']:.2f}; Wrenfield is a small-cap value fund (SMB {wrenfield['betas']['SMB']:.2f}, HML
{wrenfield['betas']['HML']:.2f}); the flagship model portfolio's loadings are {flagship['betas']['EQUITY']:.3f} on equities,
{flagship['betas']['BOND']:.3f} on bonds and {flagship['betas']['GOLD']:.3f} on gold. After Holm's correction across the four
equity books, {int(survivors.sum())} alphas are significant at 5%.

## Method

The equity books' monthly excess returns are regressed on the six style factors of the firm's library (MKT_RF, SMB,
HML, MOM, QUAL, LOWVOL), all at once, with Newey-West standard errors (3 lags); alphas are annualised by 12. The model
portfolios' daily excess returns are regressed on three asset-class excess returns (EQUITY, BOND, GOLD) with White's
standard errors; alphas are annualised by 252. The two groups use different factors because they live in different
data: the research universe's factors say nothing about index funds, bonds and gold, and the reverse. Holm's procedure
runs across the four equity books' alphas.

## Exposures

| Equity book | Alpha | t | p | MKT_RF | SMB | HML | MOM | QUAL | LOWVOL | R-squared | Residual vol |
|---|---|---|---|---|---|---|---|---|---|---|---|
{book_lines}

| Model portfolio | Alpha | t | EQUITY | BOND | GOLD | R-squared | Residual vol |
|---|---|---|---|---|---|---|---|
{model_lines}

## Stability

Over 36-month rolling windows, Vale Quality Equity's quality loading moved within a range of
{ranges.loc['Vale Quality Equity', 'QUAL']:.2f}, and its loadings on the other factors by as much as
{ranges.loc['Vale Quality Equity'].drop('QUAL').max():.2f}.
Wrenfield's size loading moved by {ranges.loc['Wrenfield Smaller Companies Fund', 'SMB']:.2f}. Part of each range is a real
drift in holdings and part is the noise of fitting six overlapping factors on 36 points; the loadings above are
averages over periods in which the tilts were not constant.

## Unexplained

The largest residual volatility is {residual.idxmax()}'s, {pct(residual.max())} a year, against
{pct(residual[list(model_fits)].max())} at most for the model portfolios, which are their asset mix almost exactly
(R-squared above 0.99). Wrenfield's six-factor alpha is {pct(wrenfield['alpha'])} with t = {wrenfield['alpha_t']:.2f}, which
does not survive the correction for looking at four books.

## Limitations

The records are short: 55 to 56 months for the equity books, three years of days for the model portfolios, all from
one period of one simulated market. Alphas depend on the factors chosen: Wrenfield's is close to zero against the
three-factor model and {pct(wrenfield['alpha'])} against six, because momentum lost heavily here and Wrenfield leans
slightly towards it. The factors are themselves portfolios whose premia vary and may not persist. Nothing in this
report forecasts a return, and an alpha that is not significant is not proof that there is no skill.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
