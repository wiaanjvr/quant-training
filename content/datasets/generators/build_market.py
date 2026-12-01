"""Build the v1 market datasets: three years of the firm's world, clean and as exported.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_market.py

This generator extends ``build_universe.py``. It reads ``v1/universe.csv`` (never
writes it) and produces everything a Milestone 2 lesson on pandas or SQL needs:

    v1/market/securities.csv      the 60 companies, cleaned, with listing date and market beta
    v1/market/prices.csv          daily close and volume, every Mon-Fri, 2023-11-01 to 2026-10-30
    v1/market/regimes.csv         the market regime in force on each day
    v1/market/index.csv           market-cap-weighted index of the 60 names (USD), base 1000
    v1/market/fundamentals.csv    annual statements FY2021 to FY2025
    v1/market/fx_rates.csv        daily USD value of one GBP, EUR and ZAR
    v1/market/clients.csv         41 fictional households
    v1/market/accounts.csv        their 72 single-currency custody accounts
    v1/market/transactions.csv    every cash and security movement in those accounts
    v1/market/holdings.csv        positions at 2026-10-30, replayed from the transactions
    v1/market/prices.parquet      prices.csv with real column types
    v1/market/transactions.parquet
    v1/market/exports/*.csv       three files as a custodian or vendor sends them, with planted defects
    v1/market/manifest.json       row counts, columns, hashes, regime dates, every planted defect
    v1/firm.db                    the clean tables as a SQLite database (keys, no secondary indexes)

How the numbers are made (the manifest repeats the parts a challenge can rely on):

* Prices. Daily log returns follow a factor model,
  ``r = alpha + beta * market + loading * sector + idiosyncratic``.
  The market factor switches between four regimes (bull, bear, high_volatility, calm)
  along a persistent Markov chain; each regime has its own drift and volatility and
  scales sector and stock-specific risk too, so volatility clusters and correlations
  rise in stress. All shocks are Student-t, so tails are fat. Each stock's
  idiosyncratic risk is calibrated so that its total volatility lands on a target
  drawn from its sector, size and profitability.
* Consistency with the universe snapshot. The close on 2026-10-30 is the universe
  ``price``. The return from the close on 2025-10-30 (twelve months, 261 business days
  earlier) is the universe ``one_year_return``, as closely as prices in whole cents
  allow. This is done by adding one constant to each stock's daily log return over
  that final year: a change of drift, never of volatility.
* The regime path is drawn, not designed. Regime paths, and then markets on each
  acceptable path, are drawn in a fixed order until one satisfies the stated acceptance
  rules (a 16-28% bear market in the index with its recovery, a real high-volatility
  episode, a final year compatible with the universe's returns, regimes that behave as
  labelled). The rules and the draw that passed are recorded in the manifest.
* Fundamentals. FY2025 ties to the universe exactly (EPS, ROE, debt to equity, market
  capitalisation, dividend yield). Earlier years are rolled backwards with sector
  growth, a macro and commodity cycle, margins that wander, and an equity account that
  moves by earnings, dividends and net buy-backs.
* Clients, accounts, transactions. Every account holds one currency and trades only
  securities listed in it; a family's multi-currency exposure is the set of its
  accounts. Money is kept in integer cents, trades are at that day's close, cash is
  never negative, fees are charged at each calendar quarter end and dividends are paid
  on holdings at the previous close. Holdings are not stored by the simulator: they
  are rebuilt by replaying ``transactions.csv`` as read back from disk.
* Exports. The three files under ``exports/`` are damaged on purpose. Every defect is
  listed in the manifest with its line, key and correct value.

The generator is seeded and deterministic: the same seed gives byte-identical files.
Change the data by bumping the version (``v2``), never by editing ``v1`` in place.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sqlite3
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from scipy.signal import lfilter

SEED = 20260214
VERSION = "v1"
V1_DIR = Path(__file__).resolve().parent.parent / VERSION
OUT_DIR = V1_DIR / "market"
EXPORT_DIR = OUT_DIR / "exports"
DB_PATH = V1_DIR / "firm.db"

START_DATE = "2023-11-01"
END_DATE = "2026-10-30"
ANCHOR_DATE = "2025-10-30"  # twelve months before the snapshot: the base of one_year_return
TRADING_DAYS = 252  # annualisation convention used throughout

# Independent random streams, so that changing one part of the build never disturbs another.
STREAMS = {
    "stocks": 1,
    "market": 2,
    "fx": 4,
    "volume": 5,
    "fundamentals": 6,
    "securities": 7,
    "clients": 8,
    "accounts": 9,
    "exports": 10,
}


def stream(name: str, *extra: int) -> np.random.Generator:
    return np.random.default_rng([SEED, STREAMS[name], *extra])


# --------------------------------------------------------------------------------------
# Model parameters
# --------------------------------------------------------------------------------------

REGIMES = ("bull", "bear", "high_volatility", "calm")

# Market factor by regime: annualised drift and volatility of its daily log return, and
# the multipliers applied to sector-factor and stock-specific volatility in that regime.
REGIME_MODEL = {
    "bull": dict(drift=0.22, vol=0.120, sector_scale=0.95, stock_scale=0.95, volume_scale=1.00),
    "bear": dict(drift=-0.55, vol=0.220, sector_scale=1.25, stock_scale=1.20, volume_scale=1.15),
    "high_volatility": dict(drift=-0.05, vol=0.310, sector_scale=1.50, stock_scale=1.45, volume_scale=1.35),
    "calm": dict(drift=0.08, vol=0.085, sector_scale=0.80, stock_scale=0.85, volume_scale=0.90),
}

# Daily transition probabilities, rows and columns in REGIMES order. The diagonal sets
# the persistence: expected spells of about 125, 67, 29 and 100 business days.
TRANSITION = np.array(
    [
        [0.9920, 0.0025, 0.0025, 0.0030],
        [0.0090, 0.9850, 0.0045, 0.0015],
        [0.0140, 0.0070, 0.9650, 0.0140],
        [0.0060, 0.0015, 0.0025, 0.9900],
    ]
)

# Sector: typical market beta, annualised volatility of the sector factor, typical total volatility.
SECTOR_RISK = {
    "Technology": dict(beta=1.25, sector_vol=0.13, vol=0.330),
    "Healthcare": dict(beta=0.85, sector_vol=0.10, vol=0.270),
    "Financials": dict(beta=1.10, sector_vol=0.11, vol=0.250),
    "Consumer Staples": dict(beta=0.60, sector_vol=0.07, vol=0.185),
    "Consumer Discretionary": dict(beta=1.15, sector_vol=0.10, vol=0.290),
    "Industrials": dict(beta=1.05, sector_vol=0.08, vol=0.245),
    "Energy": dict(beta=0.95, sector_vol=0.16, vol=0.310),
    "Materials": dict(beta=1.10, sector_vol=0.13, vol=0.300),
    "Utilities": dict(beta=0.50, sector_vol=0.08, vol=0.175),
    "Real Estate": dict(beta=0.80, sector_vol=0.11, vol=0.225),
}
SECTORS = sorted(SECTOR_RISK)
VOL_FLOOR, VOL_CAP = 0.155, 0.445  # targets for annualised volatility are kept inside this band

# Nominal conversion rates, used only to compare company sizes across currencies when
# drawing risk targets and client preferences. Reported figures use fx_rates.csv.
NOMINAL_USD = {"USD": 1.0, "GBP": 1.27, "EUR": 1.09, "ZAR": 0.055}

# Exchange rates: USD per unit. Mean-reverting log rates with correlated fat-tailed shocks
# and a loading on the market factor (the rand weakens when equities fall).
FX_MODEL = {
    "EUR": dict(start=1.0570, mean=1.0900, vol=0.070, market=0.04),
    "GBP": dict(start=1.2150, mean=1.2700, vol=0.078, market=0.08),
    "ZAR": dict(start=0.0536, mean=0.0550, vol=0.140, market=0.25),
}
FX_CURRENCIES = sorted(FX_MODEL)
FX_CORRELATION = np.array([[1.00, 0.65, 0.35], [0.65, 1.00, 0.35], [0.35, 0.35, 1.00]])
FX_REVERSION = 0.010  # share of the gap to the long-run mean closed each day

# Sector: return on equity (as in build_universe), EBITDA margin, depreciation and amortisation
# as a share of revenue, capital expenditure as a multiple of D&A, other liabilities as a
# share of revenue, working capital as a share of revenue, revenue growth, sensitivity to
# the macro cycle and to the commodity cycle.
SECTOR_FUNDAMENTALS = {
    "Technology": dict(roe=0.200, ebitda=0.30, da=0.060, capex=0.90, other=0.30, nwc=0.05, growth=0.100, cyc=1.0, commodity=0.00),
    "Healthcare": dict(roe=0.160, ebitda=0.25, da=0.050, capex=1.00, other=0.28, nwc=0.12, growth=0.060, cyc=0.3, commodity=0.00),
    "Financials": dict(roe=0.115, ebitda=0.33, da=0.020, capex=1.00, other=0.00, nwc=0.00, growth=0.050, cyc=1.0, commodity=0.00),
    "Consumer Staples": dict(roe=0.180, ebitda=0.14, da=0.035, capex=1.05, other=0.22, nwc=0.08, growth=0.040, cyc=0.3, commodity=0.00),
    "Consumer Discretionary": dict(roe=0.140, ebitda=0.15, da=0.050, capex=1.10, other=0.25, nwc=0.10, growth=0.050, cyc=1.5, commodity=0.00),
    "Industrials": dict(roe=0.130, ebitda=0.16, da=0.045, capex=1.10, other=0.27, nwc=0.15, growth=0.050, cyc=1.2, commodity=0.00),
    "Energy": dict(roe=0.120, ebitda=0.27, da=0.110, capex=1.10, other=0.30, nwc=0.08, growth=0.030, cyc=1.0, commodity=0.60),
    "Materials": dict(roe=0.110, ebitda=0.22, da=0.080, capex=1.10, other=0.25, nwc=0.14, growth=0.030, cyc=1.2, commodity=0.45),
    "Utilities": dict(roe=0.095, ebitda=0.38, da=0.130, capex=1.15, other=0.35, nwc=0.05, growth=0.035, cyc=0.3, commodity=0.00),
    "Real Estate": dict(roe=0.070, ebitda=0.65, da=0.030, capex=1.00, other=0.25, nwc=0.02, growth=0.040, cyc=0.5, commodity=0.00),
}
FISCAL_YEARS = [2021, 2022, 2023, 2024, 2025]  # fiscal years end on 31 December
MACRO_CYCLE = {2021: 0.05, 2022: 0.03, 2023: -0.02, 2024: 0.00, 2025: 0.01}
COMMODITY_CYCLE = {2020: -0.10, 2021: 0.10, 2022: 0.25, 2023: 0.05, 2024: -0.02, 2025: -0.05}

# The six loss-makers each have a story, so that their history is instructive rather than random:
# price to sales in FY2025, revenue growth FY2021..FY2025, net margin FY2021..FY2024 (FY2025
# comes from the universe), dividend payout while profitable, a non-cash impairment in FY2025
# as a multiple of the loss, and whether losses are funded by issuing shares.
LOSS_STORIES = {
    "HLD": dict(ps=6.0, growth=[0.45, 0.40, 0.35, 0.30, 0.28], margin=[-0.60, -0.50, -0.40, -0.32], payout=0.0, impairment=0.0, issuer=True),
    "ELB": dict(ps=12.0, growth=[0.30, 0.25, 0.22, 0.20, 0.18], margin=[-0.62, -0.55, -0.48, -0.42], payout=0.0, impairment=0.0, issuer=True),
    "SBT": dict(ps=10.0, growth=[0.06, 0.05, 0.02, -0.03, -0.07], margin=[0.16, 0.15, 0.12, 0.06], payout=0.35, impairment=1.8, issuer=False),
    "LDR": dict(ps=0.6, growth=[0.04, 0.01, -0.02, -0.04, -0.05], margin=[0.034, 0.027, 0.011, -0.004], payout=0.40, impairment=0.0, issuer=False),
    "HXR": dict(ps=1.2, growth=[0.12, 0.18, 0.05, -0.06, -0.12], margin=[0.07, 0.09, 0.04, -0.06], payout=0.30, impairment=0.9, issuer=False),
    "TRS": dict(ps=0.4, growth=[0.20, 0.14, -0.10, -0.08, -0.05], margin=[0.075, 0.090, 0.020, -0.012], payout=0.35, impairment=0.0, issuer=False),
}
# Financials carry liabilities that are not debt (deposits, policy reserves), as a multiple of equity.
FINANCIAL_LIABILITIES = {"GRB": (8.0, 11.0), "THB": (8.0, 11.0), "IRA": (4.0, 6.5), "MMU": (4.0, 6.5), "KSC": (1.5, 4.0), "PNF": (1.5, 4.0)}

# Clients: name, segment, base currency, risk profile, year onboarded, accounts as (type, currency).
# The first account is always in the base currency. Names follow the lessons already written
# (Okafor, Lindqvist, Hartwell, Marchetti, the Vale Charitable Foundation); all are fictional.
CLIENTS = [
    ("Okafor Family Trust", "UHNW", "USD", "balanced", 2016, [("trust", "USD"), ("trust", "GBP"), ("discretionary", "EUR")]),
    ("Lindqvist Foundation", "UHNW", "EUR", "conservative", 2013, [("trust", "EUR"), ("trust", "USD")]),
    ("Lindqvist Estate", "HNW", "EUR", "conservative", 2022, [("trust", "EUR")]),
    ("Hartwell Family Office", "UHNW", "GBP", "growth", 2014, [("discretionary", "GBP"), ("advisory", "USD"), ("discretionary", "EUR")]),
    ("Marchetti Family Office", "UHNW", "EUR", "balanced", 2018, [("discretionary", "EUR"), ("advisory", "USD")]),
    ("Vale Charitable Foundation", "HNW", "GBP", "conservative", 2012, [("trust", "GBP")]),
    ("Ashworth Family", "HNW", "GBP", "balanced", 2015, [("discretionary", "GBP"), ("discretionary", "USD")]),
    ("Bekker Family Trust", "HNW", "ZAR", "balanced", 2019, [("trust", "ZAR"), ("trust", "USD")]),
    ("Abernethy Settlement", "HNW", "GBP", "conservative", 2012, [("trust", "GBP")]),
    ("Nkosi Family Trust", "UHNW", "ZAR", "growth", 2020, [("trust", "ZAR"), ("discretionary", "USD"), ("advisory", "GBP")]),
    ("van der Merwe Family", "HNW", "ZAR", "balanced", 2021, [("discretionary", "ZAR"), ("advisory", "USD")]),
    ("Pillay Family Trust", "HNW", "ZAR", "conservative", 2024, [("trust", "ZAR")]),
    ("Mokoena Family", "HNW", "ZAR", "growth", 2025, [("discretionary", "ZAR"), ("discretionary", "USD")]),
    ("Rothwell Family", "HNW", "GBP", "growth", 2017, [("advisory", "GBP")]),
    ("Pemberton-Hale Family", "UHNW", "GBP", "balanced", 2013, [("discretionary", "GBP"), ("discretionary", "USD"), ("advisory", "EUR")]),
    ("Sinclair Trust", "HNW", "GBP", "conservative", 2016, [("trust", "GBP"), ("trust", "USD")]),
    ("Whitcombe Family", "HNW", "GBP", "balanced", 2024, [("discretionary", "GBP")]),
    ("Delacroix Family", "HNW", "EUR", "balanced", 2019, [("discretionary", "EUR"), ("advisory", "USD")]),
    ("Brandt Family Trust", "UHNW", "EUR", "conservative", 2015, [("trust", "EUR"), ("trust", "USD"), ("discretionary", "GBP")]),
    ("Vandenberg Family", "HNW", "EUR", "growth", 2025, [("advisory", "EUR")]),
    ("Kaltenbach Family Office", "UHNW", "EUR", "growth", 2021, [("discretionary", "EUR"), ("advisory", "USD")]),
    ("O'Riordan Family", "HNW", "EUR", "balanced", 2018, [("discretionary", "EUR"), ("discretionary", "GBP")]),
    ("Santoro Family", "HNW", "EUR", "conservative", 2022, [("discretionary", "EUR")]),
    ("Whitlock Family Trust", "HNW", "USD", "balanced", 2014, [("trust", "USD")]),
    ("Callahan Family", "HNW", "USD", "growth", 2024, [("discretionary", "USD")]),
    ("Nakamura Family Trust", "UHNW", "USD", "balanced", 2017, [("trust", "USD"), ("discretionary", "USD"), ("advisory", "EUR")]),
    ("Reyes-Montoya Family", "HNW", "USD", "growth", 2020, [("advisory", "USD"), ("discretionary", "EUR")]),
    ("Abiodun Family", "HNW", "USD", "balanced", 2022, [("discretionary", "USD"), ("discretionary", "GBP")]),
    ("Goldfarb Family Office", "UHNW", "USD", "growth", 2019, [("advisory", "USD"), ("discretionary", "USD")]),
    ("Thackeray Trust", "HNW", "USD", "conservative", 2013, [("trust", "USD")]),
    ("Iyer Family Trust", "HNW", "USD", "balanced", 2021, [("trust", "USD"), ("discretionary", "GBP")]),
    ("Haddad Family", "HNW", "USD", "balanced", 2025, [("discretionary", "USD")]),
    ("Kruger Family", "HNW", "ZAR", "conservative", 2016, [("discretionary", "ZAR")]),
    ("Farrington Family", "HNW", "GBP", "growth", 2023, [("discretionary", "GBP"), ("advisory", "USD")]),
    ("Chen-Whitfield Family", "UHNW", "USD", "growth", 2020, [("discretionary", "USD"), ("advisory", "USD"), ("discretionary", "GBP")]),
    ("Balogun Family Trust", "HNW", "GBP", "balanced", 2024, [("trust", "GBP")]),
    ("Sorensen Family", "HNW", "EUR", "balanced", 2018, [("advisory", "EUR")]),
    ("Mahlangu Family Trust", "HNW", "ZAR", "balanced", 2022, [("trust", "ZAR"), ("discretionary", "USD")]),
    ("Prescott Family", "HNW", "USD", "conservative", 2026, [("discretionary", "USD")]),
    ("Zielinski Family", "HNW", "EUR", "growth", 2024, [("discretionary", "EUR")]),
    ("Montague Settlement", "HNW", "GBP", "balanced", 2015, [("trust", "GBP"), ("trust", "USD")]),
]
# Camille Laurent (Head of Client Advisory) keeps the firm's longest-standing relationships herself.
HEAD_OF_ADVISORY = "Camille Laurent"
HEAD_OF_ADVISORY_CLIENTS = {
    "Okafor Family Trust",
    "Lindqvist Foundation",
    "Hartwell Family Office",
    "Marchetti Family Office",
    "Vale Charitable Foundation",
}
ADVISERS_BY_CURRENCY = {
    "USD": ["Priya Nair", "Sophie Bramwell", "Thomas Ellery"],
    "GBP": ["Thomas Ellery", "Priya Nair"],
    "EUR": ["Henrik Aasen", "Sophie Bramwell"],
    "ZAR": ["Lerato Mabuza"],
}
# The opening deposits of the Okafor Family Trust are set by hand: Dev's month-end sheet values it near forty million.
FIXED_OPENING_DEPOSITS = {("Okafor Family Trust", 0): 20_800_000, ("Okafor Family Trust", 1): 7_900_000, ("Okafor Family Trust", 2): 4_600_000}

# Annual management fee in basis points of account value, charged in four quarterly instalments.
FEE_BPS = {
    "HNW": {"discretionary": 100, "advisory": 65, "trust": 80},
    "UHNW": {"discretionary": 70, "advisory": 45, "trust": 55},
}
# How often a portfolio is reviewed (expected reviews a year) and how likely a review replaces a holding.
REVIEW_STYLE = {
    "discretionary": dict(reviews=4.4, switch=0.40),
    "advisory": dict(reviews=2.1, switch=0.30),
    "trust": dict(reviews=3.0, switch=0.30),
}
# What each risk profile likes to own: selection weight by sector, and the share kept in cash.
RISK_PROFILES = {
    "conservative": dict(
        cash=0.060,
        tilt={
            "Utilities": 2.2, "Consumer Staples": 2.0, "Real Estate": 1.6, "Financials": 1.3, "Healthcare": 1.2,
            "Industrials": 0.9, "Energy": 0.7, "Materials": 0.6, "Consumer Discretionary": 0.6, "Technology": 0.4,
        },
    ),
    "balanced": dict(
        cash=0.040,
        tilt={
            "Utilities": 1.0, "Consumer Staples": 1.0, "Real Estate": 1.0, "Financials": 1.1, "Healthcare": 1.1,
            "Industrials": 1.0, "Energy": 0.9, "Materials": 0.9, "Consumer Discretionary": 1.0, "Technology": 1.2,
        },
    ),
    "growth": dict(
        cash=0.025,
        tilt={
            "Utilities": 0.4, "Consumer Staples": 0.6, "Real Estate": 0.5, "Financials": 1.0, "Healthcare": 1.5,
            "Industrials": 1.1, "Energy": 0.8, "Materials": 0.9, "Consumer Discretionary": 1.5, "Technology": 2.4,
        },
    ),
}

# Planted defects in the exported files (see export_* below and the manifest).
FEED_TICKERS = ["ALD", "AMM", "CFA", "GRB", "HVU", "JNF", "NGB", "PNF", "QLN", "QWL", "RVD", "SBT"]
FEED_DAYS = 250
FEED_SPLIT = dict(ticker="NGB", date="2026-05-18", ratio=2)
FEED_STALE_TICKER = "HVU"
EXPORT_MONTH = "2026-09"


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------


def cents_text(cents: int) -> str:
    """Integer cents as a decimal string with two places, without passing through a float."""
    sign = "-" if cents < 0 else ""
    cents = abs(int(cents))
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def nice_amount(value: float) -> int:
    """A money amount rounded to two significant figures, the way people choose transfer sizes."""
    if value <= 0:
        return 0
    magnitude = 10 ** (int(math.floor(math.log10(value))) - 1)
    return int(round(value / magnitude) * magnitude)


def round_lot(quantity: int) -> int:
    """Round a share quantity down to the size a dealer would actually trade."""
    if quantity >= 20_000:
        return quantity // 1_000 * 1_000
    if quantity >= 2_000:
        return quantity // 100 * 100
    if quantity >= 200:
        return quantity // 10 * 10
    return max(quantity, 0)


def csv_text(header: list[str], rows: list[list]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def spells(labels: list[str]) -> list[tuple[int, int, str]]:
    """Consecutive runs of the same label as (first index, last index, label)."""
    out, start = [], 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            out.append((start, i - 1, labels[start]))
            start = i
    return out


def max_drawdown(levels: np.ndarray) -> tuple[float, int, int]:
    """Largest peak-to-trough fall as a positive fraction, with the peak and trough positions."""
    peaks = np.maximum.accumulate(levels)
    falls = 1.0 - levels / peaks
    trough = int(np.argmax(falls))
    peak = int(np.argmax(levels[: trough + 1]))
    return float(falls[trough]), peak, trough


# --------------------------------------------------------------------------------------
# The universe snapshot (read, cleaned, never written)
# --------------------------------------------------------------------------------------


def load_universe() -> pd.DataFrame:
    """universe.csv with its documented defects repaired, one row per company, sorted by ticker."""
    raw = (V1_DIR / "universe.csv").read_bytes()
    expected = json.loads((V1_DIR / "manifest.json").read_text(encoding="utf-8"))["sha256"]
    assert hashlib.sha256(raw).hexdigest() == expected, "universe.csv does not match its manifest"
    reader = csv.reader(io.StringIO(raw.decode("utf-8")))
    header = next(reader)
    rows: dict[str, dict] = {}
    for record in reader:
        if not any(cell.strip() for cell in record):
            continue  # blank line
        row = dict(zip(header, record))
        row["ticker"] = row["ticker"].strip().upper()
        if row["ticker"] in rows:
            assert rows[row["ticker"]] == row, "duplicate ticker with different content"
            continue
        rows[row["ticker"]] = row
    table = pd.DataFrame(rows.values())
    for column in ["price", "market_cap_m", "eps", "pb", "roe", "dividend_yield", "debt_to_equity", "one_year_return"]:
        table[column] = table[column].astype(float)
    table["pe"] = pd.to_numeric(table["pe"], errors="coerce")
    table = table.sort_values("ticker").reset_index(drop=True)
    assert len(table) == 60 and table["ticker"].is_unique
    return table


# --------------------------------------------------------------------------------------
# Market simulation
# --------------------------------------------------------------------------------------


def stock_parameters(universe: pd.DataFrame) -> pd.DataFrame:
    """Per-stock risk parameters: market beta, sector loading, pre-anchor drift, volatility target."""
    rng = stream("stocks")
    rows = []
    for u in universe.itertuples():
        sector = SECTOR_RISK[u.sector]
        loss = u.eps < 0
        cap_usd = u.market_cap_m * NOMINAL_USD[u.currency]
        beta = sector["beta"] + 0.18 * rng.normal() + (0.15 if loss else 0.0)
        vol = sector["vol"] * (cap_usd / 5000.0) ** -0.06 * (1.25 if loss else 1.0) * math.exp(0.10 * rng.normal())
        rows.append(
            dict(
                ticker=u.ticker,
                beta=round(float(np.clip(beta, 0.30, 1.90)), 2),
                loading=float(rng.uniform(0.8, 1.2)),
                alpha=float(0.05 * rng.normal()),
                target_vol=float(np.clip(vol, VOL_FLOOR, VOL_CAP)),
                turnover=float(np.clip(0.0028 * math.exp(0.40 * rng.normal()), 0.0010, 0.0080)),
            )
        )
    return pd.DataFrame(rows)


def stationary_distribution() -> np.ndarray:
    """Long-run share of days the chain spends in each regime."""
    eigenvalues, eigenvectors = np.linalg.eig(TRANSITION.T)
    vector = np.real(eigenvectors[:, np.argmax(np.real(eigenvalues))])
    return vector / vector.sum()


def regime_sampler(days: int):
    """A function that draws one regime path from the Markov chain as (regime index, length in days) spells.

    Drawn spell by spell, which is the same chain as drawing it day by day: the time spent in a regime is
    geometric with the probability of leaving it, and the next regime is chosen in proportion to the
    off-diagonal entries of its row. The first regime comes from the stationary distribution.
    """
    first = np.cumsum(stationary_distribution())
    leave = 1.0 - np.diag(TRANSITION)
    onward = np.cumsum((TRANSITION - np.diag(np.diag(TRANSITION))) / leave[:, None], axis=1)
    top = len(REGIMES) - 1

    def draw(rng: np.random.Generator) -> list[tuple[int, int]]:
        state = min(int(np.searchsorted(first, rng.random())), top)
        path, covered = [], 0
        while covered < days:
            length = min(int(rng.geometric(leave[state])), days - covered)
            path.append((state, length))
            covered += length
            state = min(int(np.searchsorted(onward[state], rng.random())), top)
        return path

    return draw


def student_t(rng: np.random.Generator, df: int, size) -> np.ndarray:
    """Student-t draws rescaled to unit variance."""
    return rng.standard_t(df, size) / math.sqrt(df / (df - 2))


ACCEPTANCE_RULES = [
    "Regime path: all four regimes occur, each on at least 5% of days; bull and calm together cover at least two thirds of the period.",
    "Regime path: between 7 and 14 spells, none shorter than 10 business days; the data begins and ends in a bull or calm regime.",
    "Regime path: one or two bear spells, one of at least 40 business days; one to three high-volatility spells, one of at least 20.",
    "Regime path: the market drift the regimes imply for the final year is between -6% and +12%, in keeping with the universe's one-year returns.",
    "Market: the drift adjustment that pins the final year to the universe is small on average: within 5% over the year, "
    "both as a simple average of the 60 shares and weighted by market value.",
    "Market: the average pairwise correlation of the shares' daily log returns is between 0.24 and 0.36.",
    "Market: the index's largest peak-to-trough fall is between 16% and 28%, most of that window is the bear regime, "
    "and its trough is at least 60 business days before the end, so the recovery is in the data.",
    "Market: index returns by regime are ordered as the labels say: bull at least +12% a year and the best regime, bear at most -25% a year, calm not negative; "
    "index volatility rises from calm to bull to bear to high_volatility.",
    "Market: the index ends between 1000 and 1700, and no share closes below 1.50.",
]
SHOCK_DRAWS_PER_PATH = 15  # how many markets are tried on one acceptable regime path before moving to the next path


def acceptable_path(path: list[tuple[int, int]], days: int, anchor: int) -> bool:
    """The rules a regime path must satisfy before a market is simulated on it."""
    if not 7 <= len(path) <= 14 or min(length for _, length in path) < 10:
        return False
    kinds = [REGIMES[state] for state, _ in path]
    if kinds.count("bear") > 2 or kinds.count("high_volatility") > 3:
        return False
    first, last = REGIMES[path[0][0]], REGIMES[path[-1][0]]
    if first not in ("bull", "calm") or last not in ("bull", "calm"):
        return False
    total = dict.fromkeys(REGIMES, 0)
    longest = dict.fromkeys(REGIMES, 0)
    final_year_drift, start = 0.0, 0
    for state, length in path:
        name = REGIMES[state]
        total[name] += length
        longest[name] = max(longest[name], length)
        in_final_year = max(0, start + length - max(start, anchor + 1))
        final_year_drift += REGIME_MODEL[name]["drift"] * in_final_year / TRADING_DAYS
        start += length
    return (
        min(total.values()) >= 0.05 * days
        and total["bull"] + total["calm"] >= 2 / 3 * days
        and longest["bear"] >= 40
        and longest["high_volatility"] >= 20
        and -0.06 <= final_year_drift <= 0.12
    )


def draw_returns(universe: pd.DataFrame, params: pd.DataFrame, shares_m: np.ndarray, names: list[str], anchor: int, rng: np.random.Generator) -> dict:
    """Daily log returns of the 60 shares on a given regime path, before and after the final year is pinned."""
    days, n = len(names), len(universe)
    daily = 1.0 / math.sqrt(TRADING_DAYS)
    drift = np.array([REGIME_MODEL[r]["drift"] for r in names]) / TRADING_DAYS
    vol = np.array([REGIME_MODEL[r]["vol"] for r in names]) * daily
    shocks = student_t(rng, 5, days)
    clustering = np.empty(days)  # a mild GARCH-style multiplier: big days follow big days within a regime too
    level = 1.0
    for t in range(days):
        clustering[t] = math.sqrt(level)
        level = 0.90 * level + 0.10 * shocks[t] ** 2
    market = drift + vol * clustering * shocks

    sector_scale = np.array([REGIME_MODEL[r]["sector_scale"] for r in names])
    sector_vol = np.array([SECTOR_RISK[s]["sector_vol"] for s in SECTORS]) * daily
    sector_factors = student_t(rng, 6, (days, len(SECTORS))) * sector_vol * sector_scale[:, None]

    stock_scale = np.array([REGIME_MODEL[r]["stock_scale"] for r in names])
    noise = np.clip(student_t(rng, 4, (days, n)), -8.0, 8.0) * stock_scale[:, None]
    noise = noise / noise[1:].std(axis=0, ddof=1)

    sector_of = np.array([SECTORS.index(s) for s in universe["sector"]])
    systematic = market[:, None] * params["beta"].to_numpy() + sector_factors[:, sector_of] * params["loading"].to_numpy()
    target_var = params["target_vol"].to_numpy() ** 2 / TRADING_DAYS
    # Stock-specific variance is whatever the target leaves after systematic risk, with a floor
    # so that no share is more than about four-fifths explained by its factors.
    specific_var = np.maximum(target_var - systematic[1:].var(axis=0, ddof=1), 0.2 * target_var)
    returns = params["alpha"].to_numpy() / TRADING_DAYS + systematic + noise * np.sqrt(specific_var)
    returns[0] = 0.0  # the first day has no previous close

    # Pin both ends of the final year to the universe snapshot by shifting that year's drift:
    # one constant per share, added to each of its daily log returns after the anchor date.
    final_price = universe["price"].to_numpy()
    anchor_price = np.round(final_price / (1.0 + universe["one_year_return"].to_numpy()), 2)
    year = days - 1 - anchor
    shift = (np.log(final_price / anchor_price) - returns[anchor + 1 :].sum(axis=0)) / year
    returns[anchor + 1 :] += shift
    weight = anchor_price * shares_m * universe["currency"].map(NOMINAL_USD).to_numpy()
    return dict(
        market=market,
        returns=returns,
        final_price=final_price,
        anchor_price=anchor_price,
        average_shift=float(shift.mean() * year),
        index_shift=float((shift * weight).sum() / weight.sum() * year),
    )


def fixed_shocks(days: int) -> np.ndarray:
    """The currencies' own shocks: correlated Student-t(8) draws that do not depend on which market is tried."""
    rng = stream("fx")
    mixing = np.sqrt(8.0 / rng.chisquare(8, days)) / math.sqrt(8.0 / 6.0)
    # einsum rather than matmul: no BLAS, so the result does not depend on the machine's linear algebra library
    return np.einsum("tj,kj->tk", rng.standard_normal((days, 3)), np.linalg.cholesky(FX_CORRELATION)) * mixing[:, None]


