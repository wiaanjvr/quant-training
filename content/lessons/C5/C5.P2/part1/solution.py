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


def _small_table():
    return pd.DataFrame(
        [
            ("Old", "P", 0.6, 0.5, 0.08, 0.05),
            ("Old", "Q", 0.0, 0.0, 0.0, 0.0),
            ("New", "R", 0.4, 0.5, 0.01, 0.02),
        ],
        columns=[
            "sector",
            "ticker",
            "portfolio_weight",
            "benchmark_weight",
            "portfolio_local_return",
            "benchmark_local_return",
        ],
    )


def test_sector_totals_reconcile():
    got = brinson_attribution(_small_table())
    assert abs(got["portfolio_return"] - 0.052) < 1e-12
    assert abs(got["benchmark_return"] - 0.035) < 1e-12
    assert abs(got["effects"].sum().sum() - got["active_return"]) < 1e-12


def test_interaction_and_allocation_are_distinct():
    effects = brinson_attribution(_small_table())["effects"]
    assert abs(effects.loc["Old", "allocation"] - 0.0015) < 1e-12
    assert abs(effects.loc["Old", "interaction"] - 0.003) < 1e-12


rows = pd.read_csv("quarter_holdings.csv")
marchand = brinson_attribution(rows)
print(f"portfolio {marchand['portfolio_return']:.6f}, benchmark {marchand['benchmark_return']:.6f}, "
      f"active {marchand['active_return']:.6f}")
print(marchand["effects"].round(6).to_string())
