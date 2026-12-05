"""Generate the small client files used by C5.B1."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
DATA = ROOT / "content" / "datasets" / "v1"
LESSON = ROOT / "content" / "lessons" / "C5" / "C5.B1"
TICKERS = ["ALD", "BSA", "ELB", "IRA", "JNF", "KMP", "KSC", "PNF", "QLN", "WRH"]
EXCLUDED = {"BSA", "KMP"}


def main() -> None:
    securities = pd.read_csv(DATA / "market" / "securities.csv").set_index("ticker")
    prices = pd.read_csv(DATA / "market" / "prices.csv", parse_dates=["date"])
    closes = prices.pivot(index="date", columns="ticker", values="close")
    today = closes.loc[closes.index.max(), TICKERS]
    fundamentals = pd.read_csv(DATA / "market" / "fundamentals.csv")
    shares = fundamentals.query("fiscal_year == 2025").set_index("ticker")["shares_m"]
    capitalisation = today * shares.reindex(TICKERS)

    universe = securities.loc[TICKERS, ["sector", "currency", "beta"]].copy()
    universe["market_weight"] = capitalisation / capitalisation.sum()
    universe["income_yield"] = pd.Series(
        {
            "ALD": 0.006,
            "BSA": 0.018,
            "ELB": 0.004,
            "IRA": 0.027,
            "JNF": 0.031,
            "KMP": 0.026,
            "KSC": 0.023,
            "PNF": 0.036,
            "QLN": 0.003,
            "WRH": 0.010,
        }
    )
    universe["ethical_allowed"] = [ticker not in EXCLUDED for ticker in TICKERS]
    universe.index.name = "ticker"

    views = pd.DataFrame(
        [
            ("QLN earns more than ALD", "QLN", "ALD", 0.030, 0.60),
            ("ELB earns more than WRH", "ELB", "WRH", 0.020, 0.45),
            ("PNF earns more than KSC", "PNF", "KSC", 0.015, 0.55),
            ("JNF earns more than IRA", "JNF", "IRA", 0.010, 0.50),
        ],
        columns=["view", "long", "short", "q", "confidence"],
    )
    mandate = {
        "max_position": 0.18,
        "max_sector": 0.34,
        "exclude": sorted(EXCLUDED),
        "beta": [0.75, 1.18],
        "min_income": 0.018,
        "max_turnover": 0.85,
        "tax_rate": 0.20,
        "horizon_years": 3.0,
        "family_income_floor": 0.018,
        "family_growth_floor": 0.070,
        "volatility_ceiling": 0.19,
        "one_off_budget": 185_000.0,
    }

    legacy_weights = pd.Series(
        {
            "ALD": 0.14,
            "BSA": 0.10,
            "ELB": 0.08,
            "IRA": 0.13,
            "JNF": 0.08,
            "KMP": 0.08,
            "KSC": 0.14,
            "PNF": 0.10,
            "QLN": 0.09,
            "WRH": 0.06,
        }
    )
    legacy_value = 12_000_000.0
    lots = []
    for ticker, weight in legacy_weights.items():
        quantity = legacy_value * weight / float(today[ticker])
        for fraction, basis, acquired in ((0.65, 0.68, "2023-04-17"), (0.35, 0.88, "2025-02-11")):
            lots.append((ticker, acquired, quantity * fraction, float(today[ticker] * basis)))
    lots = pd.DataFrame(lots, columns=["ticker", "acquired", "quantity", "cost"])

    crisis = pd.read_parquet(DATA / "environments" / "liquidity_crisis_prices.parquet")
    if "spread_bps" not in crisis.columns:
        raise ValueError("liquidity_crisis_prices.parquet has no spread_bps column")
    costs = (
        crisis[crisis["ticker"].isin(TICKERS)]
        .groupby("ticker")["spread_bps"]
        .median()
        .rename("spread_bps")
        .to_frame()
    )
    costs["currency"] = "USD"
    costs = costs.reindex(TICKERS)

    sizing = {
        "view_win_probability": 0.58,
        "upside_ratio": 1.20,
        "downside_ratio": 1.0,
        "fraction": 0.25,
        "position_cap": 0.10,
    }

    parts = [LESSON / f"part{i}" for i in (1, 2, 3)]
    for part in parts:
        files = part / "files"
        files.mkdir(parents=True, exist_ok=True)
        universe.to_csv(files / "family_universe.csv")
        views.to_csv(files / "views.csv", index=False)
        lots.to_csv(files / "legacy_lots.csv", index=False)
        costs.to_csv(files / "cost_model.csv")
        (files / "mandate.json").write_text(json.dumps(mandate, indent=2) + "\n", encoding="utf-8")
        (files / "sizing.json").write_text(json.dumps(sizing, indent=2) + "\n", encoding="utf-8")

    figures = {
        "as_of": str(closes.index.max().date()),
        "legacy_value": legacy_value,
        "tickers": TICKERS,
        "mandate": mandate,
    }
    (Path(__file__).parent / "family_figures.json").write_text(json.dumps(figures, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