def price_market(universe: pd.DataFrame, shares_m: np.ndarray, draw: dict, fx_shocks: np.ndarray) -> dict:
    """Closes, exchange rates and the index that follow from a draw of returns."""
    returns, market = draw["returns"], draw["market"]
    days, n = returns.shape
    daily = 1.0 / math.sqrt(TRADING_DAYS)
    after = np.cumsum(returns[::-1], axis=0)[::-1]  # after[t] = sum of returns from day t to the end
    log_price = np.log(draw["final_price"]) - (after - returns)  # exclude the return that arrives on day t itself
    close = np.round(np.exp(log_price), 2)

    # Exchange rates: each log rate is pulled towards its long-run mean and pushed by its own shock and the market's surprise.
    surprise = market - market.mean()
    fx = np.empty((days, 3))
    for k, currency in enumerate(FX_CURRENCIES):
        model = FX_MODEL[currency]
        pushes = FX_REVERSION * math.log(model["mean"]) + model["market"] * surprise + model["vol"] * daily * fx_shocks[:, k]
        pushes[0] = math.log(model["start"])
        fx[:, k] = lfilter([1.0], [1.0, -(1.0 - FX_REVERSION)], pushes)
    fx = np.round(np.exp(fx), 6)

    # Index: total market value in USD at constant (FY2025) share counts, rebased to 1000.
    usd = np.ones((days, n))
    for k, currency in enumerate(FX_CURRENCIES):
        usd[:, (universe["currency"] == currency).to_numpy()] = fx[:, [k]]
    value = (close * usd * shares_m).sum(axis=1)
    return dict(close=close, fx=fx, index=np.round(1000.0 * value / value[0], 2))


