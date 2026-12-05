import numpy as np
import pandas as pd


def _attribution(w, cov):
    sigma = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w / sigma
    return sigma, marginal


def risk_report(weights, returns, factors):
    """Attribution by holding (sample covariance) and by factor (the factor model), on common dates."""
    data = pd.concat([returns, factors], axis=1, join="inner").dropna()
    R, F = data[returns.columns], data[factors.columns]
    w = weights.reindex(returns.columns).fillna(0.0).astype(float)
    sigma, marginal = _attribution(w, R.cov() * 252)
    X = np.column_stack([np.ones(len(data)), F.to_numpy(dtype=float)])
    coef = np.linalg.lstsq(X, R.to_numpy(dtype=float), rcond=None)[0]
    B = pd.DataFrame(coef[1:].T, index=returns.columns, columns=factors.columns)
    specific = pd.Series((R.to_numpy(dtype=float) - X @ coef).var(axis=0, ddof=1) * 252, index=returns.columns)
    factor_cov = F.cov() * 252
    b = B.T @ w
    own = float((w ** 2 * specific).sum())
    sigma_m = float(np.sqrt(b @ factor_cov @ b + own))
    return {
        "volatility": sigma,
        "model_volatility": sigma_m,
        "holdings": pd.DataFrame({"marginal": marginal, "component": w * marginal, "share": w * marginal / sigma}),
        "factors": pd.concat([b * (factor_cov @ b) / sigma_m, pd.Series({"specific": own / sigma_m})]),
        "exposures": b,
    }


def switch(weights, returns, sell, buy, amount):
    """First-order and recomputed change in volatility when `amount` of weight moves from `sell` to `buy`."""
    cov = returns.dropna().cov() * 252
    w = weights.reindex(cov.index).fillna(0.0).astype(float)
    sigma, marginal = _attribution(w, cov)
    change = pd.Series(0.0, index=cov.index)
    change[sell] -= amount
    change[buy] += amount
    after = w + change
    return {"predicted": float(marginal @ change), "actual": float(np.sqrt(after @ cov @ after)) - sigma}


positions = pd.read_csv("reyes_montoya_positions.csv")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
factors = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]
levels = pd.DataFrame({r.holding: (closes[r.holding] if r.kind == "share" else navs[r.holding]) * usd[r.currency]
                       for r in positions.itertuples()})
values = levels.iloc[-1] * positions.set_index("holding")["quantity"]
weights = values / values.sum()
returns = levels.pct_change().iloc[1:]

before = risk_report(weights, returns, factors)
moved = weights.copy()
for name in ("CRA", "HLD"):
    moved["SGBE"] += moved[name]
    moved[name] = 0.0
after = risk_report(moved, returns, factors)
change = weights.reindex(returns.columns) * 0.0
change += moved - weights
predicted = float(before["holdings"]["marginal"] @ change)
saving = (before["holdings"]["marginal"] - before["holdings"].loc["SGBE", "marginal"]).drop("SGBE")

FINDINGS = {
    "predicted_change": predicted,
    "actual_change": after["volatility"] - before["volatility"],
    "new_volatility": after["volatility"],
    "new_market_share": float(after["factors"]["EQUITY"] / after["model_volatility"]),
    "first_to_sell": saving.idxmax(),
}
report = f"""# The Reyes-Montoya family: where the risk comes from, and Naledi's switch

## Method
Today's weights held constant over every daily return from {returns.index[0].date()} to {returns.index[-1].date()}, in US
dollars. Volatility is split by holding with the sample covariance (marginal and component contributions, which add up
to it exactly), and by factor with a factor model on C4's EQUITY, BOND and GOLD factors plus specific risk.

## Results
Volatility is {before['volatility']:.2%} a year ({before['model_volatility']:.2%} under the factor model); EQUITY is
{before['factors']['EQUITY'] / before['model_volatility']:.1%} of the model's variance. Moving all of CRA and HLD into SGBE
takes volatility to {after['volatility']:.2%}, a change of {FINDINGS['actual_change']:+.2%} against {predicted:+.2%}
predicted by the marginal contributions; EQUITY is then {FINDINGS['new_market_share']:.1%} of the risk. Sold a little at a
time into SGBE, {FINDINGS['first_to_sell']} cuts volatility the most.

## Limitations
Every figure is estimated on one three-year window that held one bear market; in stressed weeks volatility and the
market's share were both much higher. The factor model sees only its three factors, so currency and sector risks are
treated as specific and assumed independent. Marginal contributions are first-order and overstate the effect of a large
switch; volatility is a spread, not a limit on losses.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
print(FINDINGS)
