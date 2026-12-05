import numpy as np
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
    missing = set(rows["currency"]) - set(rates.index)
    if missing:
        raise ValueError(f"missing FX observations for {sorted(missing)}")
    converted = rows.copy()
    converted["fx_return"] = converted["currency"].map(rates)
    converted["portfolio_base"] = (1 + converted["portfolio_local_return"]) * (1 + converted["fx_return"]) - 1
    converted["benchmark_base"] = (1 + converted["benchmark_local_return"]) * (1 + converted["fx_return"]) - 1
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
    portfolio_return = float((converted["portfolio_weight"] * converted["portfolio_base"]).sum())
    benchmark_return = float((converted["benchmark_weight"] * converted["benchmark_base"]).sum())
    return {
        "portfolio_return": portfolio_return,
        "benchmark_return": benchmark_return,
        "active_return": portfolio_return - benchmark_return,
        "effects": effects,
        "fx_returns": rates.sort_index(),
    }


def attribute_timeline(rows, fx):
    """One base-currency attribution row per date, sorted in time order."""
    row_dates = set(rows["date"].astype(str))
    fx_dates = set(fx["date"].astype(str))
    if row_dates != fx_dates:
        raise ValueError("holdings and FX must contain exactly the same dates")
    out = []
    for date in sorted(row_dates):
        month = base_attribution(
            rows[rows["date"].astype(str) == date],
            fx[fx["date"].astype(str) == date],
        )
        out.append(
            {
                "date": date,
                "portfolio_return": month["portfolio_return"],
                "benchmark_return": month["benchmark_return"],
                "active_return": month["active_return"],
                **month["effects"].sum().to_dict(),
            }
        )
    return pd.DataFrame(out).set_index("date")


def link_effects(periods, columns):
    """Link arithmetic period effects so they sum to the compound portfolio minus benchmark result."""
    data = periods.sort_index()
    required = {"portfolio_return", "benchmark_return", "active_return", *columns}
    if not required <= set(data.columns):
        raise ValueError("periods is missing a return or effect column")
    if len(columns) == 0:
        raise ValueError("columns must contain at least one effect")
    if not np.all(np.isfinite(data[list(required)].to_numpy(float))):
        raise ValueError("returns and effects must be finite")
    differences = data[list(columns)].sum(axis=1) - data["active_return"]
    if float(np.abs(differences.to_numpy(float)).max()) > 1e-10:
        raise ValueError("the effect columns must sum to active return on every date")

    linked = pd.Series(0.0, index=columns, dtype=float)
    portfolio_growth = 1.0
    path = []
    for date, row in data.iterrows():
        linked = linked * (1 + float(row["benchmark_return"])) + portfolio_growth * row[list(columns)].to_numpy(float)
        portfolio_growth *= 1 + float(row["portfolio_return"])
        path.append(pd.Series(linked, index=columns, name=date))
    return pd.DataFrame(path)


def factor_attribution(periods, factors):
    """In-sample OLS factor effects, linked exactly to the same compound active result."""
    period_dates = set(map(str, periods.index))
    factor_dates = set(factors["date"].astype(str))
    if period_dates != factor_dates:
        raise ValueError("periods and factors must contain exactly the same dates")
    names = [column for column in factors.columns if column != "date"]
    if not names:
        raise ValueError("factors needs at least one factor column")
    f = factors.set_index("date")[names].sort_index()
    data = periods.sort_index().join(f, how="left")
    y = data["active_return"].to_numpy(float)
    X = np.column_stack([np.ones(len(data)), data[names].to_numpy(float)])
    coefficients = np.linalg.lstsq(X, y, rcond=None)[0]
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise ValueError("factor matrix does not have full rank")
    fitted = X @ coefficients
    period_effects = pd.DataFrame(index=data.index)
    period_effects["alpha"] = coefficients[0]
    for i, name in enumerate(names, start=1):
        period_effects[name] = coefficients[i] * data[name]
    period_effects["residual"] = y - fitted
    linked = link_effects(pd.concat([periods.sort_index(), period_effects], axis=1), list(period_effects.columns)).iloc[-1]
    return {
        "betas": pd.Series(coefficients[1:], index=names),
        "intercept": float(coefficients[0]),
        "period_effects": period_effects,
        "linked": linked,
    }


