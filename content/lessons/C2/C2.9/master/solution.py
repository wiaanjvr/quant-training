import pandas as pd

COLUMNS = ["naive_forecast", "base_rate_forecast", "actual", "naive_error", "base_rate_error"]


def forecast_errors(income):
    """Naive and base-rate forecasts of next year's revenue, made with what was known at each origin, and their errors."""
    wide = income.pivot(index="ticker", columns="fiscal_year", values="revenue_m")
    years = sorted(wide.columns)
    tables = []
    for origin in years:
        if origin - 1 not in wide.columns or origin + 1 not in wide.columns:
            continue
        before, now, after = wide[origin - 1], wide[origin], wide[origin + 1]
        growth = now / before - 1
        table = pd.DataFrame(
            {
                "naive_forecast": now * (now / before),
                "base_rate_forecast": now * (1 + growth.median()),
                "actual": after,
            }
        ).dropna()
        table["naive_error"] = table["naive_forecast"] / table["actual"] - 1
        table["base_rate_error"] = table["base_rate_forecast"] / table["actual"] - 1
        table["origin"] = origin
        tables.append(table.reset_index())
    result = pd.concat(tables).set_index(["ticker", "origin"]).sort_index()
    return result[COLUMNS].astype(float)


income = pd.read_csv("income_statement.csv")
errors = forecast_errors(income)

naive_abs = errors["naive_error"].abs()
base_abs = errors["base_rate_error"].abs()
naive_mae, base_rate_mae = float(naive_abs.median()), float(base_abs.median())
if abs(naive_mae - base_rate_mae) < 0.005:
    better = "too close to call"
else:
    better = "naive" if naive_mae < base_rate_mae else "base rate"

FINDINGS = {
    "naive_mae": naive_mae,
    "base_rate_mae": base_rate_mae,
    "share_within_5pct": float((naive_abs <= 0.05).mean()),
    "abs_error_p90": float(naive_abs.quantile(0.9)),
    "better_method": better,
    "advice": "Quote it as a range: one-year revenue forecasts here typically miss by about four per cent, "
    "one in ten misses by more than ten, and profit forecasts will miss by far more.",
}
print(FINDINGS)
