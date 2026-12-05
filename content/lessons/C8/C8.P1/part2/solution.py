import numpy as np
import pandas as pd

from engine import backtest


def factor_targets(panel):
    """Equal-weight the top preregistered score quintile at each date."""
    data = panel.loc[
        panel["score"].notna(), ["date", "company_id", "score"]
    ].sort_values(["date", "company_id"])
    data = data.copy()
    data["quintile"] = data.groupby("date", sort=False)["score"].transform(
        lambda score: pd.qcut(
            score.rank(method="first"), 5, labels=False
        )
        + 1
    )
    selected = data.loc[data["quintile"] == 5].copy()
    selected["weight"] = 1 / selected.groupby("date")[
        "company_id"
    ].transform("count")
    return (
        selected[["date", "company_id", "weight"]]
        .sort_values(["date", "company_id"])
        .reset_index(drop=True)
    )


def benchmark_targets(panel):
    """Equal-weight every company in each point-in-time universe."""
    data = panel[["date", "company_id"]].sort_values(
        ["date", "company_id"]
    ).copy()
    data["weight"] = 1 / data.groupby("date")["company_id"].transform("count")
    return data.reset_index(drop=True)


def _wide_targets(long):
    return long.pivot(index="date", columns="company_id", values="weight").fillna(0.0)


def costed_model(panel, factors, cost_bps=25.0):
    """Backtest the factor and point-in-time benchmark by the same engine."""
    if not np.isfinite(cost_bps) or cost_bps < 0:
        raise ValueError("Trading costs cannot be negative.")
    returns = (
        panel.pivot(
            index="return_date", columns="company_id", values="next_return"
        )
        .sort_index()
    )
    risk_free = pd.Series(factors["RF"]).reindex(returns.index)
    portfolio = backtest(
        _wide_targets(factor_targets(panel)),
        returns,
        cost_bps=cost_bps,
        periods_per_year=12,
        risk_free=risk_free,
    )
    benchmark = backtest(
        _wide_targets(benchmark_targets(panel)),
        returns,
        cost_bps=cost_bps,
        periods_per_year=12,
        risk_free=risk_free,
    )
    return {
        "portfolio": portfolio,
        "benchmark": benchmark,
        "active": portfolio["net"] - benchmark["net"],
    }


def _tiny_model():
    dates = pd.to_datetime(["2035-01-03", "2035-01-06", "2035-01-07"])
    returns = pd.DataFrame(
        {"A": [0.10, 0.00, 0.05], "B": [0.00, 0.10, -0.05]},
        index=dates,
    )
    weights = pd.DataFrame(
        {"A": [0.5], "B": [0.5]}, index=pd.to_datetime(["2035-01-03"])
    )
    return weights, returns


def test_top_quintile_is_equal_weighted():
    panel = pd.DataFrame(
        {
            "date": [pd.Timestamp("2036-01-31")] * 10,
            "company_id": list(range(1, 11)),
            "score": list(range(10)),
        }
    )
    selected = factor_targets(panel)
    assert list(selected["company_id"]) == [9, 10]
    assert np.allclose(selected["weight"], [0.5, 0.5])


def test_target_earns_the_next_row_only():
    weights, returns = _tiny_model()
    result = backtest(weights, returns, cost_bps=0.0, periods_per_year=252)
    assert result["gross"].iloc[0] == 0.0
    assert np.isclose(result["gross"].iloc[1], 0.05)


def test_cost_is_paid_on_turnover():
    _, returns = _tiny_model()
    weights = pd.DataFrame(
        {"A": [1.0], "B": [0.0]}, index=pd.to_datetime(["2035-01-03"])
    )
    result = backtest(weights, returns, cost_bps=100.0, periods_per_year=252)
    assert np.isclose(result["turnover"].iloc[1], 1.0)
    assert np.isclose(result["net"].iloc[1], -0.01)


panel = pd.read_parquet("signal_panel.parquet")
factors = pd.read_csv(
    "factors_monthly.csv", parse_dates=["date"]
).set_index("date")
model = costed_model(panel, factors, 25.0)
gross = costed_model(panel, factors, 0.0)
active = model["active"]
FINDINGS = {
    "cost_bps": 25.0,
    "portfolio_annual_return": model["portfolio"]["annual_return"],
    "portfolio_volatility": model["portfolio"]["volatility"],
    "portfolio_sharpe": model["portfolio"]["sharpe"],
    "portfolio_max_drawdown": model["portfolio"]["max_drawdown"],
    "portfolio_turnover": model["portfolio"]["average_turnover"],
    "benchmark_annual_return": model["benchmark"]["annual_return"],
    "benchmark_sharpe": model["benchmark"]["sharpe"],
    "active_return": float(12 * active.mean()),
    "active_t": float(
        active.mean() / (active.std(ddof=1) / np.sqrt(len(active)))
    ),
    "cost_drag": float(
        gross["portfolio"]["annual_return"]
        - model["portfolio"]["annual_return"]
    ),
    "limitations": (
        "This is one fixed-rule path on simulated monthly prices. Flat costs are an implementation assumption, "
        "the 65-month record is noisy, and historical net active return is not a forecast of future return."
    ),
}

report = f"""# Costed founder-score portfolio

## Hypothesis
The preregistered test asks whether the point-in-time top founder-score quintile earns a net active return after
equal treatment of both portfolios' turnover. Positive gross performance before costs is not the decision test.

## Method
Formation-date targets are equal-weighted and the reviewed event-ordered engine maps each target to the first
return after its decision. Both the factor portfolio and the complete-universe benchmark pay 25 basis points on
one-way turnover and earn the same monthly USD risk-free rate on unused cash.

## Results
The factor portfolio's annual return was {FINDINGS['portfolio_annual_return']:.6f}, volatility
{FINDINGS['portfolio_volatility']:.6f}, Sharpe ratio {FINDINGS['portfolio_sharpe']:.6f}, and maximum drawdown
{FINDINGS['portfolio_max_drawdown']:.6f}. Its benchmark annual return was
{FINDINGS['benchmark_annual_return']:.6f}. The active return was {FINDINGS['active_return']:.6f} a year
with t-statistic {FINDINGS['active_t']:.4f}. The 25-basis-point cost drag was
{FINDINGS['cost_drag']:.6f} a year.

## Limitations
The small active difference belongs to one simulated path and is far smaller than its uncertainty. A flat
transaction-cost rate omits changing spreads, market impact and participation, while future prices, fees and
liquidity can differ. No result here predicts profit or authorises a client allocation.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(FINDINGS)
