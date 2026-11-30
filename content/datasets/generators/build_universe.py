"""Build the v1 company universe: a snapshot of 60 fictional listed companies.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_universe.py

Outputs (next to this folder, under ``content/datasets/v1/``):

    universe.csv     the snapshot, written the way a custodian export really arrives
    manifest.json    name, version, seed, columns, the deliberate defects, sha256

The data is synthetic but not arbitrary. Each company is drawn from a small
model so that the numbers hang together the way real fundamentals do:

* market capitalisation is log-normal (a few giants, many small companies);
* every sector has its own typical valuation, profitability, leverage and payout;
* a latent "quality" score lifts ROE and earns a valuation premium, so P/E and
  ROE are positively related within a sector;
* the accounting identities hold before rounding: P/E = price / EPS,
  ROE = EPS / book value per share, hence P/B = P/E x ROE;
* a handful of companies are loss-making: EPS and ROE are negative and P/E is
  undefined (never zero, never negative).

The clean table is then damaged on purpose, because parsing a messy export is
the first real task the firm gives the player. The defects are listed in the
manifest so that challenges can rely on them.

The generator is seeded: the same seed always produces the same file. Change
the data by bumping the version (``v2``), never by editing ``v1`` in place.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20260112
VERSION = "v1"
OUT_DIR = Path(__file__).resolve().parent.parent / VERSION

COLUMNS = {
    "ticker": "Exchange ticker, 3 or 4 capital letters. Unique per company.",
    "name": "Company name (fictional). Never contains a comma.",
    "sector": "One of ten sectors.",
    "currency": "Listing currency: USD, GBP, EUR or ZAR. Price and EPS are in this currency.",
    "price": "Last share price, in the listing currency.",
    "market_cap_m": "Market capitalisation in millions of the listing currency.",
    "eps": "Earnings per share over the last twelve months. Negative for loss-makers.",
    "pe": "Price-to-earnings ratio, price / eps. 'n/a' when eps is not positive: the ratio is undefined.",
    "pb": "Price-to-book ratio, price / book value per share.",
    "roe": "Return on equity as a decimal (0.15 means 15%). Negative for loss-makers.",
    "dividend_yield": "Dividends per share over the last twelve months / price, as a decimal.",
    "debt_to_equity": "Total debt / shareholders' equity.",
    "one_year_return": "Share price return over the last twelve months, as a decimal.",
}

# sector -> typical P/E, ROE, debt-to-equity, payout ratio, sector return over the year
SECTORS = {
    "Technology": dict(pe=27.0, roe=0.200, de=0.30, payout=0.15, drift=0.10),
    "Healthcare": dict(pe=21.0, roe=0.160, de=0.45, payout=0.30, drift=0.04),
    "Financials": dict(pe=10.5, roe=0.115, de=1.60, payout=0.45, drift=0.06),
    "Consumer Staples": dict(pe=19.0, roe=0.180, de=0.75, payout=0.55, drift=0.02),
    "Consumer Discretionary": dict(pe=17.0, roe=0.140, de=0.85, payout=0.35, drift=0.05),
    "Industrials": dict(pe=16.0, roe=0.130, de=0.70, payout=0.40, drift=0.05),
    "Energy": dict(pe=9.5, roe=0.120, de=0.55, payout=0.50, drift=-0.03),
    "Materials": dict(pe=11.0, roe=0.110, de=0.50, payout=0.40, drift=-0.01),
    "Utilities": dict(pe=15.0, roe=0.095, de=1.30, payout=0.70, drift=0.01),
    "Real Estate": dict(pe=14.0, roe=0.070, de=1.00, payout=0.80, drift=-0.02),
}

COMPANIES = [
    ("ALD", "Aldermoor Systems", "Technology"),
    ("BWS", "Brightwater Software", "Technology"),
    ("CSM", "Calder Semiconductors", "Technology"),
    ("HLD", "Halcyon Data", "Technology"),
    ("QLN", "Quillon Networks", "Technology"),
    ("VRC", "Verity Cloud", "Technology"),
    ("DNP", "Dunmore Pharma", "Healthcare"),
    ("ELB", "Elmstead Biosciences", "Healthcare"),
    ("FNM", "Fenwick Medical", "Healthcare"),
    ("LKD", "Larkfield Diagnostics", "Healthcare"),
    ("SBT", "Sable Therapeutics", "Healthcare"),
    ("WRH", "Wren Health", "Healthcare"),
    ("GRB", "Garrowby Bank", "Financials"),
    ("IRA", "Ironbridge Assurance", "Financials"),
    ("KSC", "Kestrel Capital", "Financials"),
    ("MMU", "Marlow Mutual", "Financials"),
    ("PNF", "Pennant Financial", "Financials"),
    ("THB", "Thornbury Bank", "Financials"),
    ("JNF", "Juniper Foods", "Consumer Staples"),
    ("NGB", "Northgate Brewing", "Consumer Staples"),
    ("OKG", "Oakhaven Grocers", "Consumer Staples"),
    ("RVD", "Ravenscar Dairy", "Consumer Staples"),
    ("SLH", "Silverton Household", "Consumer Staples"),
    ("YRP", "Yarrow Provisions", "Consumer Staples"),
    ("ARDM", "Arden Motors", "Consumer Discretionary"),
    ("BMH", "Beaumont Hotels", "Consumer Discretionary"),
    ("CRA", "Corran Apparel", "Consumer Discretionary"),
    ("HRL", "Harlow Leisure", "Consumer Discretionary"),
    ("LDR", "Lindisfarne Retail", "Consumer Discretionary"),
    ("TMH", "Tamar Homeware", "Consumer Discretionary"),
    ("ASE", "Ashcombe Engineering", "Industrials"),
    ("BKL", "Blackwater Logistics", "Industrials"),
    ("CFA", "Crestfall Aerospace", "Industrials"),
    ("DVR", "Dovedale Rail", "Industrials"),
    ("FLM", "Fairlight Machinery", "Industrials"),
    ("STC", "Stanmore Construction", "Industrials"),
    ("AVP", "Avalon Petroleum", "Energy"),
    ("BRE", "Borealis Energy", "Energy"),
    ("CDG", "Cinder Gas", "Energy"),
    ("HXR", "Helix Renewables", "Energy"),
    ("MDO", "Meridian Oil", "Energy"),
    ("SLP", "Solent Power", "Energy"),
    ("AMM", "Amberley Mining", "Materials"),
    ("BSA", "Basalt Aggregates", "Materials"),
    ("CPM", "Copperfield Metals", "Materials"),
    ("GWC", "Greywell Chemicals", "Materials"),
    ("KMP", "Kimber Paper", "Materials"),
    ("TRS", "Tarn Steel", "Materials"),
    ("EMW", "Eastmere Water", "Utilities"),
    ("FEL", "Fenland Electric", "Utilities"),
    ("HVU", "Highveld Utilities", "Utilities"),
    ("KGN", "Kelso Gas Networks", "Utilities"),
    ("MSG", "Mersey Grid", "Utilities"),
    ("WRW", "Windrush Water", "Utilities"),
    ("ABE", "Abbey Estates", "Real Estate"),
    ("CGP", "Castlegate Property", "Real Estate"),
    ("HBR", "Harbour REIT", "Real Estate"),
    ("LWO", "Lowther Offices", "Real Estate"),
    ("QWL", "Queensway Land", "Real Estate"),
    ("SRR", "Strand Residential", "Real Estate"),
]

# Loss-makers are chosen, not sampled, so that every build has the same instructive cases:
# early-stage technology and biotech, a cyclical trough in energy and materials, a struggling retailer.
LOSS_MAKERS = ["HLD", "ELB", "SBT", "LDR", "HXR", "TRS"]

CURRENCIES = ["USD", "GBP", "EUR", "ZAR"]
CURRENCY_WEIGHTS = [0.45, 0.22, 0.20, 0.13]
TYPICAL_PRICE = {"USD": 60.0, "GBP": 9.5, "EUR": 42.0, "ZAR": 185.0}
FIXED_CURRENCY = {"HVU": "ZAR", "AMM": "ZAR", "GRB": "GBP", "HBR": "GBP", "SLP": "EUR"}

# The damage a custodian export typically arrives with (see manifest "defects").
MESSY_TICKERS = {"BWS": " BWS", "KSC": "KSC ", "JNF": "jnf", "CFA": " cfa "}
DUPLICATED = "OKG"  # this company's row is repeated further down the file
BLANK_AFTER = ["THB", "FLM"]  # an empty line follows each of these rows
DUPLICATE_AFTER = "CDG"


def build_table(seed: int = SEED) -> pd.DataFrame:
    """The clean universe, one row per company, before any export damage."""
    rng = np.random.default_rng(seed)
    rows = []
    for ticker, name, sector in COMPANIES:
        p = SECTORS[sector]
        loss = ticker in LOSS_MAKERS
        quality = rng.normal()

        currency = FIXED_CURRENCY.get(ticker) or rng.choice(CURRENCIES, p=CURRENCY_WEIGHTS)
        price = TYPICAL_PRICE[currency] * np.exp(rng.normal(0.0, 0.55))
        market_cap_m = float(np.clip(np.exp(rng.normal(np.log(4500.0), 1.15)), 150.0, 400_000.0))
        if loss:
            market_cap_m *= 0.4  # the market has already marked these down

        if loss:
            roe = -rng.uniform(0.03, 0.24)
            pb = max(0.4, p["pe"] * p["roe"] * np.exp(rng.normal(-0.25, 0.40)))
            payout = 0.0
        else:
            roe = p["roe"] * np.exp(0.30 * quality + rng.normal(0.0, 0.12))
            pe = p["pe"] * np.exp(0.22 * quality + rng.normal(0.0, 0.20))
            pb = pe * roe
            payout = float(np.clip(p["payout"] + rng.normal(0.0, 0.12), 0.0, 0.95))
            payout = min(payout, 0.085 * pe)  # keeps dividend yields below about 8.5%
            if sector == "Technology" and rng.random() < 0.5:
                payout = 0.0  # many growth companies reinvest everything

        price = round(float(price), 2)
        book_value_per_share = price / pb
        eps = round(roe * book_value_per_share, 2)
        if eps == 0.0:
            eps = -0.01 if loss else 0.01

        leverage = p["de"] * np.exp(rng.normal(0.0, 0.42)) * (1.0 - 0.10 * quality)
        if loss:
            leverage *= 1.35
        if sector == "Technology" and rng.random() < 0.25:
            leverage = 0.0  # cash-rich, debt-free
        one_year_return = p["drift"] + 0.06 * quality + rng.normal(0.02, 0.20) - (0.18 if loss else 0.0)

        rows.append(
            {
                "ticker": ticker,
                "name": name,
                "sector": sector,
                "currency": str(currency),
                "price": price,
                "market_cap_m": round(market_cap_m, 1),
                "eps": eps,
                "pe": round(price / eps, 1) if eps > 0 else None,
                "pb": round(float(pb), 2),
                "roe": round(float(roe), 4),
                "dividend_yield": round(max(0.0, payout * eps / price), 4),
                "debt_to_equity": round(max(0.0, float(leverage)), 2),
                "one_year_return": round(float(np.clip(one_year_return, -0.80, 1.50)), 4),
            }
        )
    table = pd.DataFrame(rows, columns=list(COLUMNS))
    assert table["ticker"].is_unique
    assert not table["name"].str.contains(",").any()
    return table


def _format_row(row: dict, ticker_text: str | None = None) -> str:
    pe = "n/a" if row["pe"] is None or pd.isna(row["pe"]) else f"{row['pe']:.1f}"
    return ",".join(
        [
            ticker_text if ticker_text is not None else row["ticker"],
            row["name"],
            row["sector"],
            row["currency"],
            f"{row['price']:.2f}",
            f"{row['market_cap_m']:.1f}",
            f"{row['eps']:.2f}",
            pe,
            f"{row['pb']:.2f}",
            f"{row['roe']:.4f}",
            f"{row['dividend_yield']:.4f}",
            f"{row['debt_to_equity']:.2f}",
            f"{row['one_year_return']:.4f}",
        ]
    )


def export_lines(table: pd.DataFrame) -> list[str]:
    """The table as the custodian sends it: header, messy tickers, n/a, blank lines, a duplicate."""
    lines = [",".join(COLUMNS)]
    records = table.to_dict("records")
    duplicate = next(r for r in records if r["ticker"] == DUPLICATED)
    for row in records:
        lines.append(_format_row(row, MESSY_TICKERS.get(row["ticker"])))
        if row["ticker"] in BLANK_AFTER:
            lines.append("")
        if row["ticker"] == DUPLICATE_AFTER:
            lines.append(_format_row(duplicate))
    return lines


def main() -> None:
    table = build_table()
    lines = export_lines(table)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "universe.csv"
    text = "\n".join(lines) + "\n"
    csv_path.write_text(text, encoding="utf-8")

    manifest = {
        "dataset": "universe",
        "version": VERSION,
        "description": "Snapshot of 60 fictional listed companies with fundamentals, as a raw custodian export.",
        "generator": "content/datasets/generators/build_universe.py",
        "seed": SEED,
        "file": "universe.csv",
        "companies": int(len(table)),
        "lines": len(lines),
        "loss_makers": sorted(LOSS_MAKERS),
        "sectors": {sector: int(count) for sector, count in table["sector"].value_counts().sort_index().items()},
        "currencies": {c: int(n) for c, n in table["currency"].value_counts().sort_index().items()},
        "columns": COLUMNS,
        "defects": [
            "Line 1 is a header row, not data.",
            f"Four tickers carry stray spaces or lower case: {sorted(MESSY_TICKERS.values(), key=str.strip)}.",
            f"P/E is written as 'n/a' for the {len(LOSS_MAKERS)} loss-making companies (eps <= 0).",
            f"Two empty lines: after the rows for {BLANK_AFTER[0]} and {BLANK_AFTER[1]}.",
            f"The row for {DUPLICATED} appears twice (the second copy follows {DUPLICATE_AFTER}).",
        ],
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {csv_path} ({len(table)} companies, {len(lines)} lines)")


if __name__ == "__main__":
    main()