holdings = pd.read_csv("monthly_holdings.csv")
fx = pd.read_csv("monthly_fx.csv")
factors = pd.read_csv("monthly_factors.csv")
periods = attribute_timeline(holdings, fx)
structural_path = link_effects(periods, ["allocation", "selection", "interaction", "currency"])
structure = structural_path.iloc[-1]
factor = factor_attribution(periods, factors)
factor_linked = factor["linked"]
portfolio_total = float((1 + periods["portfolio_return"]).prod() - 1)
benchmark_total = float((1 + periods["benchmark_return"]).prod() - 1)
active_total = float(
    (1 + periods["portfolio_return"]).prod() - (1 + periods["benchmark_return"]).prod()
)

FINDINGS = {
    "portfolio_total": portfolio_total,
    "benchmark_total": benchmark_total,
    "active_total": active_total,
    "allocation": float(structure["allocation"]),
    "selection": float(structure["selection"]),
    "interaction": float(structure["interaction"]),
    "currency": float(structure["currency"]),
    "factor_alpha": float(factor_linked["alpha"]),
    "factor_equity": float(factor_linked["EQUITY"]),
    "factor_value": float(factor_linked["VALUE"]),
    "factor_quality": float(factor_linked["QUALITY"]),
    "factor_residual": float(factor_linked["residual"]),
    "largest_decision": structure.idxmax(),
    "limitations": (
        "This in-sample decomposition reports only the twelve observed months. The weights, currencies, returns and "
        "factor definitions may change later, and neither lens identifies future performance or proves manager skill."
    ),
}

report = f"""# Marchand Family portfolio attribution

## Summary
The portfolio compounded to {FINDINGS['portfolio_total']:.6f} in USD over the twelve months and the benchmark to
{FINDINGS['benchmark_total']:.6f}. The compound active result was {FINDINGS['active_total']:.6f}. This is a return
explanation for the period, not a forecast or advice about next year's allocation, and all amounts below are
decimals of the starting portfolio and benchmark values.

## Structural attribution
The exact linked decision effects were allocation {FINDINGS['allocation']:.8f}, selection
{FINDINGS['selection']:.8f}, interaction {FINDINGS['interaction']:.8f} and currency {FINDINGS['currency']:.8f}.
They sum to the compound active result of {FINDINGS['active_total']:.6f}. Selection was the largest structural
line. Each month was first attributed in local currency and then converted with the same-period FX move, with
no separate rounding residual.

## Factor attribution
The in-sample factor lens links alpha {FINDINGS['factor_alpha']:.8f}, EQUITY {FINDINGS['factor_equity']:.8f},
VALUE {FINDINGS['factor_value']:.8f}, QUALITY {FINDINGS['factor_quality']:.8f} and residual
{FINDINGS['factor_residual']:.8f}. These lines also sum to the compound active result. This lens is an alternative
organisation of the same monthly returns, so it must not be added to the structural attribution. The factor
betas are sample estimates rather than investment decisions.

## Limitations
{FINDINGS['limitations']} The in-sample residual can contain omitted factors, timing, implementation, measurement
error and chance. Currency conversion uses the supplied same-date observations, and the data include no fees or
taxes for the family's account. The Brinson lines and factor lines explain the recorded history; neither is a
forecast of return, a claim of manager skill nor a statement that the same exposure will persist.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)

print(periods.round(6).to_string())
print("structural", structure.round(8).to_dict())
print("factor", factor_linked.round(8).to_dict())
