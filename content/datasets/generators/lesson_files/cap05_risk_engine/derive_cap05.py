"""Build CAP05's controlled fixture and independently derive its reference figures."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


ROOT = Path(__file__).resolve().parents[5]
CAP = ROOT / "content/lessons/CAP/CAP05"
PARTS = [CAP / f"part{i}" / "files" for i in range(1, 5)]

MARKET = {
    "valuation_date": "2026-10-30",
    "base_currency": "GBP",
    "fx_to_gbp": {"GBP": 1.0, "USD": 0.77941, "EUR": 0.86756, "ZAR": 0.04319},
    "risk_free": {"GBP": 0.0405, "USD": 0.0478, "EUR": 0.0314, "ZAR": 0.081},
    "securities": {
        "BWS": {"kind": "equity", "currency": "GBP", "spot": 68.50, "beta": 1.08},
        "HLD": {"kind": "equity", "currency": "EUR", "spot": 46.14, "beta": 1.31},
        "WRW": {"kind": "equity", "currency": "GBP", "spot": 24.10, "beta": 0.62},
    },
    "funds": {
        "MWEI": {"currency": "USD", "nav": 118.0, "loadings": {"equity": 0.92}},
        "SGBE": {"currency": "GBP", "nav": 97.0, "loadings": {"equity": 0.08, "rates": -4.0}},
        "KGLD": {"currency": "USD", "nav": 109.0, "loadings": {"gold": 1.0}},
    },
    "options": {"BWS": {"volatility": 0.31, "dividend_yield": 0.01}},
    "credit_spreads": {"VHB015": 0.011, "VHB038": 0.016},
    "average_daily_volume": {"BWS": 420_000, "HLD": 510_000, "WRW": 155_000},
    "liquidity_days": {
        "MWEI": 3.0, "SGBE": 2.0, "KGLD": 4.0, "VHB015": 15.0,
        "VHB038": 20.0, "USDGBP1Y": 1.0, "BWS_PUT_60": 5.0,
    },
    "spread_bps": {
        "BWS": 7.0, "HLD": 12.0, "WRW": 46.0, "MWEI": 18.0, "SGBE": 14.0,
        "KGLD": 22.0, "VHB015": 35.0, "VHB038": 80.0, "USDGBP1Y": 5.0,
        "BWS_PUT_60": 70.0,
    },
}

BOOK = [
    {"instrument_id": "BWS", "kind": "equity", "asset_class": "equity", "ticker": "BWS",
     "quantity": 180_000, "currency": "GBP"},
    {"instrument_id": "HLD", "kind": "equity", "asset_class": "equity", "ticker": "HLD",
     "quantity": 120_000, "currency": "EUR"},
    {"instrument_id": "WRW", "kind": "equity", "asset_class": "equity", "ticker": "WRW",
     "quantity": 900_000, "currency": "GBP"},
    {"instrument_id": "MWEI", "kind": "fund", "asset_class": "equity_fund", "fund_id": "MWEI",
     "quantity": 120_000, "currency": "USD"},
    {"instrument_id": "SGBE", "kind": "fund", "asset_class": "bond_fund", "fund_id": "SGBE",
     "quantity": 150_000, "currency": "GBP"},
    {"instrument_id": "KGLD", "kind": "fund", "asset_class": "commodity", "fund_id": "KGLD",
     "quantity": 80_000, "currency": "USD"},
    {"instrument_id": "VHB015", "kind": "bond", "asset_class": "credit", "bond_id": "VHB015",
     "face": 8_000_000, "coupon": 0.042, "maturity": "2030-09-15", "coupon_frequency": 2,
     "currency": "GBP"},
    {"instrument_id": "VHB038", "kind": "bond", "asset_class": "credit", "bond_id": "VHB038",
     "face": 7_000_000, "coupon": 0.0525, "maturity": "2029-03-15", "coupon_frequency": 2,
     "currency": "USD"},
    {"instrument_id": "USDGBP1Y", "kind": "fx_forward", "asset_class": "derivative",
     "quote_currency": "USD", "base_currency": "GBP", "notional_quote": 10_000_000,
     "strike": 0.785, "maturity": "2027-10-30", "currency": "GBP"},
    {"instrument_id": "BWS_PUT_60", "kind": "option", "asset_class": "derivative", "underlying": "BWS",
     "option_type": "put", "quantity": 180_000, "strike": 60.0, "maturity": "2027-10-30",
     "currency": "GBP"},
]

SCENARIOS = {
    "scenarios": [
        {"name": "firm_2020_turn", "type": "historical",
         "shocks": {"equity": -0.31, "real_estate": -0.24, "rates": -0.012,
                    "credit": 0.022, "usd_gbp": 0.055, "volatility": 0.24, "gold": 0.12}},
        {"name": "rate_credit_break", "type": "hypothetical",
         "shocks": {"equity": -0.17, "real_estate": -0.14, "rates": 0.025,
                    "credit": 0.042, "usd_gbp": -0.11, "volatility": 0.20, "gold": 0.04}},
        {"name": "liquidity_air_pocket", "type": "hypothetical",
         "shocks": {"equity": -0.12, "real_estate": -0.27, "rates": 0.007,
                    "credit": 0.031, "usd_gbp": 0.025, "volatility": 0.34, "gold": -0.04}},
    ],
    "reverse_direction": {"equity": -0.18, "real_estate": -0.13, "rates": 0.018,
                          "credit": 0.030, "usd_gbp": -0.08, "volatility": 0.22, "gold": -0.02},
}


def coupon_dates(maturity: str, frequency: int, settlement: str) -> list[pd.Timestamp]:
    current = pd.Timestamp(maturity)
    out = [current]
    step = pd.DateOffset(months=12 // frequency)
    while current - step > pd.Timestamp(settlement):
        current -= step
        out.append(current)
    return list(reversed(out))


def bond_price(instrument: dict, market: dict) -> tuple[float, float, float]:
    dates = coupon_dates(instrument["maturity"], instrument["coupon_frequency"], market["valuation_date"])
    first_prior = dates[0] - pd.DateOffset(months=12 // instrument["coupon_frequency"])
    settle = pd.Timestamp(market["valuation_date"])
    w = (dates[0] - settle).days / (dates[0] - first_prior).days
    powers = w + np.arange(len(dates))
    cash = np.full(len(dates), 100 * instrument["coupon"] / instrument["coupon_frequency"])
    cash[-1] += 100.0
    yield_ = market["risk_free"][instrument["currency"]] + market["credit_spreads"][instrument["bond_id"]]
    denominator = 1 + yield_ / instrument["coupon_frequency"]
    pv = cash / denominator ** powers
    dirty = float(pv.sum())
    derivative = float(np.sum(-powers / instrument["coupon_frequency"] * pv / denominator))
    modified = -derivative / dirty
    value = instrument["face"] / 100.0 * dirty * market["fx_to_gbp"][instrument["currency"]]
    return value, -modified * value, float(modified)


def option_price(kind: str, spot: float, strike: float, time: float, rate: float,
                 dividend: float, vol: float) -> dict[str, float]:
    sigma = vol * math.sqrt(time)
    d1 = (math.log(spot / strike) + (rate - dividend + 0.5 * vol * vol) * time) / sigma
    d2 = d1 - sigma
    if kind == "call":
        value = spot * math.exp(-dividend * time) * stats.norm.cdf(d1) - strike * math.exp(-rate * time) * stats.norm.cdf(d2)
        delta = math.exp(-dividend * time) * stats.norm.cdf(d1)
    else:
        value = strike * math.exp(-rate * time) * stats.norm.cdf(-d2) - spot * math.exp(-dividend * time) * stats.norm.cdf(-d1)
        delta = math.exp(-dividend * time) * (stats.norm.cdf(d1) - 1)
    gamma = math.exp(-dividend * time) * stats.norm.pdf(d1) / (spot * sigma)
    vega = spot * math.exp(-dividend * time) * stats.norm.pdf(d1) * math.sqrt(time)
    return {"value": float(value), "delta": float(delta), "gamma": float(gamma), "vega": float(vega)}


def reference_price(instrument: dict, market: dict) -> dict[str, float | str]:
    key = instrument["instrument_id"]
    kind = instrument["kind"]
    fx = market["fx_to_gbp"][instrument["currency"]]
    factors = {name: 0.0 for name in ("equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate")}
    row: dict[str, float | str] = {
        "instrument": key, "kind": kind, "asset_class": instrument["asset_class"],
        "currency": instrument["currency"], "quadratic_equity": 0.0,
    }
    if kind == "equity":
        sec = market["securities"][instrument["ticker"]]
        value = instrument["quantity"] * sec["spot"] * fx
        factors["equity"] = value * sec["beta"]
        factors["usd_gbp"] = value if instrument["currency"] == "USD" else 0.0
        if instrument["ticker"] == "WRW":
            factors["real_estate"] = value * 0.70
    elif kind == "fund":
        fund = market["funds"][instrument["fund_id"]]
        value = instrument["quantity"] * fund["nav"] * fx
        for factor, exposure in fund["loadings"].items():
            factors[factor] = value * exposure
        factors["usd_gbp"] = value if instrument["currency"] == "USD" else 0.0
    elif kind == "bond":
        value, yield_sensitivity, _ = bond_price(instrument, market)
        factors["rates"] = yield_sensitivity
        factors["credit"] = yield_sensitivity
        factors["usd_gbp"] = value if instrument["currency"] == "USD" else 0.0
    elif kind == "fx_forward":
        time = (pd.Timestamp(instrument["maturity"]) - pd.Timestamp(market["valuation_date"])).days / 365.0
        spot = market["fx_to_gbp"][instrument["quote_currency"]]
        rq = market["risk_free"][instrument["quote_currency"]]
        rb = market["risk_free"][instrument["base_currency"]]
        dfq, dfb = math.exp(-rq * time), math.exp(-rb * time)
        value = instrument["notional_quote"] * (spot * dfq - instrument["strike"] * dfb)
        factors["usd_gbp"] = instrument["notional_quote"] * spot * dfq
        factors["rates"] = time * instrument["notional_quote"] * (
            instrument["strike"] * dfb - spot * dfq
        )
    elif kind == "option":
        sec = market["securities"][instrument["underlying"]]
        opt = market["options"][instrument["underlying"]]
        time = (pd.Timestamp(instrument["maturity"]) - pd.Timestamp(market["valuation_date"])).days / 365.0
        result = option_price(instrument["option_type"], sec["spot"], instrument["strike"], time,
                              market["risk_free"][instrument["currency"]], opt["dividend_yield"],
                              opt["volatility"])
        value = result["value"] * instrument["quantity"] * fx
        factors["equity"] = result["delta"] * sec["spot"] * sec["beta"] * instrument["quantity"] * fx
        factors["volatility"] = result["vega"] * instrument["quantity"] * fx
        factors["usd_gbp"] = value if instrument["currency"] == "USD" else 0.0
        row["quadratic_equity"] = result["gamma"] * sec["spot"] ** 2 * sec["beta"] ** 2 * instrument["quantity"] * fx
    else:
        raise ValueError(kind)
    row["value_base"] = float(value)
    row.update(factors)
    return row


def shock_market(market: dict, shocks: dict) -> dict:
    changed = json.loads(json.dumps(market))
    eq = shocks.get("equity", 0.0)
    re = shocks.get("real_estate", 0.0)
    for ticker, security in changed["securities"].items():
        security["spot"] *= 1 + security.get("beta", 1.0) * eq
        if ticker == "WRW":
            security["spot"] *= 1 + 0.70 * re
    for key, fund in changed["funds"].items():
        move = (
            fund["loadings"].get("gold", 0.0) * shocks.get("gold", 0.0)
            + fund["loadings"].get("equity", 0.0) * eq
            + fund["loadings"].get("rates", 0.0) * shocks.get("rates", 0.0)
        )
        fund["nav"] *= 1 + move
    for currency in changed["risk_free"]:
        changed["risk_free"][currency] += shocks.get("rates", 0.0)
    for key in changed["credit_spreads"]:
        changed["credit_spreads"][key] += shocks.get("credit", 0.0)
    changed["fx_to_gbp"]["USD"] *= 1 + shocks.get("usd_gbp", 0.0)
    for option in changed["options"].values():
        option["volatility"] += shocks.get("volatility", 0.0)
    return changed


def price_book(book: list[dict], market: dict) -> pd.DataFrame:
    return pd.DataFrame([reference_price(item, market) for item in book]).set_index("instrument")


def build_history() -> pd.DataFrame:
    rng = np.random.default_rng(20261205)
    dates = pd.bdate_range("2025-03-03", "2026-10-30")
    names = ["equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate"]
    vols = np.array([0.011, 0.00007, 0.000055, 0.0044, 0.0105, 0.008, 0.0095])
    corr = np.array([
        [1.0, -0.16, 0.54, 0.22, 0.62, -0.08, 0.72],
        [-0.16, 1.0, -0.34, -0.12, -0.05, 0.20, -0.19],
        [0.54, -0.34, 1.0, 0.31, 0.48, -0.18, 0.58],
        [0.22, -0.12, 0.31, 1.0, 0.11, 0.12, 0.09],
        [0.62, -0.05, 0.48, 0.11, 1.0, -0.04, 0.53],
        [-0.08, 0.20, -0.18, 0.12, -0.04, 1.0, -0.06],
        [0.72, -0.19, 0.58, 0.09, 0.53, -0.06, 1.0],
    ])
    chol = np.linalg.cholesky(corr * np.outer(vols, vols))
    common = rng.chisquare(4.0, len(dates))[:, None]
    raw = rng.standard_normal((len(dates), len(names))) @ chol.T
    draws = raw * math.sqrt((4 - 2) / 4) / np.sqrt(common / 4)
    means = np.array([0.00015, 0.0, 0.0, 0.0, 0.0, 0.0001, 0.00005])
    frame = pd.DataFrame(draws + means, index=dates, columns=names)
    frame.iloc[[104, 268, 269], :] *= np.array([[-4.2, -1.0, 3.2, 1.8, 2.7, -0.8, -3.5]])
    for number, column in enumerate(names):
        frame.iloc[(number + 7)::(17 + number * 2), number] = np.nan
    frame.iloc[50:58, 1] = np.nan
    frame.index.name = "date"
    return frame


def robust_covariance(frame: pd.DataFrame, trim: float = 0.025) -> pd.DataFrame:
    x = frame.astype(float).copy()
    for column in x:
        values = x[column].dropna().to_numpy()
        lo, hi = np.quantile(values, [trim, 1 - trim])
        x[column] = x[column].clip(lo, hi)
    names = list(x.columns)
    raw = np.empty((len(names), len(names)))
    for i, left in enumerate(names):
        for j, right in enumerate(names):
            pair = x[[left, right]].dropna()
            raw[i, j] = pair.iloc[:, 0].cov(pair.iloc[:, 1])
    raw = (raw + raw.T) / 2
    values, vectors = np.linalg.eigh(raw)
    fixed = vectors @ np.diag(np.maximum(values, 1e-12)) @ vectors.T
    return pd.DataFrame((fixed + fixed.T) / 2, index=names, columns=names)


def pnl(frame: pd.DataFrame, loads: pd.Series, quadratic: float) -> pd.Series:
    complete = frame.reindex(columns=loads.index).dropna()
    return complete @ loads + 0.5 * quadratic * complete["equity"] ** 2


def risk_for_history() -> dict:
    priced = price_book(BOOK, MARKET)
    loadings = priced[[*("equity", "rates", "credit", "usd_gbp", "volatility", "gold", "real_estate")]].sum()
    quadratic = float(priced["quadratic_equity"].sum())
    history = build_history()
    covariance = robust_covariance(history)
    returns_pnl = pnl(history, loadings, quadratic)
    q = float(np.quantile(returns_pnl, 0.01))
    sigma = float(math.sqrt(loadings @ covariance @ loadings))
    historical = -q, float(-returns_pnl[returns_pnl <= q].mean())
    z = stats.norm.ppf(0.99)
    parametric = z * sigma, sigma * stats.norm.pdf(z) / 0.01
    rng = np.random.default_rng(20261205)
    draws = rng.standard_normal((100_000, len(loadings))) @ np.linalg.cholesky(covariance).T
    draws *= math.sqrt(3 / 5) / np.sqrt(rng.chisquare(5, size=(100_000, 1)) / 5)
    simulated = pd.DataFrame(draws, columns=loadings.index) @ loadings + 0.5 * quadratic * draws[:, 0] ** 2
    mq = float(np.quantile(simulated, 0.01))
    total = float(priced["value_base"].sum())
    return {
        "portfolio_value": total,
        "complete_rows": len(returns_pnl),
        "covariance_min_eigenvalue": float(np.linalg.eigvalsh(covariance).min()),
        "daily_volatility": sigma,
        "historical_var": -q, "historical_es": historical[1],
        "parametric_var": parametric[0], "parametric_es": parametric[1],
        "mc_var": -mq, "mc_es": float(-simulated[simulated <= mq].mean()),
        "historical_var_pct": -q / total, "historical_es_pct": historical[1] / total,
        "parametric_var_pct": parametric[0] / total, "parametric_es_pct": parametric[1] / total,
        "mc_var_pct": -mq / total, "mc_es_pct": float(-simulated[simulated <= mq].mean()) / total,
    }


def backtest() -> pd.DataFrame:
    rng = np.random.default_rng(20261211)
    dates = pd.bdate_range("2025-10-31", periods=250)
    forecast = np.maximum(0.017 + 0.000_02 * np.arange(250) + rng.normal(0, 0.0015, 250), 0.012)
    loss = rng.normal(0.001, 0.007, 250)
    breach_days = [14, 71, 72, 129, 182, 183, 241]
    for day in breach_days:
        loss[day] = forecast[day] + rng.uniform(0.005, 0.014)
    return pd.DataFrame({"date": dates, "forecast_var": forecast, "actual_loss": loss})


def main() -> None:
    for part in PARTS:
        part.mkdir(parents=True, exist_ok=True)
    fixture = {"market": MARKET, "book": BOOK, "scenarios": SCENARIOS}
    for part in PARTS:
        (part / "cap05_book.json").write_text(json.dumps(fixture["book"], indent=2) + "\n", encoding="utf-8")
        (part / "cap05_market.json").write_text(json.dumps(fixture["market"], indent=2) + "\n", encoding="utf-8")
        if part.parent.name != "part1":
            build_history().to_csv(part / "cap05_factor_returns.csv", float_format="%.12g")
            backtest().to_csv(part / "cap05_backtest.csv", index=False, float_format="%.12g")
            (part / "cap05_scenarios.json").write_text(json.dumps(fixture["scenarios"], indent=2) + "\n", encoding="utf-8")
    priced = price_book(BOOK, MARKET)
    risks = risk_for_history()
    losses = []
    total = float(priced["value_base"].sum())
    for scenario in SCENARIOS["scenarios"]:
        changed = shock_market(MARKET, scenario["shocks"])
        losses.append((scenario["name"], float((price_book(BOOK, changed)["value_base"].sum() - total))))
    print("PRICING")
    print(priced.to_string())
    print("\nTOTAL", total)
    print("\nRISK")
    print(json.dumps(risks, indent=2))
    print("\nSCENARIOS")
    print(json.dumps(losses, indent=2))
    bt = backtest()
    flags = bt.actual_loss > bt.forecast_var
    n, k, p = len(flags), int(flags.sum()), 0.01
    ll = lambda c, prob: c * math.log(prob) if c else 0.0
    lr = -2 * ((ll(n-k, 1-p) + ll(k, p)) - (ll(n-k, 1-k/n) + ll(k, k/n)))
    print("\nBACKTEST", {"breaches": k, "expected": n * p, "kupiec_p": float(stats.chi2.sf(lr, 1))})


if __name__ == "__main__":
    main()
