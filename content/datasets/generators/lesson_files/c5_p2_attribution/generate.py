"""Generate C5.P2's small, purpose-built attribution files and independently check their figures."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
LESSON = ROOT / "content" / "lessons" / "C5" / "C5.P2"


LOCAL = pd.DataFrame(
    [
        ("ALD", "Technology", 0.10, 0.08, 0.120, 0.080),
        ("BWS", "Technology", 0.11, 0.06, 0.040, 0.030),
        ("CSM", "Technology", 0.09, 0.06, 0.070, 0.050),
        ("GRB", "Financials", 0.15, 0.18, 0.030, 0.040),
        ("PNF", "Financials", 0.10, 0.15, 0.050, 0.045),
        ("THB", "Financials", 0.15, 0.17, 0.010, 0.015),
        ("AMM", "Materials", 0.08, 0.09, -0.020, -0.010),
        ("BSA", "Materials", 0.12, 0.11, 0.060, 0.030),
        ("CPM", "Materials", 0.10, 0.10, 0.000, 0.015),
    ],
    columns=[
        "ticker",
        "sector",
        "portfolio_weight",
        "benchmark_weight",
        "portfolio_local_return",
        "benchmark_local_return",
    ],
)


BASE_CURRENCY = pd.DataFrame(
    [
        ("ALD", "Technology", "USD", 0.10, 0.08, 0.120, 0.080),
        ("BWS", "Technology", "GBP", 0.11, 0.06, 0.040, 0.030),
        ("CSM", "Technology", "EUR", 0.09, 0.06, 0.070, 0.050),
        ("GRB", "Financials", "USD", 0.15, 0.18, 0.030, 0.040),
        ("PNF", "Financials", "GBP", 0.10, 0.15, 0.050, 0.045),
        ("THB", "Financials", "GBP", 0.15, 0.17, 0.010, 0.015),
        ("AMM", "Materials", "ZAR", 0.08, 0.09, -0.020, -0.010),
        ("BSA", "Materials", "EUR", 0.12, 0.11, 0.060, 0.030),
        ("CPM", "Materials", "ZAR", 0.10, 0.10, 0.000, 0.015),
    ],
    columns=[
        "ticker",
        "sector",
        "currency",
        "portfolio_weight",
        "benchmark_weight",
        "portfolio_local_return",
        "benchmark_local_return",
    ],
)

FX = pd.DataFrame(
    [("USD", 1.0, 1.0), ("GBP", 1.270, 1.300), ("EUR", 1.080, 1.050), ("ZAR", 0.055, 0.052)],
    columns=["currency", "start_usd_per_unit", "end_usd_per_unit"],
)


def brinson(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    portfolio_groups = []
    benchmark_groups = []
    for sector, group in rows.groupby("sector", sort=True):
        pw = group["portfolio_weight"].sum()
        bw = group["benchmark_weight"].sum()
        pr = (group["portfolio_weight"] * group["portfolio_local_return"]).sum() / pw
        br = (group["benchmark_weight"] * group["benchmark_local_return"]).sum() / bw
        portfolio_groups.append((sector, pw, pr))
        benchmark_groups.append((sector, bw, br))
    p = pd.DataFrame(portfolio_groups, columns=["sector", "portfolio_weight", "portfolio_return"]).set_index("sector")
    b = pd.DataFrame(benchmark_groups, columns=["sector", "benchmark_weight", "benchmark_return"]).set_index("sector")
    total_b = float((b["benchmark_weight"] * b["benchmark_return"]).sum())
    allocation = (p["portfolio_weight"] - b["benchmark_weight"]) * (b["benchmark_return"] - total_b)
    selection = b["benchmark_weight"] * (p["portfolio_return"] - b["benchmark_return"])
    interaction = (p["portfolio_weight"] - b["benchmark_weight"]) * (p["portfolio_return"] - b["benchmark_return"])
    effects = pd.DataFrame(
        {"allocation": allocation, "selection": selection, "interaction": interaction}
    )
    totals = {
        "portfolio": float((p["portfolio_weight"] * p["portfolio_return"]).sum()),
        "benchmark": total_b,
        "active": float(effects.sum().sum()),
    }
    return effects, totals


def base_snapshot(rows: pd.DataFrame, fx: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    local, totals = brinson(rows)
    moves = fx.set_index("currency").pipe(
        lambda x: x["end_usd_per_unit"] / x["start_usd_per_unit"] - 1
    )
    rows = rows.assign(
        currency_return=rows["currency"].map(moves),
        portfolio_base=(1 + rows["portfolio_local_return"]) * (1 + rows["currency"].map(moves)) - 1,
        benchmark_base=(1 + rows["benchmark_local_return"]) * (1 + rows["currency"].map(moves)) - 1,
    )
    currency = []
    for sector, group in rows.groupby("sector", sort=True):
        local_active = float(
            (group["portfolio_weight"] * group["portfolio_local_return"]).sum()
            - (group["benchmark_weight"] * group["benchmark_local_return"]).sum()
        )
        base_active = float(
            (group["portfolio_weight"] * group["portfolio_base"]).sum()
            - (group["benchmark_weight"] * group["benchmark_base"]).sum()
        )
        currency.append((sector, base_active - local_active))
    local["currency"] = pd.Series(dict(currency))
    portfolio = float((rows["portfolio_weight"] * rows["portfolio_base"]).sum())
    benchmark = float((rows["benchmark_weight"] * rows["benchmark_base"]).sum())
    return local, {
        "portfolio": portfolio,
        "benchmark": benchmark,
        "active": portfolio - benchmark,
        "local_portfolio": totals["portfolio"],
        "local_benchmark": totals["benchmark"],
    }


def write_csv(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, float_format="%.10f")


def linked(effect_rows: pd.DataFrame, portfolio: pd.Series, benchmark: pd.Series) -> pd.DataFrame:
    growth_p = 1.0
    linked = pd.Series(0.0, index=effect_rows.columns)
    out = []
    for date in effect_rows.index:
        linked = linked * (1 + benchmark.loc[date]) + growth_p * effect_rows.loc[date]
        growth_p *= 1 + portfolio.loc[date]
        out.append(linked.rename(date))
    return pd.DataFrame(out)


def build_timeline() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dates = pd.date_range("2025-11-28", periods=12, freq="ME")
    equity = np.array([-0.018, 0.012, 0.025, -0.030, 0.016, 0.022, 0.007, -0.014, 0.009, 0.019, -0.006, 0.013])
    value = np.array([-0.005, 0.009, -0.002, 0.006, 0.003, -0.008, 0.011, 0.004, -0.003, 0.007, 0.002, 0.008])
    quality = np.array([0.008, -0.004, 0.006, 0.010, -0.002, 0.012, -0.005, 0.004, 0.007, -0.003, 0.005, 0.002])
    factors = pd.DataFrame({"date": dates, "EQUITY": equity, "VALUE": value, "QUALITY": quality})

    holdings = [
        ("ALD", "Technology", "USD", 0.23, 0.18, 1.12, 0.00, -0.30, 0.002),
        ("BWS", "Technology", "GBP", 0.12, 0.08, 1.04, 0.15, 0.35, -0.001),
        ("GRB", "Financials", "USD", 0.17, 0.20, 0.84, 0.05, 0.18, 0.001),
        ("PNF", "Financials", "EUR", 0.13, 0.16, 0.78, 0.35, 0.05, -0.002),
        ("AMM", "Materials", "ZAR", 0.20, 0.18, 1.28, -0.25, -0.20, 0.004),
        ("BSA", "Materials", "USD", 0.15, 0.20, 1.15, 0.20, -0.10, -0.003),
    ]
    rows = []
    for month, date in enumerate(dates):
        eq, val, qual = equity[month], value[month], quality[month]
        for ticker, sector, currency, pw, bw, market_beta, value_beta, quality_beta, selection in holdings:
            idio = 0.0015 * np.sin((month + len(ticker)) * 0.71)
            benchmark = 0.001 + market_beta * eq + value_beta * val + quality_beta * qual + idio
            selected = selection + 0.12 * val + 0.08 * qual + 0.0008 * np.cos(month + len(sector))
            portfolio = benchmark + selected
            rows.append(
                (
                    date.strftime("%Y-%m-%d"),
                    ticker,
                    sector,
                    currency,
                    pw,
                    bw,
                    portfolio,
                    benchmark,
                )
            )
    timeline = pd.DataFrame(
        rows,
        columns=[
            "date",
            "ticker",
            "sector",
            "currency",
            "portfolio_weight",
            "benchmark_weight",
            "portfolio_local_return",
            "benchmark_local_return",
        ],
    )

    start = {"GBP": 1.25, "EUR": 1.08, "ZAR": 0.055, "USD": 1.0}
    fx_rows = []
    for month, date in enumerate(dates):
        for currency in ("USD", "GBP", "EUR", "ZAR"):
            old = start[currency]
            if currency == "USD":
                move = 0.0
            elif currency == "GBP":
                move = 0.002 + 0.12 * equity[month] + 0.08 * quality[month]
            elif currency == "EUR":
                move = -0.001 + 0.18 * equity[month] - 0.09 * value[month]
            else:
                move = -0.002 + 0.22 * equity[month] + 0.14 * value[month]
            new = old * (1 + move)
            fx_rows.append((date.strftime("%Y-%m-%d"), currency, old, new))
            start[currency] = new
    fx_timeline = pd.DataFrame(
        fx_rows, columns=["date", "currency", "start_usd_per_unit", "end_usd_per_unit"]
    )
    factors["date"] = factors["date"].dt.strftime("%Y-%m-%d")
    return timeline, fx_timeline, factors


def timeline_attribution(
    holdings: pd.DataFrame, fx: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    period_rows = []
    group_rows = []
    for date in sorted(holdings["date"].unique()):
        rows = holdings[holdings["date"] == date].copy()
        rates = fx[fx["date"] == date][["currency", "start_usd_per_unit", "end_usd_per_unit"]]
        effects, totals = base_snapshot(rows, rates)
        period_rows.append(
            {
                "date": date,
                "portfolio_return": totals["portfolio"],
                "benchmark_return": totals["benchmark"],
                "active_return": totals["active"],
                **effects.sum().to_dict(),
            }
        )
        for sector, values in effects.iterrows():
            group_rows.append({"date": date, "sector": sector, **values.to_dict()})
    periods = pd.DataFrame(period_rows).set_index("date")
    return periods, pd.DataFrame(group_rows)


def factor_lens(periods: pd.DataFrame, factors: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    factor_values = factors.set_index("date")
    joined = periods.join(factor_values, how="inner")
    y = joined["active_return"].to_numpy(float)
    X = np.column_stack([np.ones(len(joined)), joined[["EQUITY", "VALUE", "QUALITY"]].to_numpy(float)])
    coefficients = np.linalg.lstsq(X, y, rcond=None)[0]
    fitted = X @ coefficients
    effects = pd.DataFrame(
        {
            "alpha": coefficients[0],
            "EQUITY": coefficients[1] * joined["EQUITY"],
            "VALUE": coefficients[2] * joined["VALUE"],
            "QUALITY": coefficients[3] * joined["QUALITY"],
            "residual": y - fitted,
        },
        index=joined.index,
    )
    path = linked(effects, joined["portfolio_return"], joined["benchmark_return"])
    betas = pd.Series(coefficients[1:], index=["EQUITY", "VALUE", "QUALITY"])
    return effects, path.iloc[-1], betas


def main() -> None:
    part1_effects, part1_totals = brinson(LOCAL)
    part2_effects, part2_totals = base_snapshot(BASE_CURRENCY, FX)
    timeline, monthly_fx, factors = build_timeline()
    periods, group_rows = timeline_attribution(timeline, monthly_fx)
    structure_path = linked(
        periods[["allocation", "selection", "interaction", "currency"]],
        periods["portfolio_return"],
        periods["benchmark_return"],
    )
    _, factor_linked, betas = factor_lens(periods, factors)

    write_csv(LESSON / "part1" / "files" / "quarter_holdings.csv", LOCAL)
    write_csv(LESSON / "part2" / "files" / "base_snapshot.csv", BASE_CURRENCY)
    write_csv(LESSON / "part2" / "files" / "fx_snapshot.csv", FX)
    write_csv(LESSON / "part3" / "files" / "monthly_holdings.csv", timeline)
    write_csv(LESSON / "part3" / "files" / "monthly_fx.csv", monthly_fx)
    write_csv(LESSON / "part3" / "files" / "monthly_factors.csv", factors)
    write_csv(Path(__file__).parent / "monthly_period_effects.csv", periods.reset_index())
    write_csv(Path(__file__).parent / "monthly_group_effects.csv", group_rows)

    summary = {
        "part1": {"effects": part1_effects.sum().to_dict(), **part1_totals},
        "part2": {"effects": part2_effects.sum().to_dict(), **part2_totals},
        "part3": {
            "portfolio_total": float((1 + periods["portfolio_return"]).prod() - 1),
            "benchmark_total": float((1 + periods["benchmark_return"]).prod() - 1),
            "active_total": float((1 + periods["portfolio_return"]).prod() - (1 + periods["benchmark_return"]).prod()),
            "structure_linked": structure_path.iloc[-1].to_dict(),
            "factor_betas": betas.to_dict(),
            "factor_linked": factor_linked.to_dict(),
        },
    }
    (Path(__file__).parent / "expected_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