def regime_statistics(index: np.ndarray, names: list[str]) -> dict:
    """Annualised mean and volatility of the index's daily log return in each regime."""
    moves = np.diff(np.log(index))
    labels = np.array(names[1:])
    return {
        r: dict(
            days=int(names.count(r)),
            index_return_annualised=round(float(moves[labels == r].mean() * TRADING_DAYS), 4),
            index_volatility_annualised=round(float(moves[labels == r].std(ddof=1) * math.sqrt(TRADING_DAYS)), 4),
        )
        for r in REGIMES
    }


def acceptable_market(sim: dict, names: list[str]) -> tuple[bool, str]:
    """The rules a priced market must satisfy (ACCEPTANCE_RULES, repeated in the manifest)."""
    index = sim["index"]
    drawdown, peak, trough = max_drawdown(index)
    if not 0.16 <= drawdown <= 0.28:
        return False, "index drawdown outside 16-28%"
    window = names[peak : trough + 1]
    if window.count("bear") < 0.5 * len(window) or "bear" not in names[max(trough - 10, 0) : trough + 1] or trough > len(names) - 60:
        return False, "largest drawdown is not the bear market, or too late"
    stats = regime_statistics(index, names)
    mean = {r: stats[r]["index_return_annualised"] for r in REGIMES}
    vol = {r: stats[r]["index_volatility_annualised"] for r in REGIMES}
    if not (mean["bull"] >= 0.12 and mean["bear"] <= -0.25 and 0.0 <= mean["calm"] < mean["bull"] and mean["high_volatility"] < mean["bull"]):
        return False, "index returns by regime do not match the labels"
    if not vol["calm"] < vol["bull"] < vol["bear"] < vol["high_volatility"]:
        return False, "index volatility by regime does not match the labels"
    if not 1.00 <= index[-1] / index[0] <= 1.70 or sim["close"].min() < 1.5:
        return False, "implausible index level or share price"
    return True, "accepted"


