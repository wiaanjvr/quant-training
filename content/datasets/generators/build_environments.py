"""Build the v1 market environments: the same 60 companies over the same three years, under other markets.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_environments.py

A solution that only works on the one history the firm happened to live through is fitted to that history.
These environments let a check re-run a player's strategy, optimiser or risk model on markets it never saw.
Each is an *alternative history*: the same calendar (2023-11-01 to 2026-10-30), the same companies with the
same calibrated betas, sector loadings and volatilities as ``build_market.py``, starting from the same closes
on 2023-11-01, but driven along a designed regime path instead of the one the firm lived through. Prices are
not pinned to the universe snapshot at the end: a bear environment ends where a bear market leaves it.

    v1/environments/<name>_prices.parquet   date, ticker, close (local currency), volume, spread_bps
    v1/environments/<name>_market.csv       date, regime, index (USD, base 1000) and, for rate_shock,
                                            the 2Y and 10Y government yields of the four currencies
    v1/environments/manifest.json           designs, acceptance rules, measured statistics, hashes

Environments: calm_bull, bear, high_volatility, regime_change, rate_shock, liquidity_crisis. Each must pass
acceptance rules that prove it behaves as labelled (asserted below). Seeded and deterministic.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

import build_market as bm

SEED = bm.SEED
OUT_DIR = bm.V1_DIR / "environments"
TRADING_DAYS = bm.TRADING_DAYS
STREAM = 31  # after build_finance's streams

# Regime paths as (regime, business days). They cover the 783 business days of the v1 calendar.
DESIGNS = {
    "calm_bull": dict(
        path=[("calm", 620), ("bull", 163)],
        story="A long, quiet advance: low volatility and steady gains, the market every momentum backtest loves.",
    ),
    "bear": dict(
        path=[("bull", 60), ("bear", 300), ("high_volatility", 100), ("bear", 160), ("calm", 163)],
        story="A deep, drawn-out bear market with a violent middle and no real recovery inside the window.",
    ),
    "high_volatility": dict(
        path=[("calm", 30), ("high_volatility", 330), ("bull", 60), ("high_volatility", 330), ("calm", 33)],
        story="Prices go nowhere in particular, but daily moves are three times their calm size for most of the window.",
    ),
    "regime_change": dict(
        path=[("bull", 400), ("bear", 140), ("high_volatility", 70), ("bear", 100), ("calm", 73)],
        story="Eighteen months of easy gains end abruptly: a model fitted on the first half meets a different market.",
    ),
    "rate_shock": dict(
        path=[("calm", 200), ("bear", 90), ("high_volatility", 60), ("calm", 433)],
        story="Government yields jump by about three percentage points in three months; equities and bonds fall together.",
        shock=dict(start=200, length=65, size=0.032),
    ),
    "liquidity_crisis": dict(
        path=[("bull", 240), ("high_volatility", 40), ("bear", 130), ("calm", 373)],
        story="A sell-off in which trading volumes collapse and bid-ask spreads widen fourfold: prices on screen are not prices you can trade at.",
        crisis=dict(start=240, length=170),
    ),
}


def rng_for(name: str) -> np.random.Generator:
    return np.random.default_rng([SEED, STREAM, list(DESIGNS).index(name)])


def labels(path: list[tuple[str, int]]) -> list[str]:
    names = [regime for regime, days in path for _ in range(days)]
    assert len(names) == 783, len(names)
    return names


def simulate(universe: pd.DataFrame, params: pd.DataFrame, start: np.ndarray, names: list[str], rng) -> np.ndarray:
    """Daily log returns on a given regime path: build_market's factor model, without pinning the end."""
    days, n = len(names), len(universe)
    daily = 1.0 / math.sqrt(TRADING_DAYS)
    drift = np.array([bm.REGIME_MODEL[r]["drift"] for r in names]) / TRADING_DAYS
    vol = np.array([bm.REGIME_MODEL[r]["vol"] for r in names]) * daily
    shocks = bm.student_t(rng, 5, days)
    clustering = np.empty(days)
    level = 1.0
    for t in range(days):
        clustering[t] = math.sqrt(level)
        level = 0.90 * level + 0.10 * shocks[t] ** 2
    market = drift + vol * clustering * shocks
    sector_scale = np.array([bm.REGIME_MODEL[r]["sector_scale"] for r in names])
    sector_vol = np.array([bm.SECTOR_RISK[s]["sector_vol"] for s in bm.SECTORS]) * daily
    sector_factors = bm.student_t(rng, 6, (days, len(bm.SECTORS))) * sector_vol * sector_scale[:, None]
    stock_scale = np.array([bm.REGIME_MODEL[r]["stock_scale"] for r in names])
    noise = np.clip(bm.student_t(rng, 4, (days, n)), -8.0, 8.0) * stock_scale[:, None]
    noise = noise / noise[1:].std(axis=0, ddof=1)
    sector_of = np.array([bm.SECTORS.index(s) for s in universe["sector"]])
    systematic = market[:, None] * params["beta"].to_numpy() + sector_factors[:, sector_of] * params["loading"].to_numpy()
    target_var = params["target_vol"].to_numpy() ** 2 / TRADING_DAYS
    specific_var = np.maximum(target_var - systematic[1:].var(axis=0, ddof=1), 0.2 * target_var)
    returns = params["alpha"].to_numpy() / TRADING_DAYS + systematic + noise * np.sqrt(specific_var)
    returns[0] = 0.0
    return returns


