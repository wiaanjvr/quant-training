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


def base_attribution(rows, fx):
    """Exact USD attribution: local Brinson effects plus the holding-level currency conversion."""
    local = brinson_attribution(rows)
    needed = {"currency", "start_usd_per_unit", "end_usd_per_unit"}
    if not needed <= set(fx.columns):
        raise ValueError("fx must contain currency, start_usd_per_unit and end_usd_per_unit")
    if fx["currency"].duplicated().any():
        raise ValueError("each currency must have one start and end FX observation")
    if (fx[["start_usd_per_unit", "end_usd_per_unit"]].to_numpy(float) <= 0).any():
        raise ValueError("FX rates must be positive")

    rates = fx.set_index("currency")["end_usd_per_unit"] / fx.set_index("currency")["start_usd_per_unit"] - 1
    if "USD" in rates.index and abs(float(rates.loc["USD"])) > 1e-12:
        raise ValueError("USD FX against the USD base must be zero")
    currencies = set(rows["currency"])
    missing = currencies - set(rates.index)
    if missing:
        raise ValueError(f"missing FX observations for {sorted(missing)}")

    converted = rows.copy()
    converted["fx_return"] = converted["currency"].map(rates)
    converted["portfolio_base"] = (
        (1 + converted["portfolio_local_return"]) * (1 + converted["fx_return"]) - 1
    )
    converted["benchmark_base"] = (
        (1 + converted["benchmark_local_return"]) * (1 + converted["fx_return"]) - 1
    )
    effects = local["effects"].copy()
    currency = {}
    for sector, group in converted.groupby("sector", sort=True):
        local_active = float(
            (group["portfolio_weight"] * group["portfolio_local_return"]).sum()
            - (group["benchmark_weight"] * group["benchmark_local_return"]).sum()
        )
        base_active = float(
            (group["portfolio_weight"] * group["portfolio_base"]).sum()
            - (group["benchmark_weight"] * group["benchmark_base"]).sum()
        )
        currency[sector] = base_active - local_active
    effects["currency"] = pd.Series(currency)
    portfolio_return = float(
        (converted["portfolio_weight"] * converted["portfolio_base"]).sum()
    )
    benchmark_return = float(
        (converted["benchmark_weight"] * converted["benchmark_base"]).sum()
    )
    return {
        "portfolio_return": portfolio_return,
        "benchmark_return": benchmark_return,
        "active_return": portfolio_return - benchmark_return,
        "effects": effects,
        "fx_returns": rates.sort_index(),
    }


rows = pd.read_csv("base_snapshot.csv")
fx = pd.read_csv("fx_snapshot.csv")
marchand = base_attribution(rows, fx)
print(marchand["fx_returns"].round(6).to_dict())
print(marchand["effects"].sum().round(6).to_dict())
print(
    f"portfolio {marchand['portfolio_return']:.6f}, benchmark {marchand['benchmark_return']:.6f}, "
    f"active {marchand['active_return']:.6f}"
)
