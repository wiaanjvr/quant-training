"""Generate the CAP04 optimiser inputs and independently derived reference figures."""

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
CAP = ROOT / "content" / "lessons" / "CAP" / "CAP04"

TICKERS = ["ALD", "BWS", "CGP", "QLN", "VRC", "ASE", "CFA", "HBR", "CPM", "MMU", "THB", "ABE"]
SECTOR = {
    "ALD": "Technology", "BWS": "Technology", "CGP": "Real Estate",
    "QLN": "Technology", "VRC": "Technology", "ASE": "Industrials",
    "CFA": "Industrials", "HBR": "Real Estate", "CPM": "Materials",
    "MMU": "Financials", "THB": "Financials", "ABE": "Real Estate",
}
CURRENCY = {
    "ALD": "USD", "BWS": "GBP", "CGP": "USD", "QLN": "USD",
    "VRC": "USD", "ASE": "EUR", "CFA": "GBP", "HBR": "GBP",
    "CPM": "EUR", "MMU": "USD", "THB": "USD", "ABE": "USD",
}
BETA = {
    "ALD": 1.00, "BWS": 1.37, "CGP": 0.52, "QLN": 1.07,
    "VRC": 1.34, "ASE": 1.11, "CFA": 1.04, "HBR": 1.03,
    "CPM": 1.27, "MMU": 0.74, "THB": 1.20, "ABE": 0.41,
}
MARKET = np.array([.13, .07, .06, .12, .10, .06, .07, .07, .05, .10, .09, .08])
VOL = np.array([.19, .27, .16, .23, .26, .20, .18, .21, .28, .17, .22, .15])
STANDARD_ERROR = np.array([.024, .034, .018, .030, .035, .025, .022, .025, .039, .021, .029, .017])


def covariance() -> pd.DataFrame:
    rng = np.random.default_rng(20261030)
    n = len(TICKERS)
    corr = np.eye(n) * 0.0
    common = {s: rng.uniform(.22, .42) for s in set(SECTOR.values())}
    currency = {c: rng.uniform(.08, .18) for c in set(CURRENCY.values())}
    for i in range(n):
        for j in range(n):
            if i == j:
                corr[i, j] = 1.0
            else:
                same_sector = 0.12 + common[SECTOR[TICKERS[i]]] if SECTOR[TICKERS[i]] == SECTOR[TICKERS[j]] else 0.0
                same_currency = currency[CURRENCY[TICKERS[i]]] if CURRENCY[TICKERS[i]] == CURRENCY[TICKERS[j]] else 0.0
                corr[i, j] = .14 + same_sector + same_currency
    corr = (corr + corr.T) / 2
    np.fill_diagonal(corr, 1.0)
    eigenvalues, eigenvectors = np.linalg.eigh(corr)
    corr = eigenvectors @ np.diag(np.maximum(eigenvalues, .03)) @ eigenvectors.T
    root = np.sqrt(np.diag(corr))
    corr = corr / np.outer(root, root)
    result = np.outer(VOL, VOL) * corr
    return pd.DataFrame(result, index=TICKERS, columns=TICKERS)


def build():
    cov = covariance()
    universe = pd.DataFrame({
        "ticker": TICKERS,
        "sector": [SECTOR[t] for t in TICKERS],
        "currency": [CURRENCY[t] for t in TICKERS],
        "vendor_beta": [BETA[t] for t in TICKERS],
        "market_weight": MARKET,
        "standard_error": STANDARD_ERROR,
    })
    views = pd.DataFrame([
        ("technology", "ALD", "VRC", .018, .65),
        ("listed_real_estate", "HBR", "CGP", .012, .55),
        ("bank_quality", "MMU", "THB", .010, .60),
        ("industrial_margin", "CFA", "ASE", .008, .50),
    ], columns=["view", "long", "short", "q", "confidence"])
    mandate = {
        "base_currency": "USD",
        "max_position": 0.18,
        "max_sector": 0.42,
        "exclude": ["BWS", "CPM"],
        "beta": [0.82, 1.18],
        "max_currency": {"USD": 0.65, "GBP": 0.42, "EUR": 0.30},
        "max_turnover": 0.90,
    }
    infeasible = dict(mandate)
    infeasible["max_position"] = 0.08
    lots = pd.DataFrame([
        ("ALD", "2022-03-18", 420, 62.0),
        ("ALD", "2025-05-14", 180, 118.0),
        ("BWS", "2021-09-03", 240, 35.0),
        ("BWS", "2024-11-22", 90, 82.0),
        ("CGP", "2023-02-10", 760, 54.0),
        ("QLN", "2021-07-16", 310, 41.0),
        ("QLN", "2025-08-07", 170, 94.0),
        ("VRC", "2024-06-21", 300, 73.0),
        ("ASE", "2022-10-11", 390, 48.0),
        ("CFA", "2020-04-06", 350, 70.0),
        ("HBR", "2023-12-01", 300, 67.0),
        ("CPM", "2022-01-19", 260, 33.0),
        ("MMU", "2024-03-28", 410, 63.0),
        ("THB", "2025-02-14", 230, 92.0),
    ], columns=["ticker", "acquired", "quantity", "cost"])
    prices = pd.Series({
        "ALD": 104.0, "BWS": 76.0, "CGP": 69.0, "QLN": 83.0,
        "VRC": 91.0, "ASE": 58.0, "CFA": 79.0, "HBR": 61.0,
        "CPM": 52.0, "MMU": 74.0, "THB": 108.0, "ABE": 46.0,
    }, name="price_usd")
    cost = pd.Series({
        "ALD": .0018, "BWS": .0026, "CGP": .0016, "QLN": .0021,
        "VRC": .0025, "ASE": .0020, "CFA": .0022, "HBR": .0019,
        "CPM": .0030, "MMU": .0017, "THB": .0024, "ABE": .0015,
    }, name="one_way_cost")

    files = [
        ("cap04_universe.csv", universe.to_csv(index=False)),
        ("cap04_covariance.csv", cov.to_csv()),
        ("cap04_views.csv", views.to_csv(index=False)),
        ("cap04_mandate.json", json.dumps(mandate, indent=2) + "\n"),
        ("cap04_infeasible_mandate.json", json.dumps(infeasible, indent=2) + "\n"),
        ("cap04_lots.csv", lots.to_csv(index=False)),
        ("cap04_prices.csv", prices.rename_axis("ticker").reset_index(name="price_usd").to_csv(index=False)),
        ("cap04_costs.csv", cost.rename_axis("ticker").reset_index(name="one_way_cost").to_csv(index=False)),
    ]
    for part in ("part1", "part2", "part3", "part4"):
        folder = CAP / part / "files"
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in files:
            (folder / name).write_text(text, encoding="utf-8")

    market = universe.set_index("ticker")["market_weight"]
    market /= market.sum()
    delta = .05 / float(market @ cov @ market)
    prior = delta * cov @ market
    print(f"market_delta={delta:.8f}")
    print(pd.Series(prior, index=TICKERS, name="prior_excess").round(6).to_string())
    holding_value = (lots.assign(price=lots["ticker"].map(prices), value=lambda x: x["quantity"] * x["price"])
                     .groupby("ticker")["value"].sum())
    print(f"legacy_invested_usd={holding_value.sum():,.2f}")
    print((holding_value / holding_value.sum()).sort_index().round(6).rename("legacy_weight").to_string())
    assert np.linalg.eigvalsh(cov.to_numpy()).min() > 0
    assert abs(MARKET.sum() - 1.0) < 1e-12


if __name__ == "__main__":
    build()