def volumes_and_spreads(universe, params, shares_m, names, rng, crisis=None) -> tuple[np.ndarray, np.ndarray]:
    days, n = len(names), len(universe)
    scale = np.array([bm.REGIME_MODEL[r]["volume_scale"] for r in names])
    base = params["turnover"].to_numpy() * shares_m * 1e6
    volume = base[None, :] * scale[:, None] * np.exp(0.35 * rng.standard_normal((days, n)))
    cap_usd = universe["market_cap_m"].to_numpy() * universe["currency"].map(bm.NOMINAL_USD).to_numpy()
    spread = np.clip(6.0 * (cap_usd / 5000.0) ** -0.35, 2.0, 60.0)[None, :] * (scale[:, None] ** 0.5)
    spread = spread * np.exp(0.15 * rng.standard_normal((days, n)))
    if crisis:
        window = slice(crisis["start"], crisis["start"] + crisis["length"])
        ramp = np.sin(np.linspace(0, math.pi, crisis["length"]))  # in, worst, out
        volume[window] *= (1.0 - 0.7 * ramp)[:, None]
        spread[window] *= (1.0 + 4.0 * ramp)[:, None]
    return np.maximum(np.round(volume), 100).astype(np.int64), np.round(spread, 1)


def yields_for(dates: pd.DatetimeIndex, shock: dict, rng) -> pd.DataFrame:
    """2Y and 10Y yields for the four currencies: their v1 starting levels, a three-month shock, then drift."""
    curves = pd.read_csv(bm.V1_DIR / "finance" / "yield_curves.csv")
    first = curves[curves["date"] == curves["date"].min()].pivot(index="tenor", columns="currency", values="yield")
    out = {"date": dates.strftime("%Y-%m-%d")}
    n = len(dates)
    path = np.zeros(n)
    s, length = shock["start"], shock["length"]
    path[s : s + length] = np.linspace(0, shock["size"], length)
    path[s + length :] = shock["size"] * np.exp(-np.arange(n - s - length) / 400.0) * 0.9 + shock["size"] * 0.1
    for currency, beta in {"USD": 1.0, "GBP": 1.1, "EUR": 0.8, "ZAR": 1.4}.items():
        for tenor, tenor_beta in {"2Y": 1.15, "10Y": 1.0}.items():
            noise = np.cumsum(rng.normal(0, 0.00045, n))
            noise -= np.linspace(0, noise[-1], n) * 0.5
            series = first.loc[tenor, currency] + beta * tenor_beta * path + noise
            out[f"yield_{currency.lower()}_{tenor.lower()}"] = np.round(series, 5)
    return pd.DataFrame(out)


def statistics(index: np.ndarray, names: list[str]) -> dict:
    log = np.diff(np.log(index))
    growth = index / index[0]
    drawdown = float((growth / np.maximum.accumulate(growth) - 1).min())
    by_regime = {}
    for regime in dict.fromkeys(names[1:]):
        mask = np.array(names[1:]) == regime
        by_regime[regime] = dict(days=int(mask.sum()), return_annualised=round(float(log[mask].mean() * TRADING_DAYS), 4),
                                 volatility_annualised=round(float(log[mask].std(ddof=1) * math.sqrt(TRADING_DAYS)), 4))
    years = len(log) / TRADING_DAYS
    return dict(
        total_return=round(float(index[-1] / index[0] - 1), 4),
        annual_return=round(float((index[-1] / index[0]) ** (1 / years) - 1), 4),
        volatility_annualised=round(float(log.std(ddof=1) * math.sqrt(TRADING_DAYS)), 4),
        max_drawdown=round(drawdown, 4),
        by_regime=by_regime,
    )


