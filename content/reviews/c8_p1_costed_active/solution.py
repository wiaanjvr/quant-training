import pandas as pd


def costed_active(
    portfolio_gross,
    benchmark_gross,
    portfolio_turnover,
    benchmark_turnover,
    cost_bps=25.0,
):
    """Return monthly net active returns after like-for-like turnover costs."""
    if cost_bps < 0:
        raise ValueError("Trading costs cannot be negative.")
    rows = pd.concat(
        [
            pd.Series(portfolio_gross).rename("portfolio"),
            pd.Series(benchmark_gross).rename("benchmark"),
            pd.Series(portfolio_turnover).rename("portfolio_turnover"),
            pd.Series(benchmark_turnover).rename("benchmark_turnover"),
        ],
        axis=1,
    ).dropna().sort_index()
    rate = cost_bps / 10_000
    portfolio_net = rows["portfolio"] - rows["portfolio_turnover"] * rate
    benchmark_net = rows["benchmark"] - rows["benchmark_turnover"] * rate
    return (portfolio_net - benchmark_net).rename("active_net")
