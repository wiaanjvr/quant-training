# Part 2, USD currency attribution. Part 1's reference solution follows.
import pandas as pd


def brinson_attribution(rows):
    """Return sector allocation, selection and interaction effects for one local-currency period."""
    required = {
        "sector",
        "portfolio_weight",
        "benchmark_weight",
        "portfolio_local_return",
        "benchmark_local_return",
    }
    if not required <= set(rows.columns):
        raise ValueError("rows must contain sector, portfolio and benchmark weights, and local returns")
    if abs(float(rows["portfolio_weight"].sum()) - 1.0) > 1e-9:
        raise ValueError("portfolio weights must sum to one")
    if abs(float(rows["benchmark_weight"].sum()) - 1.0) > 1e-9:
        raise ValueError("benchmark weights must sum to one")

    portfolio = rows.groupby("sector", sort=True).apply(
        lambda group: pd.Series(
            {
                "weight": group["portfolio_weight"].sum(),
                "return": (group["portfolio_weight"] * group["portfolio_local_return"]).sum()
                / group["portfolio_weight"].sum(),
            }
        ),
        include_groups=False,
    )
    benchmark = rows.groupby("sector", sort=True).apply(
        lambda group: pd.Series(
            {
                "weight": group["benchmark_weight"].sum(),
                "return": (group["benchmark_weight"] * group["benchmark_local_return"]).sum()
                / group["benchmark_weight"].sum(),
            }
        ),
        include_groups=False,
    )
    if (portfolio["weight"] <= 0).any() or (benchmark["weight"] <= 0).any():
        raise ValueError("every sector needs a positive portfolio and benchmark weight")

    portfolio_return = float((portfolio["weight"] * portfolio["return"]).sum())
    benchmark_return = float((benchmark["weight"] * benchmark["return"]).sum())
    weight_gap = portfolio["weight"] - benchmark["weight"]
    return_gap = portfolio["return"] - benchmark["return"]
    effects = pd.DataFrame(
        {
            "allocation": weight_gap * (benchmark["return"] - benchmark_return),
            "selection": benchmark["weight"] * return_gap,
            "interaction": weight_gap * return_gap,
        }
    )
    return {
        "portfolio_return": portfolio_return,
        "benchmark_return": benchmark_return,
        "active_return": portfolio_return - benchmark_return,
        "effects": effects,
    }


# Build base_attribution here.