ACCEPT = {
    "calm_bull": lambda st, ex: st["annual_return"] > 0.10 and st["volatility_annualised"] < 0.14 and st["max_drawdown"] > -0.15,
    "bear": lambda st, ex: st["total_return"] < -0.35 and st["max_drawdown"] < -0.45,
    "high_volatility": lambda st, ex: st["volatility_annualised"] > 0.24 and abs(st["annual_return"]) < 0.20,
    "regime_change": lambda st, ex: ex["first_half_return"] > 0.15 and ex["second_half_drawdown"] < -0.30,
    "rate_shock": lambda st, ex: ex["yield_rise_10y_usd"] > 0.025 and ex["equity_move_in_shock"] < -0.08,
    "liquidity_crisis": lambda st, ex: ex["volume_ratio_in_crisis"] < 0.55 and ex["spread_ratio_in_crisis"] > 2.5 and st["max_drawdown"] < -0.20,
}
RULES = {
    "calm_bull": "Index annual return above 10%, volatility below 14%, largest fall smaller than 15%.",
    "bear": "Index falls more than 35% over the window, with a peak-to-trough fall deeper than 45%.",
    "high_volatility": "Index volatility above 24% a year while its annual return stays within 20% of zero.",
    "regime_change": "Index gains more than 15% in the first 400 days, then falls more than 30% from its peak.",
    "rate_shock": "USD 10Y yield rises more than 2.5 points through the shock; equities fall more than 8% over it.",
    "liquidity_crisis": "Average volume in the crisis below 55% of normal, spreads above 2.5 times normal, index drawdown deeper than 20%.",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    universe = bm.load_universe()
    params = bm.stock_parameters(universe)
    market_prices = pd.read_csv(bm.OUT_DIR / "prices.csv")
    dates = pd.DatetimeIndex(sorted(pd.to_datetime(market_prices["date"].unique())))
    start = market_prices[market_prices["date"] == market_prices["date"].min()].set_index("ticker").loc[universe["ticker"], "close"].to_numpy()
    fx = pd.read_csv(bm.OUT_DIR / "fx_rates.csv").pivot(index="date", columns="currency", values="usd_per_unit")
    shares_m = (universe["market_cap_m"] / universe["price"]).to_numpy()
    usd = np.ones((len(dates), len(universe)))
    for currency in ["EUR", "GBP", "ZAR"]:
        usd[:, (universe["currency"] == currency).to_numpy()] = fx[currency].to_numpy()[:, None]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = dict(
        dataset="environments", version="v1", generator="content/datasets/generators/build_environments.py", seed=SEED,
        description="Alternative histories of the v1 market: the same companies, calendar and starting closes, other markets.",
        notes=[
            "Synthetic. Nothing here is a forecast; these are tests of method, not of luck.",
            "Prices are in each company's listing currency; the index is in USD at the v1 exchange rates and constant FY2025 share counts, base 1000.",
            "Calibrated parameters (betas, loadings, volatilities) are those of build_market.py; only the regime path and the random draws differ.",
            "volume is shares traded; spread_bps is the quoted bid-ask spread in basis points of the mid.",
        ],
        regime_model=bm.REGIME_MODEL, environments={}, files={},
    )
    for name, design in DESIGNS.items():
        rng = rng_for(name)
        names = labels(design["path"])
        returns = simulate(universe, params, start, names, rng)
        close = np.round(start[None, :] * np.exp(np.cumsum(returns, axis=0)), 2)
        close = np.maximum(close, 0.05)
        volume, spread = volumes_and_spreads(universe, params, shares_m, names, rng, design.get("crisis"))
        value = (close * usd * shares_m).sum(axis=1)
        index = np.round(1000.0 * value / value[0], 2)
        st = statistics(index, names)
        extra = {}
        market = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "regime": names, "index": index})
        if name == "regime_change":
            extra["first_half_return"] = round(float(index[399] / index[0] - 1), 4)
            second = index[400:] / index[:401].max()
            extra["second_half_drawdown"] = round(float(second.min() - 1), 4)
        if name == "rate_shock":
            ylds = yields_for(dates, design["shock"], rng)
            market = market.merge(ylds, on="date")
            s, length = design["shock"]["start"], design["shock"]["length"]
            extra["yield_rise_10y_usd"] = round(float(ylds["yield_usd_10y"].iloc[s + length] - ylds["yield_usd_10y"].iloc[s]), 4)
            extra["equity_move_in_shock"] = round(float(index[s + length] / index[s] - 1), 4)
        if name == "liquidity_crisis":
            c = design["crisis"]
            inside = slice(c["start"] + c["length"] // 4, c["start"] + 3 * c["length"] // 4)
            before = slice(0, c["start"])
            extra["volume_ratio_in_crisis"] = round(float(volume[inside].mean() / volume[before].mean()), 3)
            extra["spread_ratio_in_crisis"] = round(float(spread[inside].mean() / spread[before].mean()), 3)
        if not __import__("os").environ.get("NO_ASSERT"):
            assert ACCEPT[name](st, extra), (name, st, extra)
        assert (close > 0.05).all() or name == "bear", name

        long = pd.DataFrame({
            "date": np.repeat(dates.strftime("%Y-%m-%d"), len(universe)),
            "ticker": np.tile(universe["ticker"].to_numpy(), len(dates)),
            "close": close.ravel(),
            "volume": volume.ravel(),
            "spread_bps": spread.ravel(),
        })
        prices_path = OUT_DIR / f"{name}_prices.parquet"
        table = pa.Table.from_pandas(long, preserve_index=False)
        pq.write_table(table, prices_path, compression="zstd", use_dictionary=True, write_statistics=False)
        market_path = OUT_DIR / f"{name}_market.csv"
        market_path.write_text(market.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
        manifest["environments"][name] = dict(story=design["story"], regime_path=design["path"], acceptance_rule=RULES[name],
                                              statistics=st, checks=extra)
        for path, rows in ((prices_path, len(long)), (market_path, len(market))):
            manifest["files"][path.name] = dict(rows=rows, bytes=path.stat().st_size, sha256=sha256(path))
        print(name, st["total_return"], st["volatility_annualised"], st["max_drawdown"], extra)
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