def find_market(universe: pd.DataFrame, params: pd.DataFrame, shares_m: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    """Draw regime paths, then markets on each acceptable path, until one passes every rule.

    Deterministic: paths and draws are tried in a fixed order, each from its own seeded stream.
    """
    days, n, anchor = len(dates), len(universe), dates.get_loc(ANCHOR_DATE)
    fx_shocks = fixed_shocks(days)
    draw_path, path_rng = regime_sampler(days), stream("market")
    rejected: dict[str, int] = defaultdict(int)
    paths_tried = 0
    for path_number in range(2_000_000):
        path = draw_path(path_rng)
        if not acceptable_path(path, days, anchor):
            continue
        paths_tried += 1
        names = [REGIMES[state] for state, length in path for _ in range(length)]
        for draw_number in range(SHOCK_DRAWS_PER_PATH):
            draw = draw_returns(universe, params, shares_m, names, anchor, stream("market", path_number, draw_number))
            if abs(draw["average_shift"]) > 0.05 or abs(draw["index_shift"]) > 0.05:
                rejected["final year incompatible with the universe's returns"] += 1
                continue
            correlation = np.corrcoef(draw["returns"][1:], rowvar=False)
            if not 0.24 <= (correlation.sum() - n) / (n * (n - 1)) <= 0.36:
                rejected["average correlation outside 0.24-0.36"] += 1
                continue
            sim = price_market(universe, shares_m, draw, fx_shocks)
            ok, reason = acceptable_market(sim, names)
            if ok:
                sim.update(draw, regime=names, anchor=anchor, path=path_number, draw=draw_number)
                sim.update(paths_tried=paths_tried, rejected=dict(sorted(rejected.items())))
                return sim
            rejected[reason] += 1
    raise RuntimeError(f"no acceptable market found: {dict(rejected)}")


def simulate_volume(universe: pd.DataFrame, params: pd.DataFrame, shares_m: np.ndarray, sim: dict) -> np.ndarray:
    """Daily share volume: a fixed share of the float, more when the price is low, more on large moves."""
    rng = stream("volume")
    close = sim["close"]
    days, n = close.shape
    returns = np.zeros_like(close)
    returns[1:] = np.diff(np.log(close), axis=0)
    typical_move = returns[1:].std(axis=0, ddof=1)
    surprise = 1.0 + 0.35 * np.minimum(np.abs(returns) / typical_move, 8.0) ** 1.3
    price_effect = (close / close.mean(axis=0)) ** -0.8
    regime_scale = np.array([REGIME_MODEL[r]["volume_scale"] for r in sim["regime"]])

    def persistent(shocks: np.ndarray, memory: float) -> np.ndarray:
        out = np.empty_like(shocks)
        out[0] = shocks[0]
        for t in range(1, len(shocks)):
            out[t] = memory * out[t - 1] + shocks[t]
        return out

    market_wide = np.exp(persistent(0.10 * rng.standard_normal(days), 0.50))
    own = np.exp(persistent(0.30 * rng.standard_normal((days, n)), 0.55))
    base = shares_m * 1e6 * params["turnover"].to_numpy()
    volume = base * price_effect * surprise / 1.27 * regime_scale[:, None] * market_wide[:, None] * own
    return np.maximum(np.rint(volume), 100).astype(np.int64)


# --------------------------------------------------------------------------------------
# Securities and fundamentals
# --------------------------------------------------------------------------------------


def build_securities(universe: pd.DataFrame, params: pd.DataFrame) -> pd.DataFrame:
    rng = stream("securities")
    first_year = {"HLD": 2021, "ELB": 2018, "HXR": 2015, "VRC": 2017}
    listed = []
    for u in universe.itertuples():
        year = first_year.get(u.ticker, int(rng.integers(1986, 2020)))
        days_in_year = pd.bdate_range(f"{year}-01-01", f"{year}-12-31")
        listed.append(days_in_year[int(rng.integers(len(days_in_year)))].strftime("%Y-%m-%d"))
    return pd.DataFrame(
        dict(
            ticker=universe["ticker"],
            name=universe["name"],
            sector=universe["sector"],
            currency=universe["currency"],
            listed=listed,
            beta=params["beta"],
        )
    )


def build_fundamentals(universe: pd.DataFrame) -> pd.DataFrame:
    """Five annual statements per company. FY2025 ties to the universe; earlier years roll backwards.

    The income statement is structural in every year:
        EBITDA - D&A - impairment - interest = pre-tax income;  net income = pre-tax income x (1 - tax rate) when positive.
    The balance sheet: total assets = equity + debt + other liabilities, and
        equity[t-1] = equity[t] - net income[t] + dividends[t] + net buy-backs[t].
    """
    rng = stream("fundamentals")
    rows = []
    for u in universe.itertuples():
        sector = SECTOR_FUNDAMENTALS[u.sector]
        story = LOSS_STORIES.get(u.ticker)
        financial = u.sector == "Financials"

        # FY2025 anchors, straight from the snapshot.
        shares = {2025: round(u.market_cap_m / u.price, 4)}
        income = {2025: round(u.eps * shares[2025], 2)}
        equity = {2025: round(income[2025] / u.roe, 2)}
        dps = {2025: round(u.dividend_yield * u.price, 4)}
        leverage = {2025: u.debt_to_equity}

        # Company constants.
        tax = float(rng.uniform(0.05, 0.15) if u.sector == "Real Estate" else rng.uniform(0.21, 0.28))
        interest_rate = float((0.010 if financial else rng.uniform(0.040, 0.060)) + (0.010 if u.currency == "ZAR" and not financial else 0.0))
        da_rate = sector["da"] * math.exp(0.15 * rng.normal())
        capex_multiple = sector["capex"] * math.exp(0.10 * rng.normal())
        other_rate = sector["other"] * math.exp(0.15 * rng.normal())
        other_multiple = float(rng.uniform(*FINANCIAL_LIABILITIES[u.ticker])) if financial else 0.0
        nwc_rate = sector["nwc"] * math.exp(0.20 * rng.normal())
        own_growth = 0.025 * rng.normal()
        cash_conversion = float(rng.uniform(0.75, 1.10))  # financials only
        quality = (abs(u.roe) / sector["roe"]) ** 0.25
        ebitda_margin = sector["ebitda"] * quality * math.exp(0.10 * float(np.clip(rng.normal(), -2.0, 2.0)))
        ebitda_margin = max(ebitda_margin, da_rate + 0.04)

        # Revenue growth, year on year.
        growth = {}
        for i, year in enumerate(FISCAL_YEARS):
            noise = 0.03 * rng.normal()
            if story:
                growth[year] = story["growth"][i] + 0.3 * noise
            else:
                cycle = sector["cyc"] * MACRO_CYCLE[year] + sector["commodity"] * (COMMODITY_CYCLE[year] - COMMODITY_CYCLE[year - 1])
                growth[year] = sector["growth"] + own_growth + cycle + noise

        # FY2025 revenue: from price to sales for the loss-makers, otherwise the revenue at which the
        # company's EBITDA margin pays its depreciation, interest and tax and leaves the reported profit.
        if story:
            revenue = {2025: u.market_cap_m / story["ps"]}
        else:
            pre_tax = income[2025] / (1.0 - tax)
            revenue = {2025: (pre_tax + interest_rate * leverage[2025] * equity[2025]) / (ebitda_margin - da_rate)}
        for year in reversed(FISCAL_YEARS):
            revenue[year - 1] = revenue[year] / (1.0 + growth[year])

        # Roll equity, shares, debt, profit and dividends backwards one year at a time. Net buy-backs absorb the
        # difference between retained earnings and the growth the business needs, within limits, and change the share count.
        wander = 0.0
        for year in reversed(FISCAL_YEARS[1:]):
            previous = year - 1
            dividends = dps[year] * shares[year]
            cap = u.market_cap_m * equity[year] / equity[2025]  # market value proxy at a constant price to book
            wanted = equity[year] / (1.0 + float(np.clip(growth[year] + 0.015 * rng.normal(), -0.03, 0.20)))
            without = equity[year] - income[year] + dividends
            buyback = float(np.clip(wanted - without, (-0.12 if story and story["issuer"] else -0.03) * cap, 0.06 * cap))
            equity[previous] = without + buyback
            shares[previous] = round(shares[year] / (1.0 - buyback / cap), 4)
            leverage[previous] = leverage[year] * math.exp(0.08 * rng.normal()) * (0.93 if story else 1.0)
            if story:
                income[previous] = story["margin"][FISCAL_YEARS.index(previous)] * math.exp(0.05 * rng.normal()) * revenue[previous]
            else:
                wander += (0.03 if financial else 0.04) * rng.normal()
                boom = 1.0 + 1.1 * sector["commodity"] * (COMMODITY_CYCLE[previous] - COMMODITY_CYCLE[2025])
                interest = interest_rate * leverage[previous] * equity[previous]
                margin = max(ebitda_margin * boom * math.exp(wander), da_rate + interest / revenue[previous] + 0.01)
                income[previous] = ((margin - da_rate) * revenue[previous] - interest) * (1.0 - tax)
            earnings_per_share = income[previous] / shares[previous]
            if story:
                dps[previous] = round(max(0.0, story["payout"] * earnings_per_share), 4)
            elif dps[2025] > 0:
                # Dividends are sticky: they shrink backwards at the pace of growth, unless earnings could not have covered them.
                payout_growth = float(np.clip(growth[year] + 0.02 * rng.normal(), 0.0, 0.12))
                covered = float(rng.uniform(0.90, 1.15)) * earnings_per_share
                dps[previous] = round(max(0.0, min(dps[year] / (1.0 + payout_growth), covered)), 4)
            else:
                dps[previous] = 0.0

        for year in FISCAL_YEARS:
            debt = leverage[year] * equity[year]
            other = other_multiple * equity[year] if financial else other_rate * revenue[year] * math.exp(0.05 * rng.normal())
            da = da_rate * revenue[year]
            impairment = story["impairment"] * -income[year] if story and year == 2025 else 0.0
            pre_tax = income[year] / (1.0 - tax) if income[year] > 0 else income[year]
            ebitda = pre_tax + impairment + interest_rate * debt + da
            capex = da * capex_multiple * (1.0 + 1.5 * max(growth[year], -0.10)) * math.exp(0.10 * rng.normal())
            working_capital = nwc_rate * (revenue[year] - revenue[year - 1])
            if financial:
                free_cash_flow = income[year] * cash_conversion * math.exp(0.08 * rng.normal())
            else:
                free_cash_flow = income[year] + da + impairment - capex - working_capital
            equity_m = round(equity[year], 2)
            debt_m = round(debt, 2)
            rows.append(
                dict(
                    ticker=u.ticker,
                    fiscal_year=year,
                    revenue_m=round(revenue[year], 2),
                    ebitda_m=round(ebitda, 2),
                    net_income_m=round(income[year], 2),
                    total_assets_m=round(equity_m + debt_m + round(other, 2), 2),
                    total_equity_m=equity_m,
                    total_debt_m=debt_m,
                    free_cash_flow_m=round(free_cash_flow, 2),
                    shares_m=shares[year],
                    dividend_per_share=dps[year],
                )
            )
    return pd.DataFrame(rows)


def check_fundamentals(fundamentals: pd.DataFrame, universe: pd.DataFrame) -> dict:
    """Assert the internal logic of the statements and the FY2025 tie to the universe."""
    f = fundamentals
    assert len(f) == 60 * len(FISCAL_YEARS) and not f.duplicated(["ticker", "fiscal_year"]).any()
    assert (f["revenue_m"] > 0).all() and (f["total_equity_m"] > 0).all() and (f["total_debt_m"] >= 0).all()
    assert (f["shares_m"] > 0).all() and (f["dividend_per_share"] >= 0).all()
    assert (f["total_assets_m"] > f["total_equity_m"] + f["total_debt_m"]).all(), "assets must exceed equity plus debt"
    assert (f["ebitda_m"] >= f["net_income_m"]).all(), "EBITDA below net income"
    margin = f["net_income_m"] / f["revenue_m"]
    roe = f["net_income_m"] / f["total_equity_m"]
    assert margin.between(-0.75, 0.62).all() and roe.between(-0.60, 0.80).all(), (margin.describe(), roe.describe())
    last = f[f["fiscal_year"] == 2025].set_index("ticker").loc[universe["ticker"]]
    u = universe.set_index("ticker")
    eps = (last["net_income_m"] / last["shares_m"]).round(2)
    result = dict(
        eps=int((eps == u["eps"]).sum()),
        roe=int(((last["net_income_m"] / last["total_equity_m"]).round(4) == u["roe"]).sum()),
        debt_to_equity=int(((last["total_debt_m"] / last["total_equity_m"]).round(2) == u["debt_to_equity"]).sum()),
        market_cap=int(((u["price"] * last["shares_m"]).round(1) == u["market_cap_m"]).sum()),
        dividend_yield=int(((last["dividend_per_share"] / u["price"]).round(4) == u["dividend_yield"]).sum()),
        price_to_book_max_error=round(float(((u["price"] * last["shares_m"] / last["total_equity_m"]) / u["pb"] - 1.0).abs().max()), 4),
    )
    for key in ["eps", "roe", "debt_to_equity", "market_cap", "dividend_yield"]:
        assert result[key] == 60, (key, result[key])
    assert result["price_to_book_max_error"] < 0.03
    losers = set(universe.loc[universe["eps"] < 0, "ticker"])
    assert set(last.index[last["net_income_m"] < 0]) == losers
    return result


# --------------------------------------------------------------------------------------
# Clients, accounts and transactions
# --------------------------------------------------------------------------------------


def build_clients_and_accounts(dates: pd.DatetimeIndex, fx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """The client and account tables, plus the private settings the transaction simulator needs."""
    rng = stream("clients")
    first_day = dates[0]
    drafts = []
    for name, segment, base, risk, year, accounts in CLIENTS:
        if year == 2023:
            window = pd.bdate_range("2023-01-09", "2023-09-29")
        elif year == 2026:
            window = pd.bdate_range("2026-01-12", "2026-05-29")
        else:
            window = pd.bdate_range(f"{year}-01-08", f"{year}-12-15")
        onboarded = window[int(rng.integers(len(window)))]
        if name in HEAD_OF_ADVISORY_CLIENTS:
            adviser = HEAD_OF_ADVISORY
        else:
            team = ADVISERS_BY_CURRENCY[base]
            adviser = team[int(rng.integers(len(team)))]
        drafts.append(
            dict(
                name=name, segment=segment, base_currency=base, risk_profile=risk,
                onboarded=onboarded, adviser=adviser, accounts=accounts,
            )
        )
    drafts.sort(key=lambda c: (c["onboarded"], c["name"]))  # client ids follow the order of onboarding

    clients, accounts, settings = [], [], []
    for number, draft in enumerate(drafts, start=1):
        client_id = f"C{number:03d}"
        clients.append(
            dict(
                client_id=client_id,
                name=draft["name"],
                segment=draft["segment"],
                base_currency=draft["base_currency"],
                risk_profile=draft["risk_profile"],
                onboarded=draft["onboarded"].strftime("%Y-%m-%d"),
                adviser=draft["adviser"],
            )
        )
        existing = draft["onboarded"] < first_day
        for position, (account_type, currency) in enumerate(draft["accounts"]):
            if existing and (position == 0 or rng.random() < 0.7):
                # Accounts that existed before the data begins arrive at the current custodian in November 2023.
                opened = int(rng.integers(0, 10))
            else:
                delay = int(rng.integers(1, 12)) if position == 0 else int(rng.integers(40, 300))
                earliest = max(dates.searchsorted(draft["onboarded"]), 0) + delay
                opened = int(min(earliest, len(dates) - 45))
            if draft["segment"] == "UHNW":
                size = float(np.clip(8.0e6 * math.exp(0.55 * rng.normal()), 3.0e6, 28.0e6))
            else:
                size = float(np.clip(1.6e6 * math.exp(0.60 * rng.normal()), 0.35e6, 6.0e6))
            rate = 1.0 if currency == "USD" else float(fx.loc[(dates[opened].strftime("%Y-%m-%d"), currency), "usd_per_unit"])
            deposit = FIXED_OPENING_DEPOSITS.get((draft["name"], position), nice_amount(size / rate))
            settings.append(
                dict(
                    client_id=client_id,
                    client_name=draft["name"],
                    segment=draft["segment"],
                    risk_profile=draft["risk_profile"],
                    account_type=account_type,
                    currency=currency,
                    opened=opened,
                    deposit=deposit,
                )
            )
    settings.sort(key=lambda a: (a["opened"], a["client_id"], a["currency"], a["account_type"]))  # account ids follow opening order
    for number, account in enumerate(settings, start=1):
        account["account_id"] = f"ACC{number:04d}"
        account["number"] = number
        accounts.append(
            dict(
                account_id=account["account_id"],
                client_id=account["client_id"],
                account_type=account["account_type"],
                currency=account["currency"],
                opened=dates[account["opened"]].strftime("%Y-%m-%d"),
            )
        )
    return pd.DataFrame(clients), pd.DataFrame(accounts), settings


class Book:
    """One account's cash (integer cents) and positions (whole shares), with its transaction rows."""

    def __init__(self, price_cents: np.ndarray, column: dict[str, int]):
        self.price_cents = price_cents
        self.column = column
        self.cash = 0
        self.quantity: dict[str, int] = {}
        self.rows: list[tuple] = []  # (day, type, ticker, quantity, unit price text, amount in cents)

    def price(self, day: int, ticker: str) -> int:
        return int(self.price_cents[day, self.column[ticker]])

    def value(self, day: int) -> int:
        return self.cash + sum(q * self.price(day, t) for t, q in self.quantity.items())

    def weight(self, day: int, ticker: str, total: int) -> float:
        return self.quantity.get(ticker, 0) * self.price(day, ticker) / total

    def _post(self, day: int, kind: str, ticker: str | None, quantity: int | None, unit: str | None, amount: int) -> None:
        self.cash += amount
        assert self.cash >= 0, "cash would go negative"
        self.rows.append((day, kind, ticker, quantity, unit, amount))

    def deposit(self, day: int, amount: int) -> None:
        self._post(day, "DEPOSIT", None, None, None, amount)

    def withdraw(self, day: int, amount: int) -> None:
        self._post(day, "WITHDRAWAL", None, None, None, -amount)

    def fee(self, day: int, amount: int) -> None:
        self._post(day, "FEE", None, None, None, -amount)

    def buy(self, day: int, ticker: str, quantity: int) -> None:
        price = self.price(day, ticker)
        self.quantity[ticker] = self.quantity.get(ticker, 0) + quantity
        self._post(day, "BUY", ticker, quantity, cents_text(price), -quantity * price)

    def sell(self, day: int, ticker: str, quantity: int) -> None:
        price = self.price(day, ticker)
        assert 0 < quantity <= self.quantity[ticker]
        self.quantity[ticker] -= quantity
        if self.quantity[ticker] == 0:
            del self.quantity[ticker]
        self._post(day, "SELL", ticker, quantity, cents_text(price), quantity * price)

    def dividend(self, day: int, ticker: str, per_share_e4: int) -> None:
        quantity = self.quantity[ticker]
        amount = (quantity * per_share_e4 + 50) // 100  # cents, half up
        if amount > 0:
            self._post(day, "DIVIDEND", ticker, quantity, f"{per_share_e4 // 10000}.{per_share_e4 % 10000:04d}", amount)


def quarter_fee(value_cents: int, bps: int, days_active: int, days_in_quarter: int) -> int:
    """A quarter of the annual fee on the account's value, pro rata for a first part-quarter, in cents (half up)."""
    days = min(days_active, days_in_quarter)
    denominator = 4 * 10_000 * days_in_quarter
    return (value_cents * bps * days + denominator // 2) // denominator


def simulate_account(account: dict, context: dict) -> Book:
    """Every event in one account's life, in date order. Returns its book with the rows it generated."""
    rng = stream("accounts", account["number"])
    dates, securities = context["dates"], context["securities"]
    last = len(dates) - 1
    book = Book(context["price_cents"], context["column"])
    profile = RISK_PROFILES[account["risk_profile"]]
    style = REVIEW_STYLE[account["account_type"]]
    opened = account["opened"]
    opening = account["deposit"] * 100

    # What this account may hold, and how much it likes each name.
    eligible = securities[securities["currency"] == account["currency"]]
    tickers = list(eligible["ticker"])
    preference = {}
    for s in eligible.itertuples():
        weight = profile["tilt"][s.sector] * s.cap_usd**0.25
        if s.loss_maker and account["risk_profile"] == "conservative":
            weight *= 0.4
        preference[s.ticker] = weight

    def pick(candidates: list[str]) -> str:
        weights = np.array([preference[t] for t in candidates])
        return candidates[int(rng.choice(len(candidates), p=weights / weights.sum()))]

    count = int(rng.integers(7, 14)) if account["currency"] == "USD" else int(rng.integers(5, 10))
    chosen: list[str] = []
    while len(chosen) < count:
        chosen.append(pick([t for t in tickers if t not in chosen]))
    cash_target = profile["cash"] * float(rng.uniform(0.8, 1.3))
    raw = np.minimum(rng.dirichlet(np.full(count, 6.0)), 0.28)
    target = dict(zip(chosen, (raw / raw.sum() * (1.0 - cash_target)).tolist()))

    # The calendar of events: (order within the day, kind, detail).
    events: dict[int, list[tuple]] = defaultdict(list)
    events[opened].append((1, "deposit", opening))
    for ticker in [chosen[i] for i in rng.permutation(count)]:
        events[min(opened + int(rng.integers(1, 7)), last)].append((2, "build", ticker))

    years = (last - opened) / 261.0
    income_bias = account["account_type"] == "trust" or account["risk_profile"] == "conservative"
    draw = rng.random()
    flow = "income" if draw < (0.55 if income_bias else 0.15) else ("saving" if draw < (0.65 if income_bias else 0.50) else "none")
    month_starts = context["month_starts"]
    after_opening = [(y, m) for (y, m) in sorted(month_starts) if month_starts[(y, m)] > opened + 15]
    offset = int(rng.integers(1, 9))
    if flow == "income":
        monthly = rng.random() < 0.25
        amount = nice_amount(account["deposit"] * float(rng.uniform(0.030, 0.050)) / (12 if monthly else 4)) * 100
        phase = int(rng.integers(3))
        for y, m in after_opening:
            if monthly or m % 3 == phase:
                events[min(month_starts[(y, m)] + offset, last)].append((5, "withdraw", amount))
    elif flow == "saving":
        amount = nice_amount(account["deposit"] * float(rng.uniform(0.010, 0.030))) * 100
        phase = int(rng.integers(3))
        for y, m in after_opening:
            if m % 3 == phase:
                day = min(month_starts[(y, m)] + offset, last)
                events[day].append((1, "deposit", amount))
                events[min(day + int(rng.integers(1, 5)), last)].append((3, "review", None))
    if last - opened > 60:
        for _ in range(int(rng.poisson(0.45 * years))):
            day = int(rng.integers(opened + 30, last + 1))
            events[day].append((1, "deposit", nice_amount(account["deposit"] * float(rng.uniform(0.03, 0.15))) * 100))
            events[min(day + int(rng.integers(1, 5)), last)].append((3, "review", None))
        for _ in range(int(rng.poisson(0.50 * years))):
            day = int(rng.integers(opened + 30, last + 1))
            amount = nice_amount(account["deposit"] * float(rng.uniform(0.02, 0.08))) * 100
            events[day].append((5, "withdraw", amount))
    if last - opened > 20:
        for _ in range(int(rng.poisson(style["reviews"] * float(rng.uniform(0.75, 1.25)) * years))):
            events[int(rng.integers(opened + 12, last + 1))].append((3, "review", None))
    for day, quarter_start, quarter_days in context["fee_days"]:
        if day > opened:
            events[day].append((9, "fee", (quarter_start, quarter_days)))

    def raise_cash(day: int, needed: int) -> None:
        """Sell the most overweight positions until at least ``needed`` cents are in cash."""
        total = book.value(day)
        while book.cash < needed and book.quantity:
            ticker = max(sorted(book.quantity), key=lambda t: book.weight(day, t, total) - target.get(t, 0.0))
            price = book.price(day, ticker)
            shares = -(-(needed - book.cash) // price)
            for size in (1_000, 100, 10):  # round up to a dealing size where the holding allows
                if shares >= 2 * size:
                    shares = -(-shares // size) * size
                    break
            book.sell(day, ticker, min(shares, book.quantity[ticker]))

    def review(day: int) -> None:
        total = book.value(day)
        smallest = int(0.004 * total)
        # Replace a holding outright.
        if len(book.quantity) >= 4 and rng.random() < style["switch"]:
            held = sorted(book.quantity)
            leaving = held[int(rng.integers(len(held)))]
            candidates = [t for t in tickers if t not in book.quantity and t not in target]
            if candidates:
                arriving = pick(candidates)
                target[arriving] = target.pop(leaving, 0.08)
                book.sell(day, leaving, book.quantity[leaving])
                price = book.price(day, arriving)
                shares = min(round_lot(int(target[arriving] * total) // price), book.cash // price)
                if shares > 0:
                    book.buy(day, arriving, shares)
        # Trim what has grown beyond its target.
        for ticker in sorted(book.quantity):
            price = book.price(day, ticker)
            excess = book.weight(day, ticker, total) - target.get(ticker, 0.0)
            if excess > max(0.012, 0.15 * target.get(ticker, 0.0)) and rng.random() < 0.85:
                shares = min(round_lot(int(excess * total) // price), book.quantity[ticker])
                if shares * price >= smallest:
                    book.sell(day, ticker, shares)
        # Put spare cash into what has fallen behind.
        spare = book.cash - int(cash_target * total)
        gaps = sorted(((target[t] - book.weight(day, t, total), t) for t in sorted(target)), reverse=True)
        for gap, ticker in gaps[:3]:
            if gap < 0.008 or spare < smallest:
                break
            price = book.price(day, ticker)
            shares = round_lot(min(spare, int(gap * total)) // price)
            if shares * price >= smallest:
                book.buy(day, ticker, shares)
                spare -= shares * price

    dividend_days = context["dividend_days"]
    for day in sorted(set(events) | {d for d in dividend_days if d > opened}):
        for ticker, per_share in dividend_days.get(day, []):  # holdings at the previous close
            if ticker in book.quantity:
                book.dividend(day, ticker, per_share)
        reviewed = False
        for _, kind, detail in sorted(events.get(day, []), key=lambda e: e[0]):
            if kind == "review":
                if reviewed:
                    continue  # one review a day is enough
                reviewed = True
            if kind == "deposit":
                book.deposit(day, detail)
            elif kind == "build":
                price = book.price(day, detail)
                shares = min(round_lot(int(target[detail] * opening) // price), book.cash // price)
                if shares > 0:
                    book.buy(day, detail, shares)
            elif kind == "review":
                review(day)
            elif kind == "withdraw":
                if book.cash < detail:
                    raise_cash(day, detail + int(0.01 * book.value(day)))
                if book.cash >= detail:
                    book.withdraw(day, detail)
            elif kind == "fee":
                quarter_start, quarter_days = detail
                active = (dates[day] - max(dates[opened], quarter_start)).days + 1
                amount = quarter_fee(book.value(day), FEE_BPS[account["segment"]][account["account_type"]], active, quarter_days)
                if book.cash < amount:
                    raise_cash(day, amount + int(0.01 * book.value(day)))
                book.fee(day, amount)
    return book


def build_transactions(settings: list[dict], context: dict) -> tuple[pd.DataFrame, dict[str, Book]]:
    """All accounts, merged in date order. Transaction ids are assigned in that order."""
    dates = context["dates"]
    merged, books = [], {}
    for account in settings:
        book = simulate_account(account, context)
        books[account["account_id"]] = book
        for sequence, (day, kind, ticker, quantity, unit, amount) in enumerate(book.rows):
            merged.append((day, account["number"], sequence, account["account_id"], kind, ticker, quantity, unit, amount, account["currency"]))
    merged.sort(key=lambda r: r[:3])
    rows = []
    for number, (day, _, _, account_id, kind, ticker, quantity, unit, amount, currency) in enumerate(merged, start=1):
        rows.append(
            dict(
                transaction_id=f"T{number:06d}",
                account_id=account_id,
                date=dates[day].strftime("%Y-%m-%d"),
                type=kind,
                ticker=ticker or "",
                quantity="" if quantity is None else str(quantity),
                price=unit or "",
                amount=cents_text(amount),
                currency=currency,
            )
        )
    return pd.DataFrame(rows), books


def replay_holdings(transactions: pd.DataFrame, last_close: dict[str, float]) -> pd.DataFrame:
    """Positions and average cost from the transaction table alone.

    Average cost is the weighted average of purchase prices; a sale leaves it unchanged;
    it starts afresh when a position is closed and later reopened.
    """
    quantity: dict[tuple[str, str], int] = {}
    cost: dict[tuple[str, str], float] = {}
    trades = transactions[transactions["type"].isin(["BUY", "SELL"])]
    for row in trades.itertuples():
        key = (row.account_id, row.ticker)
        held = quantity.get(key, 0)
        size = int(row.quantity)
        if row.type == "BUY":
            cost[key] = (cost.get(key, 0.0) * held + size * float(row.price)) / (held + size)
            quantity[key] = held + size
        else:
            assert size <= held, "sold more than held"
            quantity[key] = held - size
            if quantity[key] == 0:
                del quantity[key], cost[key]
    rows = []
    for account_id, ticker in sorted(quantity):
        held = quantity[(account_id, ticker)]
        rows.append(
            dict(
                account_id=account_id,
                ticker=ticker,
                quantity=held,
                average_cost=f"{cost[(account_id, ticker)]:.4f}",
                market_value=cents_text(held * int(round(last_close[ticker] * 100))),
            )
        )
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# Exports with planted defects
# --------------------------------------------------------------------------------------


def export_custodian_positions(holdings: pd.DataFrame, securities: pd.DataFrame, last_close: dict[str, float]) -> tuple[str, dict]:
    """The holdings as the custodian sends them on the morning of 2026-10-31."""
    rng = stream("exports", 1)
    info = securities.set_index("ticker")
    clean = []
    for h in holdings.itertuples():
        clean.append(
            [
                h.account_id,
                h.ticker,
                info.loc[h.ticker, "name"],
                info.loc[h.ticker, "currency"],
                f"{int(h.quantity):,}",
                h.average_cost,
                f"{last_close[h.ticker]:.2f}",
                h.market_value,
                "30/10/2026",
            ]
        )
    picks = [int(i) for i in rng.permutation(len(clean))[:13]]
    messy, missing, repeated = sorted(picks[:6]), sorted(picks[6:10]), sorted(picks[10:13])
    styles = [
        lambda t: t.lower(),
        lambda t: " " + t,
        lambda t: t + " ",
        lambda t: t.capitalize(),
        lambda t: "  " + t.lower() + " ",
        lambda t: " " + t.capitalize(),
    ]
    damaged = [list(row) for row in clean]
    for style, i in zip(styles, messy):
        damaged[i][1] = style(clean[i][1])
    for i in missing:
        damaged[i][6] = "n/a"
        damaged[i][7] = "n/a"
    # Each repeated row appears a second time further down: one directly below, two some rows later.
    gaps = [1, int(rng.integers(6, 40)), int(rng.integers(6, 40))]
    order = [("row", i) for i in range(len(clean))]
    for i, gap in sorted(zip(repeated, gaps), reverse=True):
        order.insert(min(i + gap, len(order)), ("copy", i))
    lines = [
        "Vale & Harrow Private Wealth - custodian position statement",
        "Positions as at close of business 30/10/2026; report generated 31/10/2026 06:15",
    ]
    header = ["Account", "Ticker", "Security Name", "Currency", "Quantity", "Average Cost", "Price", "Market Value", "Price Date"]
    body = [damaged[i] for _, i in order]
    total = ["TOTAL", "", "", "", f"{int(holdings['quantity'].sum()):,}", "", "", "", ""]
    text = "\n".join(lines) + "\n" + csv_text(header, body + [total])
    line_of = {entry: number for number, entry in enumerate(order, start=4)}  # two preamble lines, then the header
    defects = dict(
        file="exports/custodian_positions_2026-10-31.csv",
        line_numbering="1-based lines of the file as written",
        preamble_lines=[1, 2],
        header_line=3,
        first_data_line=4,
        total_line=len(order) + 4,
        total_row="Last line. Quantity is the control total over the clean positions (duplicates not counted); no other column is totalled because the currencies are mixed.",
        total_quantity=int(holdings["quantity"].sum()),
        clean_positions=len(clean),
        quantity_format="Text with thousands separators (quoted when it contains a comma). Applies to every row.",
        date_format="Price Date is DD/MM/YYYY on every row; the correct ISO value is 2026-10-30.",
        messy_tickers=[dict(line=line_of[("row", i)], account=clean[i][0], as_written=damaged[i][1], correct=clean[i][1]) for i in messy],
        missing_prices=[
            dict(
                line=line_of[("row", i)], account=clean[i][0], ticker=clean[i][1], as_written="n/a",
                correct_price=float(clean[i][6]), correct_market_value=float(clean[i][7]),
            )
            for i in missing
        ],
        missing_prices_note="Price is 'n/a' on these four rows; Market Value is 'n/a' too, because it cannot be computed without a price.",
        duplicate_rows=[
            dict(line=line_of[("copy", i)], duplicate_of_line=line_of[("row", i)], account=clean[i][0], ticker=clean[i][1])
            for i in repeated
        ],
    )
    return text, defects


def export_price_feed(prices: pd.DataFrame, dates: pd.DatetimeIndex) -> tuple[str, dict]:
    """A vendor's price feed for twelve tickers over the last 250 business days, with gaps and errors."""
    rng = stream("exports", 2)
    window = [d.strftime("%Y-%m-%d") for d in dates[-FEED_DAYS:]]
    feed = prices[prices["ticker"].isin(FEED_TICKERS) & prices["date"].isin(window)]
    close = {(r.date, r.ticker): float(r.close) for r in feed.itertuples()}
    volume = {(r.date, r.ticker): int(r.volume) for r in feed.itertuples()}
    written_close = {key: f"{value:.2f}" for key, value in close.items()}
    written_volume = dict(volume)
    used: set[tuple[str, str]] = set()

    # One unadjusted 2-for-1 split: before the split date the feed still shows the old, undivided share.
    split = FEED_SPLIT
    assert split["date"] in window and window.index(split["date"]) > 60
    before = [d for d in window if d < split["date"]]
    for d in before:
        written_close[(d, split["ticker"])] = f"{close[(d, split['ticker'])] * split['ratio']:.2f}"
        written_volume[(d, split["ticker"])] = int(round(volume[(d, split["ticker"])] / split["ratio"]))
    used.update((d, split["ticker"]) for d in window)

    # One stale run: the close of the first day is repeated on the five that follow.
    start = int(rng.integers(40, FEED_DAYS - 40))
    stale_days = window[start : start + 6]
    for d in stale_days[1:]:
        written_close[(d, FEED_STALE_TICKER)] = written_close[(stale_days[0], FEED_STALE_TICKER)]
    used.update((d, FEED_STALE_TICKER) for d in window)

    def free_cells(count: int, tickers: list[str], margin: int) -> list[tuple[str, str]]:
        """Distinct (date, ticker) cells away from every other defect and from each other."""
        cells = []
        while len(cells) < count:
            ticker = tickers[int(rng.integers(len(tickers)))]
            position = int(rng.integers(margin, FEED_DAYS - margin))
            nearby = {(window[p], ticker) for p in range(position - 2, position + 3)}
            if not nearby & used:
                used.update(nearby)
                cells.append((window[position], ticker))
        return sorted(cells)

    # Low-priced shares do close unchanged for a few days running; record the longest such run so a rule can be set above it.
    natural = dict(days=1, ticker="")
    for ticker in FEED_TICKERS:
        run = 1
        for previous, current in zip(window, window[1:]):
            run = run + 1 if close[(current, ticker)] == close[(previous, ticker)] else 1
            if run > natural["days"]:
                natural = dict(days=run, ticker=ticker)

    others = [t for t in FEED_TICKERS if t not in (split["ticker"], FEED_STALE_TICKER)]
    outlier_tickers = [others[i] for i in sorted(rng.permutation(len(others))[:3].tolist())]
    outliers = []
    for ticker, factor in zip(outlier_tickers, [10.0, 0.1, 10.0]):
        (cell,) = free_cells(1, [ticker], 10)
        written_close[cell] = f"{close[cell] * factor:.2f}"
        error = "multiplied by 10" if factor > 1 else "divided by 10"
        as_written = float(written_close[cell])
        outliers.append(dict(date=cell[0], ticker=ticker, as_written=as_written, correct=close[cell], error=error))
    missing = free_cells(15, others, 3)
    empty = free_cells(10, others, 3)
    for cell in empty:
        written_close[cell] = ""

    absent = set(missing)
    rows = [[d, t, written_close[(d, t)], written_volume[(d, t)]] for d in window for t in FEED_TICKERS if (d, t) not in absent]
    text = csv_text(["date", "ticker", "close", "volume"], rows)
    defects = dict(
        file="exports/prices_feed_with_gaps.csv",
        tickers=FEED_TICKERS,
        first_date=window[0],
        last_date=window[-1],
        missing_rows=[dict(date=d, ticker=t, correct_close=close[(d, t)], correct_volume=volume[(d, t)]) for d, t in missing],
        empty_close_cells=[dict(date=d, ticker=t, correct_close=close[(d, t)]) for d, t in empty],
        stale_run=dict(
            ticker=FEED_STALE_TICKER,
            dates=stale_days,
            repeated_close=float(written_close[(stale_days[0], FEED_STALE_TICKER)]),
            note="The first date carries its true close; the five that follow repeat it. Volume is unaffected.",
            correct_closes={d: close[(d, FEED_STALE_TICKER)] for d in stale_days},
            longest_run_elsewhere=dict(natural, note="Longest run of identical closes in the clean prices of the feed's tickers over this window (genuine unchanged closes)."),
        ),
        fat_finger_outliers=outliers,
        unadjusted_split=dict(
            ticker=split["ticker"],
            split_date=split["date"],
            ratio="2-for-1",
            affected_dates=dict(first=before[0], last=before[-1], rows=len(before)),
            note="Rows before the split date show the pre-split share: close is twice the adjusted close in prices.csv and volume is half. "
            "From the split date the feed agrees with prices.csv. To adjust: divide earlier closes by 2 and multiply earlier volumes by 2.",
            close_before_split_as_written=float(written_close[(before[-1], split["ticker"])]),
            close_on_split_date=close[(split["date"], split["ticker"])],
            true_return_on_split_date=round(close[(split["date"], split["ticker"])] / close[(before[-1], split["ticker"])] - 1.0, 6),
        ),
    )
    return text, defects


def export_transactions(transactions: pd.DataFrame) -> tuple[str, dict]:
    """One month of transactions as the operations system exports them."""
    rng = stream("exports", 3)
    month = transactions[transactions["date"].str.startswith(EXPORT_MONTH)].reset_index(drop=True)
    count = len(month)
    # Times of day between 08:00:00 and 16:29:59 UTC, so the calendar date never changes; within a day they rise with the transaction id.
    seconds = pd.Series(rng.integers(8 * 3600, 16 * 3600 + 1800, count)).groupby(month["date"]).transform(lambda day: np.sort(day.to_numpy()))
    stamps = [f"{d}T{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}Z" for d, s in zip(month["date"], seconds.tolist())]
    amounts = list(month["amount"])

    fee_rows = [i for i in range(count) if month.loc[i, "type"] == "FEE"]
    flipped = sorted(fee_rows[i] for i in rng.permutation(len(fee_rows))[: len(fee_rows) // 2].tolist())
    for i in flipped:
        amounts[i] = amounts[i].lstrip("-")
    prefixed = sorted(rng.permutation(count)[: count // 4].tolist())
    for i in prefixed:
        amounts[i] = f"{month.loc[i, 'currency']} {float(amounts[i]):,.2f}"
    candidates = [i for i in range(count - 12) if i not in flipped and i not in prefixed and month.loc[i, "type"] != "FEE"]
    repeated = sorted(candidates[i] for i in rng.permutation(len(candidates))[:5].tolist())

    def row(i: int) -> list:
        m = month.loc[i]
        return [m["transaction_id"], m["account_id"], stamps[i], m["type"], m["ticker"], m["quantity"], m["price"], amounts[i], m["currency"]]

    order = [("row", i) for i in range(count)]
    for i in sorted(repeated, reverse=True):
        order.insert(min(i + int(rng.integers(2, 12)), len(order)), ("copy", i))
    header = ["transaction_id", "account_id", "timestamp", "type", "ticker", "quantity", "price", "amount", "currency"]
    text = csv_text(header, [row(i) for _, i in order])
    line_of = {entry: number for number, entry in enumerate(order, start=2)}

    def listed(rows: list[int]) -> list[dict]:
        return [
            dict(
                line=line_of[("row", i)],
                transaction_id=month.loc[i, "transaction_id"],
                as_written=amounts[i],
                correct=float(month.loc[i, "amount"]),
            )
            for i in rows
        ]

    defects = dict(
        file="exports/transactions_export.csv",
        month=EXPORT_MONTH,
        line_numbering="1-based lines of the file as written; line 1 is the header",
        clean_rows=count,
        timestamps="The date column is replaced by 'timestamp': ISO 8601 with a time and a 'Z' suffix (UTC), on every row. "
        "Times fall between 08:00 and 16:30 UTC, so the calendar date is the transaction date; within a day they follow transaction_id order.",
        fee_sign=dict(
            note="FEE amounts should be negative (cash leaves the account). On these rows the fee is written as a positive number.",
            fee_rows=len(fee_rows),
            rows=listed(flipped),
        ),
        duplicated_transaction_ids=[
            dict(transaction_id=month.loc[i, "transaction_id"], line=line_of[("row", i)], duplicate_line=line_of[("copy", i)]) for i in repeated
        ],
        duplicated_note="Each of these five rows appears twice, identical in every column; the second copy sits a few lines below the first.",
        currency_prefixed_amounts=dict(
            note="Amount is written as text with the currency code, a space and thousands separators, for example 'USD -12,500.00' "
            "(the format of the custodian amounts parsed in lesson A1.2). The sign is kept.",
            rows=listed(prefixed),
        ),
    )
    return text, defects


# --------------------------------------------------------------------------------------
# Writing: CSV, Parquet, SQLite, manifest
# --------------------------------------------------------------------------------------

COLUMNS = {
    "securities.csv": {
        "ticker": "Exchange ticker, 3 or 4 capital letters. Primary key.",
        "name": "Company name (fictional).",
        "sector": "One of ten sectors.",
        "currency": "Listing currency: USD, GBP, EUR or ZAR. Prices, dividends and statements are in this currency.",
        "listed": "Date the share was first listed, ISO YYYY-MM-DD. Always before the first price date.",
        "beta": "Loading on the simulated market factor (dimensionless), which drives each stock's local-currency return. index.csv is a USD index, so a regression of local-currency returns on it mixes in currency moves and does not recover this beta: most estimates come out lower, by more than their standard errors. Treat the vendor beta and a regression beta on index.csv as answers to different questions.",
    },
    "prices.csv": {
        "date": "Business day (Mon-Fri, no holidays), ISO YYYY-MM-DD.",
        "ticker": "Security, see securities.csv.",
        "close": "Closing price in the listing currency, 2 decimal places. Split-adjusted; no ex-dividend drop is modelled.",
        "volume": "Shares traded that day (whole number).",
    },
    "regimes.csv": {
        "date": "Business day, ISO YYYY-MM-DD.",
        "regime": "Market regime in force: bull, bear, high_volatility or calm.",
    },
    "index.csv": {
        "date": "Business day, ISO YYYY-MM-DD.",
        "level": "Market-cap-weighted index of the 60 names in USD, 1000 on the first day, 2 decimal places.",
    },
    "fundamentals.csv": {
        "ticker": "Security, see securities.csv.",
        "fiscal_year": "Fiscal year, ending 31 December (2021 to 2025). FY2025 is the year behind the universe snapshot.",
        "revenue_m": "Revenue, millions of the listing currency.",
        "ebitda_m": "Earnings before interest, tax, depreciation and amortisation (and impairments), millions.",
        "net_income_m": "Net income after tax, millions. Negative for a loss.",
        "total_assets_m": "Total assets, millions. Equals equity plus debt plus other liabilities.",
        "total_equity_m": "Shareholders' equity at year end, millions.",
        "total_debt_m": "Interest-bearing debt at year end, millions.",
        "free_cash_flow_m": "Net income plus non-cash charges less capital expenditure and working-capital growth, millions.",
        "shares_m": "Shares in issue at year end, millions.",
        "dividend_per_share": "Dividend declared for the fiscal year, per share, in the listing currency. Paid once, the following year.",
    },
    "fx_rates.csv": {
        "date": "Business day, ISO YYYY-MM-DD.",
        "currency": "EUR, GBP or ZAR. USD is not listed: one US dollar is always 1.",
        "usd_per_unit": "US dollars per one unit of the currency, 6 decimal places.",
    },
    "clients.csv": {
        "client_id": "Client identifier, C001 onwards in order of onboarding. Primary key.",
        "name": "Household, trust or foundation (fictional).",
        "segment": "HNW (high net worth) or UHNW (ultra high net worth).",
        "base_currency": "Currency the client's consolidated reports are stated in.",
        "risk_profile": "conservative, balanced or growth.",
        "onboarded": "Date the client joined the firm, ISO YYYY-MM-DD.",
        "adviser": "Relationship adviser (fictional).",
    },
    "accounts.csv": {
        "account_id": "Account identifier, ACC0001 onwards in order of opening. Primary key.",
        "client_id": "Owner, see clients.csv.",
        "account_type": "discretionary, advisory or trust.",
        "currency": "The account's single currency. It holds cash in it and only securities listed in it.",
        "opened": "Date the account opened at the current custodian (the date of its first deposit), ISO YYYY-MM-DD.",
    },
    "transactions.csv": {
        "transaction_id": "Identifier, T000001 onwards in chronological order. Primary key.",
        "account_id": "Account, see accounts.csv.",
        "date": "Business day, ISO YYYY-MM-DD.",
        "type": "DEPOSIT, WITHDRAWAL, BUY, SELL, DIVIDEND or FEE.",
        "ticker": "Security for BUY, SELL and DIVIDEND; empty otherwise.",
        "quantity": "Shares bought or sold, or shares held at the previous close for a DIVIDEND; empty otherwise.",
        "price": "Close on that date for BUY and SELL (2 dp); dividend per share for DIVIDEND (4 dp); empty otherwise.",
        "amount": "Cash movement in the account currency, signed from the account's point of view: positive adds cash.",
        "currency": "Account currency, which is also the security's currency.",
    },
    "holdings.csv": {
        "account_id": "Account, see accounts.csv.",
        "ticker": "Security held.",
        "quantity": "Shares held at the close of 2026-10-30 (whole number, always positive).",
        "average_cost": "Weighted average purchase price of the shares held, listing currency, 4 decimal places.",
        "market_value": "quantity x close on 2026-10-30, listing currency, 2 decimal places.",
    },
}
COLUMNS["prices.parquet"] = dict(COLUMNS["prices.csv"], date="Business day as a date32 value.")
COLUMNS["transactions.parquet"] = dict(
    COLUMNS["transactions.csv"],
    date="Business day as a date32 value.",
    ticker="Security for BUY, SELL and DIVIDEND; null otherwise.",
    quantity="Shares (int64); null for cash movements.",
    price="Unit price or dividend per share (float64); null for cash movements.",
)

SCHEMA = """
CREATE TABLE securities (
    ticker   TEXT PRIMARY KEY,
    name     TEXT NOT NULL,
    sector   TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    listed   TEXT NOT NULL,
    beta     REAL NOT NULL
);
CREATE TABLE prices (
    date   TEXT NOT NULL,
    ticker TEXT NOT NULL REFERENCES securities (ticker),
    close  REAL NOT NULL,
    volume INTEGER NOT NULL,
    PRIMARY KEY (date, ticker)
);
CREATE TABLE fundamentals (
    ticker             TEXT NOT NULL REFERENCES securities (ticker),
    fiscal_year        INTEGER NOT NULL,
    revenue_m          REAL NOT NULL,
    ebitda_m           REAL NOT NULL,
    net_income_m       REAL NOT NULL,
    total_assets_m     REAL NOT NULL,
    total_equity_m     REAL NOT NULL,
    total_debt_m       REAL NOT NULL,
    free_cash_flow_m   REAL NOT NULL,
    shares_m           REAL NOT NULL,
    dividend_per_share REAL NOT NULL,
    PRIMARY KEY (ticker, fiscal_year)
);
CREATE TABLE fx_rates (
    date         TEXT NOT NULL,
    currency     TEXT NOT NULL CHECK (currency IN ('GBP', 'EUR', 'ZAR')),
    usd_per_unit REAL NOT NULL,
    PRIMARY KEY (date, currency)
);
CREATE TABLE clients (
    client_id     TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    segment       TEXT NOT NULL CHECK (segment IN ('HNW', 'UHNW')),
    base_currency TEXT NOT NULL CHECK (base_currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    risk_profile  TEXT NOT NULL CHECK (risk_profile IN ('conservative', 'balanced', 'growth')),
    onboarded     TEXT NOT NULL,
    adviser       TEXT NOT NULL
);
CREATE TABLE accounts (
    account_id   TEXT PRIMARY KEY,
    client_id    TEXT NOT NULL REFERENCES clients (client_id),
    account_type TEXT NOT NULL CHECK (account_type IN ('discretionary', 'advisory', 'trust')),
    currency     TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    opened       TEXT NOT NULL
);
CREATE TABLE transactions (
    transaction_id TEXT PRIMARY KEY,
    account_id     TEXT NOT NULL REFERENCES accounts (account_id),
    date           TEXT NOT NULL,
    type           TEXT NOT NULL CHECK (type IN ('DEPOSIT', 'WITHDRAWAL', 'BUY', 'SELL', 'DIVIDEND', 'FEE')),
    ticker         TEXT REFERENCES securities (ticker),
    quantity       INTEGER,
    price          REAL,
    amount         REAL NOT NULL,
    currency       TEXT NOT NULL
);
CREATE TABLE holdings (
    account_id   TEXT NOT NULL REFERENCES accounts (account_id),
    ticker       TEXT NOT NULL REFERENCES securities (ticker),
    quantity     INTEGER NOT NULL,
    average_cost REAL NOT NULL,
    market_value REAL NOT NULL,
    PRIMARY KEY (account_id, ticker)
);
"""
TABLES = ["securities", "prices", "fundamentals", "fx_rates", "clients", "accounts", "transactions", "holdings"]


def read_clean(name: str) -> pd.DataFrame:
    """A clean CSV as written, with the types the database and Parquet files use."""
    path = OUT_DIR / name
    if name == "transactions.csv":
        return pd.read_csv(path, dtype={"quantity": "Int64"}, keep_default_na=False, na_values=[""])
    return pd.read_csv(path, keep_default_na=False)


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    table = frame.copy()
    table["date"] = pd.to_datetime(table["date"]).dt.date
    fields = []
    for column in table.columns:
        if column == "date":
            kind = pa.date32()
        elif column in ("volume", "quantity"):
            kind = pa.int64()
        elif column in ("close", "price", "amount"):
            kind = pa.float64()
        else:
            kind = pa.string()
        fields.append(pa.field(column, kind))
    typed = pa.Table.from_pandas(table, schema=pa.schema(fields), preserve_index=False).replace_schema_metadata(None)
    pq.write_table(typed, path, compression="zstd")


def write_database(frames: dict[str, pd.DataFrame]) -> None:
    """Delete and rebuild firm.db from the clean tables."""
    for leftover in [DB_PATH, DB_PATH.with_name(DB_PATH.name + "-journal")]:
        leftover.unlink(missing_ok=True)
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.executescript("PRAGMA page_size = 4096; PRAGMA journal_mode = DELETE; PRAGMA foreign_keys = ON;")
        connection.executescript(SCHEMA)
        for table in TABLES:
            frame = frames[table]
            records = [
                tuple(None if pd.isna(v) else (v.item() if hasattr(v, "item") else v) for v in row)
                for row in frame.itertuples(index=False, name=None)
            ]
            marks = ", ".join("?" for _ in frame.columns)
            connection.executemany(f"INSERT INTO {table} ({', '.join(frame.columns)}) VALUES ({marks})", records)
        connection.commit()
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        connection.execute("VACUUM")
        connection.commit()
    finally:
        connection.close()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------


def main() -> None:
    universe = load_universe()
    dates = pd.bdate_range(START_DATE, END_DATE)
    iso = [d.strftime("%Y-%m-%d") for d in dates]
    tickers = list(universe["ticker"])
    days, n = len(dates), len(tickers)

    params = stock_parameters(universe)
    fundamentals = build_fundamentals(universe)
    fundamentals_check = check_fundamentals(fundamentals, universe)
    shares_m = fundamentals[fundamentals["fiscal_year"] == 2025].set_index("ticker").loc[tickers, "shares_m"].to_numpy()

    sim = find_market(universe, params, shares_m, dates)
    close, regime, anchor = sim["close"], sim["regime"], sim["anchor"]
    volume = simulate_volume(universe, params, shares_m, sim)
    securities = build_securities(universe, params)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}

    def write(name: str, text: str, rows: int) -> None:
        (OUT_DIR / name).write_text(text, encoding="utf-8", newline="")
        written[name] = rows

    # Market tables.
    write(
        "securities.csv",
        csv_text(
            list(securities.columns),
            [[s.ticker, s.name, s.sector, s.currency, s.listed, f"{s.beta:.2f}"] for s in securities.itertuples()],
        ),
        n,
    )
    price_rows = [[iso[t], tickers[j], f"{close[t, j]:.2f}", int(volume[t, j])] for t in range(days) for j in range(n)]
    write("prices.csv", csv_text(["date", "ticker", "close", "volume"], price_rows), days * n)
    write("regimes.csv", csv_text(["date", "regime"], [[iso[t], regime[t]] for t in range(days)]), days)
    write("index.csv", csv_text(["date", "level"], [[iso[t], f"{sim['index'][t]:.2f}"] for t in range(days)]), days)
    fx_rows = [[iso[t], c, f"{sim['fx'][t, k]:.6f}"] for t in range(days) for k, c in enumerate(FX_CURRENCIES)]
    write("fx_rates.csv", csv_text(["date", "currency", "usd_per_unit"], fx_rows), days * 3)
    money = ["revenue_m", "ebitda_m", "net_income_m", "total_assets_m", "total_equity_m", "total_debt_m", "free_cash_flow_m"]
    write(
        "fundamentals.csv",
        csv_text(
            list(fundamentals.columns),
            [
                [f.ticker, f.fiscal_year, *[f"{getattr(f, c):.2f}" for c in money], f"{f.shares_m:.4f}", f"{f.dividend_per_share:.4f}"]
                for f in fundamentals.itertuples()
            ],
        ),
        len(fundamentals),
    )

    # Clients, accounts, transactions, holdings.
    fx_table = read_clean("fx_rates.csv").set_index(["date", "currency"])
    clients, accounts, settings = build_clients_and_accounts(dates, fx_table)
    month_starts: dict[tuple[int, int], int] = {}
    for t, d in enumerate(dates):
        month_starts.setdefault((d.year, d.month), t)
    fee_days = []
    for quarter in pd.period_range(START_DATE, END_DATE, freq="Q"):
        end = quarter.end_time.normalize()
        if end <= dates[-1]:
            first = quarter.start_time.normalize()
            fee_days.append((int(dates.searchsorted(end, side="right")) - 1, first, (end - first).days + 1))
    payment_rng = stream("fundamentals", 1)
    dividend_days: dict[int, list[tuple[str, int]]] = defaultdict(list)
    dividend_calendar = {}
    for ticker in tickers:
        month, day = int(payment_rng.integers(3, 7)), int(payment_rng.integers(5, 26))
        dividend_calendar[ticker] = f"{month:02d}-{day:02d}"
        for year in (2024, 2025, 2026):
            declared = fundamentals[(fundamentals["ticker"] == ticker) & (fundamentals["fiscal_year"] == year - 1)]
            per_share = float(declared["dividend_per_share"].iloc[0])
            if per_share > 0:
                dividend_days[int(dates.searchsorted(pd.Timestamp(year, month, day)))].append((ticker, int(round(per_share * 10000))))
    context = dict(
        dates=dates,
        price_cents=np.rint(close * 100).astype(np.int64),
        column={t: j for j, t in enumerate(tickers)},
        securities=securities.assign(
            cap_usd=(universe["market_cap_m"] * universe["currency"].map(NOMINAL_USD)).to_numpy(),
            loss_maker=(universe["eps"] < 0).to_numpy(),
        ),
        month_starts=month_starts,
        fee_days=fee_days,
        dividend_days=dividend_days,
    )
    transactions, books = build_transactions(settings, context)
    write("clients.csv", csv_text(list(clients.columns), clients.values.tolist()), len(clients))
    write("accounts.csv", csv_text(list(accounts.columns), accounts.values.tolist()), len(accounts))
    write("transactions.csv", csv_text(list(transactions.columns), transactions.values.tolist()), len(transactions))
    last_close = {t: float(close[-1, j]) for j, t in enumerate(tickers)}
    holdings = replay_holdings(read_clean("transactions.csv"), last_close)  # from the file on disk, not from the simulator
    write("holdings.csv", csv_text(list(holdings.columns), holdings.values.tolist()), len(holdings))

    # Typed copies: Parquet and SQLite are built from the CSV files as written.
    frames = {table: read_clean(f"{table}.csv") for table in [*TABLES, "regimes", "index"]}
    write_parquet(frames["prices"], OUT_DIR / "prices.parquet")
    write_parquet(frames["transactions"], OUT_DIR / "transactions.parquet")
    written["prices.parquet"], written["transactions.parquet"] = len(frames["prices"]), len(frames["transactions"])
    write_database(frames)

    # Exports with planted defects.
    defects = {}
    holdings_text = pd.read_csv(OUT_DIR / "holdings.csv", dtype=str)  # as text, to keep the published formatting
    text, defects["custodian_positions"] = export_custodian_positions(holdings_text.astype({"quantity": int}), securities, last_close)
    write("exports/custodian_positions_2026-10-31.csv", text, text.count("\n") - 3)
    text, defects["prices_feed"] = export_price_feed(frames["prices"], dates)
    write("exports/prices_feed_with_gaps.csv", text, text.count("\n") - 1)
    text, defects["transactions_export"] = export_transactions(pd.read_csv(OUT_DIR / "transactions.csv", dtype=str, keep_default_na=False))
    write("exports/transactions_export.csv", text, text.count("\n") - 1)

    summary = verify(universe, sim, frames, books, fundamentals_check, defects, dates)

    regime_ranges = [dict(regime=label, start=iso[a], end=iso[b], business_days=b - a + 1) for a, b, label in spells(regime)]
    files = {}
    for name in sorted(written):
        path = OUT_DIR / name
        files[name] = dict(rows=written[name], bytes=path.stat().st_size, sha256=sha256(path))
        if name in COLUMNS:
            files[name]["columns"] = COLUMNS[name]
    files["exports/custodian_positions_2026-10-31.csv"]["columns"] = {
        "Account": "Account identifier.",
        "Ticker": "Security ticker; mixed case and padded with spaces on six rows.",
        "Security Name": "Company name.",
        "Currency": "Listing currency.",
        "Quantity": "Shares held, written as text with thousands separators.",
        "Average Cost": "Weighted average purchase price, listing currency.",
        "Price": "Close on the price date, listing currency; 'n/a' on four rows.",
        "Market Value": "Quantity x price, listing currency; 'n/a' where the price is.",
        "Price Date": "Valuation date as DD/MM/YYYY.",
    }
    files["exports/custodian_positions_2026-10-31.csv"]["rows_note"] = (
        "rows counts data lines after the header: positions, three duplicates and the TOTAL footer"
    )
    files["exports/prices_feed_with_gaps.csv"]["columns"] = dict(
        COLUMNS["prices.csv"], close="Closing price; empty on ten rows, wrong on the rows listed under defects."
    )
    export_columns = {}
    for name, text in COLUMNS["transactions.csv"].items():
        if name == "date":
            export_columns["timestamp"] = "Transaction time, ISO 8601 with a 'Z' suffix (UTC). Replaces the date column."
        elif name == "amount":
            export_columns["amount"] = "Cash movement: a number, or text with a currency code prefix on some rows; FEE rows have inconsistent signs."
        else:
            export_columns[name] = text
    files["exports/transactions_export.csv"]["columns"] = export_columns
    connection = sqlite3.connect(DB_PATH)
    database = dict(
        file="../firm.db",
        bytes=DB_PATH.stat().st_size,
        sha256=sha256(DB_PATH),
        note="The clean tables with primary and foreign keys. Dates are ISO text. There are no secondary indexes: lessons on indexing add them.",
        tables={
            t: dict(
                rows=connection.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0],
                columns=[r[1] for r in connection.execute(f"PRAGMA table_info({t})")],
            )
            for t in TABLES
        },
        primary_keys=dict(
            securities=["ticker"],
            prices=["date", "ticker"],
            fundamentals=["ticker", "fiscal_year"],
            fx_rates=["date", "currency"],
            clients=["client_id"],
            accounts=["account_id"],
            transactions=["transaction_id"],
            holdings=["account_id", "ticker"],
        ),
        foreign_keys=[
            "prices.ticker -> securities.ticker",
            "fundamentals.ticker -> securities.ticker",
            "accounts.client_id -> clients.client_id",
            "transactions.account_id -> accounts.account_id",
            "transactions.ticker -> securities.ticker (null for cash movements)",
            "holdings.account_id -> accounts.account_id",
            "holdings.ticker -> securities.ticker",
        ],
    )
    connection.close()

    manifest = dict(
        dataset="market",
        version=VERSION,
        description="Three years of daily prices, fundamentals, exchange rates, clients, accounts, transactions and holdings for Vale & Harrow Private Wealth, "
        "clean and as exported, consistent with the v1 universe snapshot.",
        generator="content/datasets/generators/build_market.py",
        seed=SEED,
        universe=dict(file="../universe.csv", sha256=json.loads((V1_DIR / "manifest.json").read_text(encoding="utf-8"))["sha256"]),
        period=dict(
            start=START_DATE,
            end=END_DATE,
            business_days=days,
            calendar="Every Monday to Friday; no public holidays.",
            one_year_anchor=ANCHOR_DATE,
            one_year_returns=days - 1 - anchor,
        ),
        notes=[
            "Synthetic data. Companies, clients and advisers are fictional. Nothing here is evidence about real markets or future returns.",
            "Daily log returns: alpha + beta x market factor + loading x sector factor + stock-specific noise. All shocks are Student-t (5, 6 and 4 degrees of freedom).",
            "The market factor follows a four-state Markov chain; regime_model and transition_matrix give its parameters (annualised drift and volatility of the factor).",
            f"The regime path is drawn from the chain and the market is drawn on it. Draws that fail acceptance_rules are skipped in a fixed order: "
            f"regime path {sim['path']} (the {sim['paths_tried']}th acceptable path), market draw {sim['draw']} on it, was the first to pass.",
            f"Final close ({END_DATE}) equals the universe price. The close on {ANCHOR_DATE} is round(price / (1 + one_year_return), 2), so the one-year return "
            "matches the universe as closely as whole cents allow (see summary.universe_consistency). This is achieved by a constant shift of each stock's daily log return "
            "over the final year (drift only; volatility is untouched).",
            "Volume: a stock-specific share of the float, scaled by (close / average close)^-0.8, raised on large absolute returns and in stressed regimes, with persistent noise.",
            "Index: level = 1000 x sum(shares_m x close x usd_per_unit) / the same sum on the first day, using FY2025 shares_m for every day and usd_per_unit = 1 for USD.",
            "Fundamentals: fiscal years end 31 December. FY2025 reproduces the universe exactly: round(net_income_m / shares_m, 2) = eps, round(net_income_m / total_equity_m, 4) = roe, "
            "round(total_debt_m / total_equity_m, 2) = debt_to_equity, round(price x shares_m, 1) = market_cap_m, round(dividend_per_share / price, 4) = dividend_yield. "
            "Price to book agrees with the universe within 3% (the universe rounds EPS to cents).",
            "Fundamentals identities: total_assets_m = total_equity_m + total_debt_m + other liabilities (> 0); ebitda_m = pre-tax income + interest + D&A + impairments; "
            "equity changes by net income less dividends less net buy-backs, and net buy-backs move shares_m. For Financials, ebitda_m and free_cash_flow_m are approximations.",
            "Each account holds one currency and trades only securities listed in that currency; a client's multi-currency exposure is the set of its accounts.",
            "Transactions start when an account opens at the current custodian (accounts.opened). Accounts of clients who joined before the data begins open in November 2023.",
            "BUY and SELL are at that day's close: amount = -quantity x price for BUY, +quantity x price for SELL. DIVIDEND: amount = round(quantity x price, 2), where price is the "
            "dividend per share and quantity the holding at the previous close. Cash (the running sum of amount in transaction_id order) is never negative.",
            "Dividends: the dividend for fiscal year Y is paid once, in Y+1, on the first business day on or after the company's payment day (dividend_calendar, MM-DD).",
            "Fees: on the last business day of each calendar quarter, amount = -round(value x annual rate / 4 x active days / days in quarter, 2), where value is cash plus "
            "holdings at that day's close before the fee, the annual rate is fee_schedule_bps[segment][account_type] / 10000, and active days (capped at the quarter) "
            "counts calendar days from the later of the opening date and the quarter's first day to the fee date, inclusive.",
            "Holdings are rebuilt by replaying transactions.csv: quantity is buys less sells; average_cost is the weighted average purchase price (a sale leaves it unchanged; "
            "it restarts when a position is closed); market_value = quantity x close on the last day.",
            "Parquet files hold the same rows as their CSV twins with typed columns (date32, int64, float64, string) and zstd compression.",
        ],
        acceptance_rules=ACCEPTANCE_RULES,
        search=dict(
            regime_path=sim["path"],
            acceptable_paths_tried=sim["paths_tried"],
            market_draw=sim["draw"],
            draws_per_path=SHOCK_DRAWS_PER_PATH,
            markets_rejected=sim["rejected"],
        ),
        regime_model={r: {k: REGIME_MODEL[r][k] for k in ("drift", "vol", "sector_scale", "stock_scale")} for r in REGIMES},
        transition_matrix=dict(order=list(REGIMES), daily=TRANSITION.tolist()),
        regimes=regime_ranges,
        fee_schedule_bps=FEE_BPS,
        dividend_calendar=dividend_calendar,
        advisers=sorted(set(clients["adviser"])),
        files=files,
        database=database,
        defects=defects,
        summary=summary,
    )
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    sizes = {name: (OUT_DIR / name).stat().st_size for name in sorted(written)}
    sizes["manifest.json"] = (OUT_DIR / "manifest.json").stat().st_size
    sizes["../firm.db"] = DB_PATH.stat().st_size
    print("\nFiles")
    for name, size in sizes.items():
        rows = written.get(name)
        print(f"  {name:<44} {size:>10,} bytes" + (f"  {rows:>7,} rows" if rows is not None else ""))
    total = sum(sizes.values())
    print(f"  {'total':<44} {total:>10,} bytes ({total / 1e6:.2f} MB)")
    assert total < 12_000_000, "outputs exceed the 12 MB budget"


def verify(universe: pd.DataFrame, sim: dict, frames: dict, books: dict, fundamentals_check: dict, defects: dict, dates: pd.DatetimeIndex) -> dict:
    """Check the written files against the specification, print the summary and return it for the manifest."""
    iso = [d.strftime("%Y-%m-%d") for d in dates]
    prices, securities = frames["prices"], frames["securities"]
    wide = prices.pivot(index="date", columns="ticker", values="close")
    assert list(wide.index) == iso and wide.shape == (len(dates), 60) and not wide.isna().any().any()
    assert (prices["volume"] > 0).all() and (prices["close"] > 0).all()
    returns = np.log(wide).diff().iloc[1:]

    # Volatility.
    vol = returns.std() * math.sqrt(TRADING_DAYS)
    assert 0.13 <= vol.min() <= 0.19 and 0.40 <= vol.max() <= 0.48, (vol.min(), vol.max())
    assert 0.22 <= vol.median() <= 0.32

    # Correlation.
    corr = returns.corr().to_numpy()
    sector = securities.set_index("ticker").loc[wide.columns, "sector"].to_numpy()
    upper = np.triu(np.ones_like(corr, dtype=bool), k=1)
    same = (sector[:, None] == sector[None, :]) & upper
    overall, within, across = float(corr[upper].mean()), float(corr[same].mean()), float(corr[upper & ~same].mean())
    assert 0.20 <= overall <= 0.40 and within > overall + 0.05, (overall, within)

    # Fat tails and volatility clustering.
    kurtosis = float(returns.kurt().median())
    clustering = float(np.mean([returns[c].abs().autocorr(1) for c in returns.columns]))
    assert kurtosis > 1.5 and clustering > 0.03, (kurtosis, clustering)

    # Index, rebuilt from the published tables.
    shares = frames["fundamentals"].query("fiscal_year == 2025").set_index("ticker")["shares_m"]
    fx = frames["fx_rates"].pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    currency = securities.set_index("ticker")["currency"]
    value = sum(wide[t] * shares[t] * fx[currency[t]] for t in wide.columns)
    rebuilt = (1000.0 * value / value.iloc[0]).round(2)
    index = frames["index"].set_index("date")["level"]
    assert (rebuilt - index).abs().max() < 0.011, "index.csv does not rebuild from prices, shares and FX"
    drawdown, peak, trough = max_drawdown(index.to_numpy())
    assert 0.15 <= drawdown <= 0.30
    regimes = frames["regimes"].set_index("date")["regime"]
    assert list(regimes) == sim["regime"]
    index_returns = np.log(index).diff().iloc[1:]
    by_regime = regime_statistics(index.to_numpy(), list(regimes))
    assert set(regimes.loc[iso[peak] : iso[trough]]) & {"bear"}

    # Universe consistency.
    u = universe.set_index("ticker")
    final, base = wide.iloc[-1], wide.loc[ANCHOR_DATE]
    assert (final.round(2) == u["price"]).all(), "final close differs from the universe price"
    one_year = final / base - 1.0
    error = (one_year - u["one_year_return"]).abs()
    bound = 0.005 * final / base**2 + 1e-9  # the most a half-cent of rounding in the anchor close can move the return
    assert (error <= bound).all() and error.max() < 0.0025, error.max()
    consistency = dict(
        final_close_equals_price=int((final.round(2) == u["price"]).sum()),
        one_year_return_exact_to_4dp=int((one_year.round(4) == u["one_year_return"]).sum()),
        one_year_return_within_0_0005=int((error < 0.0005).sum()),
        one_year_return_max_abs_error=round(float(error.max()), 6),
        one_year_return_worst_ticker=str(error.idxmax()),
        note="Closes are whole cents, so a low-priced share cannot reproduce a 4-decimal return exactly; every anchor close is the nearest cent.",
    )

    # Volume behaviour.
    log_volume = np.log(prices.pivot(index="date", columns="ticker", values="volume"))
    volume_on_moves = float(np.mean([np.corrcoef(log_volume[c].iloc[1:], returns[c].abs())[0, 1] for c in wide.columns]))
    volume_on_price = float(np.mean([np.corrcoef(log_volume[c], np.log(wide[c]))[0, 1] for c in wide.columns]))
    assert volume_on_moves > 0.25 and volume_on_price < -0.10, (volume_on_moves, volume_on_price)

    # Exchange rates.
    fx_stats = {}
    for c in FX_CURRENCIES:
        fx_stats[c] = dict(
            first=float(fx[c].iloc[0]),
            last=float(fx[c].iloc[-1]),
            low=float(fx[c].min()),
            high=float(fx[c].max()),
            volatility_annualised=round(float(np.log(fx[c]).diff().std() * math.sqrt(TRADING_DAYS)), 4),
        )
    assert 0.95 <= fx_stats["EUR"]["low"] and fx_stats["EUR"]["high"] <= 1.25 and 0.05 <= fx_stats["EUR"]["volatility_annualised"] <= 0.10
    assert 1.08 <= fx_stats["GBP"]["low"] and fx_stats["GBP"]["high"] <= 1.50 and 0.05 <= fx_stats["GBP"]["volatility_annualised"] <= 0.11
    assert 0.040 <= fx_stats["ZAR"]["low"] and fx_stats["ZAR"]["high"] <= 0.072 and 0.11 <= fx_stats["ZAR"]["volatility_annualised"] <= 0.20

    # Transactions and holdings.
    tx, holdings, accounts, clients = frames["transactions"], frames["holdings"], frames["accounts"], frames["clients"]
    assert tx["transaction_id"].is_unique and list(tx["transaction_id"]) == sorted(tx["transaction_id"])
    assert list(tx["date"]) == sorted(tx["date"]), "transactions are not in date order"
    assert set(tx["account_id"]) == set(accounts["account_id"]) and set(accounts["client_id"]) == set(clients["client_id"])
    trades = tx[tx["type"].isin(["BUY", "SELL"])]
    priced = trades.merge(prices, on=["date", "ticker"], how="left")
    assert (priced["price"] == priced["close"]).all(), "a trade is not at that day's close"
    sign = trades["type"].map({"BUY": -1, "SELL": 1})
    assert ((trades["quantity"] * trades["price"] * sign).round(2) == trades["amount"]).all()
    assert (trades.merge(securities, on="ticker")["currency_x"] == trades.merge(securities, on="ticker")["currency_y"]).all()
    assert (tx.merge(accounts, on="account_id")["currency_x"] == tx.merge(accounts, on="account_id")["currency_y"]).all()
    cash_types = tx[tx["type"].isin(["DEPOSIT", "WITHDRAWAL", "FEE"])]
    assert cash_types["ticker"].isna().all() and cash_types["quantity"].isna().all() and cash_types["price"].isna().all()
    assert (tx.loc[tx["type"].isin(["DEPOSIT", "SELL", "DIVIDEND"]), "amount"] > 0).all()
    assert (tx.loc[tx["type"].isin(["WITHDRAWAL", "BUY", "FEE"]), "amount"] < 0).all()
    cents = (tx["amount"] * 100).round().astype("int64")
    running = cents.groupby(tx["account_id"]).cumsum()
    assert running.min() >= 0, "cash goes negative"
    first = tx.groupby("account_id").first()
    assert (first["type"] == "DEPOSIT").all() and (first["date"] == accounts.set_index("account_id").loc[first.index, "opened"]).all()

    # Dividends: quantity is the holding at the previous close, price is the dividend per share for the prior fiscal year.
    dividends = tx[tx["type"] == "DIVIDEND"]
    declared = frames["fundamentals"].set_index(["ticker", "fiscal_year"])["dividend_per_share"]
    signed = trades.assign(signed=trades["quantity"] * trades["type"].map({"BUY": 1, "SELL": -1}))
    for d in dividends.itertuples():
        earlier = signed[(signed["account_id"] == d.account_id) & (signed["ticker"] == d.ticker) & (signed["date"] < d.date)]
        assert int(earlier["signed"].sum()) == d.quantity, "dividend quantity is not the holding at the previous close"
        assert abs(d.price - declared[(d.ticker, int(d.date[:4]) - 1)]) < 1e-9
        assert abs(round(d.quantity * d.price + 1e-9, 2) - d.amount) < 0.0051

    # Fees: recompute every one from the tables.
    fees = tx[tx["type"] == "FEE"]
    quarter_ends = sorted(set(fees["date"]))
    assert all(pd.Timestamp(d).month in (3, 6, 9, 12) for d in quarter_ends)
    segment = accounts.merge(clients, on="client_id").set_index("account_id")
    for account_id, group in tx.groupby("account_id"):
        expected_dates = [d for d in quarter_ends if d > segment.loc[account_id, "opened"]]
        assert list(group.loc[group["type"] == "FEE", "date"]) == expected_dates, "an account is missing a quarterly fee"
    fee_errors = 0
    for f in fees.itertuples():
        before = tx[(tx["account_id"] == f.account_id) & (tx["transaction_id"] < f.transaction_id)]
        cash = int((before["amount"] * 100).round().sum())
        held = before[before["type"].isin(["BUY", "SELL"])]
        position = (held["quantity"] * held["type"].map({"BUY": 1, "SELL": -1})).groupby(held["ticker"]).sum()
        value = cash + sum(int(q) * int(round(wide.loc[f.date, t] * 100)) for t, q in position.items())
        quarter = pd.Period(f.date, freq="Q")
        start = max(pd.Timestamp(segment.loc[f.account_id, "opened"]), quarter.start_time.normalize())
        active = (pd.Timestamp(f.date) - start).days + 1
        length = (quarter.end_time.normalize() - quarter.start_time.normalize()).days + 1
        bps = FEE_BPS[segment.loc[f.account_id, "segment"]][segment.loc[f.account_id, "account_type"]]
        fee_errors += int(quarter_fee(value, bps, active, length) != -int(round(f.amount * 100)))
    assert fee_errors == 0, f"{fee_errors} fees do not match the schedule"

    # Holdings against an independent replay of the transactions, and against the simulator's own books.
    net = signed.groupby(["account_id", "ticker"])["signed"].sum()
    net = net[net != 0]
    held = holdings.set_index(["account_id", "ticker"])
    assert (net >= 0).all() and held.index.equals(net.index)
    mismatches = int((held["quantity"] != net).sum())
    assert mismatches == 0, f"{mismatches} holdings disagree with the replayed transactions"
    simulator = {(a, t): q for a, book in books.items() for t, q in book.quantity.items()}
    assert simulator == {key: int(q) for key, q in held["quantity"].items()}
    assert ((held["quantity"] * held.index.get_level_values("ticker").map(final)).round(2) == held["market_value"]).all()
    buys = trades[trades["type"] == "BUY"]
    sales = trades[trades["type"] == "SELL"]
    sold = set(zip(sales["account_id"], sales["ticker"]))
    never_sold = [key for key in held.index if key not in sold]
    bought = buys.assign(cost=buys["quantity"] * buys["price"]).groupby(["account_id", "ticker"])[["cost", "quantity"]].sum()
    simple_average = (bought["cost"] / bought["quantity"]).loc[never_sold]
    assert (simple_average - held.loc[never_sold, "average_cost"]).abs().max() < 5.1e-5
    cash_now = cents.groupby(tx["account_id"]).sum()
    assert {a: book.cash for a, book in books.items()} == cash_now.to_dict()

    # Client totals in USD at the last rates.
    last_fx = {c: float(fx[c].iloc[-1]) for c in ["USD", *FX_CURRENCIES]}
    positions_value = held["market_value"].groupby("account_id").sum().reindex(accounts["account_id"]).fillna(0.0)
    account_value = positions_value.to_numpy() + cash_now.reindex(accounts["account_id"]).to_numpy() / 100.0
    usd_value = account_value * accounts["currency"].map(last_fx).to_numpy()
    by_client = pd.Series(usd_value).groupby(accounts["client_id"].to_numpy()).sum()
    names = clients.set_index("client_id")["name"]
    okafor = float(by_client[names[names == "Okafor Family Trust"].index[0]])

    # The database holds the same rows as the CSV files, and no secondary index.
    connection = sqlite3.connect(DB_PATH)
    for table in TABLES:
        assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == len(frames[table]), table
    assert connection.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'index' AND sql IS NOT NULL").fetchone()[0] == 0
    assert abs(connection.execute("SELECT SUM(amount) FROM transactions").fetchone()[0] - float(tx["amount"].sum())) < 0.01
    connection.close()
    for name in ["prices", "transactions"]:
        table = pq.read_table(OUT_DIR / f"{name}.parquet").to_pandas()
        assert len(table) == len(frames[name]) and list(table.columns) == list(frames[name].columns)
        numeric = "close" if name == "prices" else "amount"
        assert np.array_equal(table[numeric].to_numpy(), frames[name][numeric].to_numpy())

    # The exports contain exactly the defects the manifest lists.
    verify_exports(defects, frames, wide)

    types = tx["type"].value_counts().sort_index().to_dict()
    summary = dict(
        volatility_annualised=dict(
            min=round(float(vol.min()), 4),
            median=round(float(vol.median()), 4),
            max=round(float(vol.max()), 4),
            lowest=str(vol.idxmin()),
            highest=str(vol.idxmax()),
        ),
        correlation=dict(average_pairwise=round(overall, 4), within_sector=round(within, 4), across_sectors=round(across, 4)),
        tails=dict(median_excess_kurtosis=round(kurtosis, 2), average_autocorrelation_of_absolute_returns=round(clustering, 4)),
        index=dict(
            first=float(index.iloc[0]),
            last=float(index.iloc[-1]),
            max_drawdown=round(drawdown, 4),
            peak_date=iso[peak],
            trough_date=iso[trough],
            volatility_annualised=round(float(index_returns.std() * math.sqrt(TRADING_DAYS)), 4),
            one_year_return=round(float(index.iloc[-1] / index.loc[ANCHOR_DATE] - 1.0), 4),
        ),
        by_regime=by_regime,
        volume=dict(
            average_correlation_log_volume_with_absolute_return=round(volume_on_moves, 4),
            average_correlation_log_volume_with_log_close=round(volume_on_price, 4),
        ),
        fx=fx_stats,
        universe_consistency=consistency,
        fundamentals_fy2025_matches_out_of_60=fundamentals_check,
        transactions=dict(
            rows=len(tx),
            by_type={k: int(v) for k, v in types.items()},
            minimum_cash_balance=round(float(running.min()) / 100.0, 2),
            fees_recomputed=len(fees),
            fee_mismatches=fee_errors,
        ),
        holdings=dict(
            positions=len(holdings),
            quantity_mismatches_against_replay=mismatches,
            average_cost_checked_on_never_sold_positions=len(never_sold),
            accounts_with_positions=int(held.index.get_level_values("account_id").nunique()),
            tickers_held=int(held.index.get_level_values("ticker").nunique()),
        ),
        clients=dict(
            clients=len(clients),
            accounts=len(accounts),
            accounts_by_currency={k: int(v) for k, v in accounts["currency"].value_counts().sort_index().items()},
            assets_usd_m=round(float(usd_value.sum()) / 1e6, 2),
            okafor_family_trust_usd_m=round(okafor / 1e6, 2),
        ),
    )

    print(f"QUANTUM market datasets {VERSION} (seed {SEED}; regime path {sim['path']}, market draw {sim['draw']})")
    print(f"  calendar            {len(dates)} business days, {START_DATE} to {END_DATE}; one-year anchor {ANCHOR_DATE} ({len(dates) - 1 - sim['anchor']} returns)")
    print("  regimes             " + "; ".join(f"{label} {iso[a]}..{iso[b]}" for a, b, label in spells(sim["regime"])))
    for r in REGIMES:
        s = by_regime[r]
        print(f"    {r:<16}  {s['days']:>3} days  index {s['index_return_annualised']:+8.1%} a year at {s['index_volatility_annualised']:.1%} volatility")
    v = summary["volatility_annualised"]
    print(f"  volatility          min {v['min']:.1%} ({v['lowest']}), median {v['median']:.1%}, max {v['max']:.1%} ({v['highest']})")
    print(f"  correlation         average pairwise {overall:.3f}; within sector {within:.3f}; across sectors {across:.3f}")
    print(f"  tails               median excess kurtosis {kurtosis:.1f}; autocorrelation of |returns| {clustering:.3f}")
    i = summary["index"]
    print(f"  index               {i['first']:.2f} to {i['last']:.2f}; max drawdown {drawdown:.1%} ({iso[peak]} to {iso[trough]}); volatility {i['volatility_annualised']:.1%}; last year {i['one_year_return']:+.1%}")
    print(f"  volume              corr(log volume, |return|) {volume_on_moves:.2f}; corr(log volume, log close) {volume_on_price:.2f}")
    print("  fx                  " + "; ".join(f"{c} {s['low']:.4f}-{s['high']:.4f} at {s['volatility_annualised']:.1%}" for c, s in fx_stats.items()))
    c = consistency
    print(f"  universe            final close = price for {c['final_close_equals_price']}/60; one-year return exact to 4 dp for {c['one_year_return_exact_to_4dp']}/60, "
          f"within 0.0005 for {c['one_year_return_within_0_0005']}/60, max error {c['one_year_return_max_abs_error']:.4f} ({c['one_year_return_worst_ticker']})")
    k = fundamentals_check
    print(f"  fundamentals FY2025 eps {k['eps']}/60, roe {k['roe']}/60, debt/equity {k['debt_to_equity']}/60, market cap {k['market_cap']}/60, yield {k['dividend_yield']}/60; P/B within {k['price_to_book_max_error']:.1%}")
    print(f"  transactions        {len(tx):,} rows: " + ", ".join(f"{name} {count:,}" for name, count in types.items()))
    print(f"                      minimum cash balance {running.min() / 100:.2f}; {len(fees)} fees recomputed, {fee_errors} mismatches")
    print(f"  holdings            {len(holdings)} positions reconcile with the replayed transactions ({mismatches} mismatches); average cost checked on {len(never_sold)} never-sold positions")
    print(f"  clients             {len(clients)} clients, {len(accounts)} accounts {summary['clients']['accounts_by_currency']}; USD {usd_value.sum() / 1e6:.1f}m in total; Okafor Family Trust USD {okafor / 1e6:.2f}m")
    return summary


def verify_exports(defects: dict, frames: dict, wide: pd.DataFrame) -> None:
    """Re-read the three exported files and confirm that the planted defects are there, and nothing else."""
    # Custodian positions.
    d = defects["custodian_positions"]
    lines = (OUT_DIR / d["file"]).read_text(encoding="utf-8").split("\n")
    records = list(csv.reader(lines[2:-1]))
    header, body, total = records[0], records[1:-1], records[-1]
    assert len(header) == 9 and total[0] == "TOTAL" and len(lines) - 1 == d["total_line"]
    assert len(body) == d["clean_positions"] + 3 and len(d["messy_tickers"]) == 6 and len(d["missing_prices"]) == 4 and len(d["duplicate_rows"]) == 3
    assert sum(r[1] != r[1].strip().upper() for r in body) == 6 and sum(r[6] == "n/a" for r in body) == 4
    assert all(r[8] == "30/10/2026" for r in body)
    for item in d["messy_tickers"]:
        row = body[item["line"] - 4]
        assert row[1] == item["as_written"] and row[1].strip().upper() == item["correct"] and row[0] == item["account"]
    for item in d["duplicate_rows"]:
        assert body[item["line"] - 4] == body[item["duplicate_of_line"] - 4]
    unique = {tuple(r) for r in body}
    assert len(unique) == d["clean_positions"]
    assert sum(int(r[4].replace(",", "")) for r in unique) == int(total[4].replace(",", "")) == d["total_quantity"]
    holdings = frames["holdings"].set_index(["account_id", "ticker"])
    for r in unique:
        key = (r[0], r[1].strip().upper())
        assert int(r[4].replace(",", "")) == holdings.loc[key, "quantity"]
        if r[6] != "n/a":
            assert float(r[7]) == holdings.loc[key, "market_value"]

    # Price feed.
    d = defects["prices_feed"]
    feed = pd.read_csv(OUT_DIR / d["file"])
    window = list(wide.index[-FEED_DAYS:])
    assert len(feed) == FEED_DAYS * len(FEED_TICKERS) - 15 and int(feed["close"].isna().sum()) == 10
    assert len(d["missing_rows"]) == 15 and len(d["empty_close_cells"]) == 10 and len(d["fat_finger_outliers"]) == 3
    present = set(zip(feed["date"], feed["ticker"]))
    assert {(m["date"], m["ticker"]) for m in d["missing_rows"]} == {(day, t) for day in window for t in FEED_TICKERS} - present
    split = d["unadjusted_split"]
    wrong = {(o["date"], o["ticker"]): o["correct"] for o in d["fat_finger_outliers"]}
    planted = d["stale_run"]
    wrong.update({(day, planted["ticker"]): value for day, value in planted["correct_closes"].items() if day != planted["dates"][0]})
    differences = 0
    for row in feed.itertuples():
        truth = float(wide.loc[row.date, row.ticker])
        if pd.isna(row.close):
            continue
        if row.ticker == split["ticker"] and row.date < split["split_date"]:
            assert abs(row.close - 2 * truth) < 0.006
        elif (row.date, row.ticker) in wrong:
            assert row.close != truth and wrong[(row.date, row.ticker)] == truth
            differences += 1
        else:
            assert row.close == truth, (row.date, row.ticker)
    assert differences == 3 + 5
    stale = feed[(feed["ticker"] == d["stale_run"]["ticker"]) & feed["date"].isin(d["stale_run"]["dates"])]
    assert len(stale) == 6 and stale["close"].nunique() == 1
    for ticker, group in feed.groupby("ticker"):  # the planted run is the only one of its length
        repeat = group["close"].eq(group["close"].shift()).astype(int)
        longest = 1 + int(repeat.groupby((repeat == 0).cumsum()).sum().max())
        limit = d["stale_run"]["longest_run_elsewhere"]["days"]
        assert longest == 6 if ticker == d["stale_run"]["ticker"] else longest <= limit < 5, (ticker, longest)
    for o in d["fat_finger_outliers"]:
        ratio = o["as_written"] / o["correct"]
        assert abs(ratio - 10) < 0.01 or abs(ratio - 0.1) < 0.001
    series = feed[feed["ticker"] == split["ticker"]].set_index("date")["close"]
    assert abs(series[split["split_date"]] / series[split["affected_dates"]["last"]] - 0.5) < 0.05

    # Transactions export.
    d = defects["transactions_export"]
    export = pd.read_csv(OUT_DIR / d["file"], dtype=str, keep_default_na=False)
    month = frames["transactions"][frames["transactions"]["date"].str.startswith(d["month"])].set_index("transaction_id")
    assert len(export) == len(month) + 5 == d["clean_rows"] + 5
    assert export["timestamp"].str.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z").all()
    assert (export["timestamp"].str[:10] == export["transaction_id"].map(month["date"])).all()
    counts = export["transaction_id"].value_counts()
    assert sorted(counts[counts > 1].index) == sorted(x["transaction_id"] for x in d["duplicated_transaction_ids"]) and counts.max() == 2
    assert export[export.duplicated(keep=False)]["transaction_id"].nunique() == 5
    prefixed = export["amount"].str.match(r"^[A-Z]{3} ")
    assert set(export.loc[prefixed, "transaction_id"]) == {x["transaction_id"] for x in d["currency_prefixed_amounts"]["rows"]}
    parsed = export["amount"].str.replace(r"^[A-Z]{3} ", "", regex=True).str.replace(",", "").astype(float)
    truth = export["transaction_id"].map(month["amount"])
    flipped = {x["transaction_id"] for x in d["fee_sign"]["rows"]}
    assert set(export.loc[parsed != truth, "transaction_id"]) == flipped and len(flipped) >= 5
    assert (parsed[export["transaction_id"].isin(flipped)] == -truth[export["transaction_id"].isin(flipped)]).all()
    assert (export.loc[export["transaction_id"].isin(flipped), "type"] == "FEE").all()
    fee_signs = parsed[export["type"] == "FEE"]
    assert (fee_signs > 0).any() and (fee_signs < 0).any()


if __name__ == "__main__":
    main()
