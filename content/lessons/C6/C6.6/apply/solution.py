import numpy as np
import pandas as pd


def portfolio_inputs(positions, prices, nav, fx_rates, base):
    """Each holding's daily return in the base currency, and its value there on the last date."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    navs = nav.pivot(index="date", columns="fund_id", values="nav")
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    levels = pd.DataFrame({
        row.holding: (closes[row.holding] if row.kind == "share" else navs[row.holding]) * usd[row.currency] / usd[base]
        for row in positions.itertuples()
    })
    values = levels.iloc[-1] * positions.set_index("holding")["quantity"]
    return levels.pct_change().iloc[1:], values


def factor_model(returns, factors):
    data = pd.concat([returns, factors], axis=1, join="inner").dropna()
    Y = data[returns.columns].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(data)), data[factors.columns].to_numpy(dtype=float)])
    coef = np.linalg.lstsq(X, Y, rcond=None)[0]
    specific = pd.Series((Y - X @ coef).var(axis=0, ddof=1) * 252, index=returns.columns)
    return {"loadings": pd.DataFrame(coef[1:].T, index=returns.columns, columns=factors.columns),
            "factor_cov": data[factors.columns].cov() * 252, "specific": specific}


def risk_contributions(weights, cov):
    w = weights.reindex(cov.index).fillna(0.0)
    sigma = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w / sigma
    return pd.DataFrame({"weight": w, "marginal": marginal, "component": w * marginal, "share": w * marginal / sigma})


def factor_contributions(weights, model):
    w = weights.reindex(model["loadings"].index).fillna(0.0)
    b = model["loadings"].T @ w
    specific = float((w ** 2 * model["specific"]).sum())
    sigma = float(np.sqrt(b @ model["factor_cov"] @ b + specific))
    return pd.concat([b * (model["factor_cov"] @ b) / sigma, pd.Series({"specific": specific / sigma})])


positions = pd.read_csv("reyes_montoya_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"])
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
factors = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]

returns, values = portfolio_inputs(positions, prices, nav, fx_rates, "USD")
weights = values / values.sum()
table = risk_contributions(weights, returns.cov() * 252)
model = factor_model(returns, factors)
split = factor_contributions(weights, model)
sigma_model = float(split.sum())
top = table["component"].nlargest(3)

FINDINGS = {
    "value": float(values.sum()),
    "volatility": float(table["component"].sum()),
    "model_volatility": sigma_model,
    "largest": top.index[0], "second": top.index[1], "third": top.index[2],
    "top_three_share": float(top.sum() / table["component"].sum()),
    "equity_exposure": float((model["loadings"].T @ weights)["EQUITY"]),
    "market_share": float(split["EQUITY"] / sigma_model),
    "specific_share": float(split["specific"] / sigma_model),
    "highest_marginal": table["marginal"].idxmax(),
    "sgbe_marginal": float(table.loc["SGBE", "marginal"]),
}
print(table.sort_values("component", ascending=False).round(4).to_string())
for key, value in FINDINGS.items():
    print(f"{key:18s} {value:,.4f}" if isinstance(value, float) else f"{key:18s} {value}")

report = f"""# Reyes-Montoya factor risk attribution

## Method
Today's values set the weights, held constant over the daily US-dollar returns of all nineteen holdings. The sample
covariance splits volatility by holding; regressions on EQUITY, BOND and GOLD plus specific variance produce a
second covariance and the factor split.

## Results
The sample volatility is {FINDINGS['volatility']:.2%} a year and the factor model gives
{FINDINGS['model_volatility']:.2%}. The three largest components are {FINDINGS['largest']}, {FINDINGS['second']} and
{FINDINGS['third']}, together {FINDINGS['top_three_share']:.1%} of the sample risk; EQUITY is
{FINDINGS['market_share']:.1%} of the model's variance.

## Limitations
The model was fitted and judged on the same three-year window. Its three asset-class factors do not name currency,
sector or company-specific risks, and the specific returns are assumed independent. Historical covariance and
factor loadings can change in a sell-off.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
