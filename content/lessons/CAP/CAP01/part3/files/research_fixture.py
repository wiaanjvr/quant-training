"""Small research databases for tests and experiments, with the same four tables as screening.db.

    from research_fixture import fixture_db, company, filing, quarters, price, rate

    conn = fixture_db(
        companies=[company(1, "AAAA", sector="Industrials", listed_on="2015-01-05")],
        filings=quarters(1, (2023, 1), 4, net_income_m=12.0),       # 2023 Q1 to Q4, published 30 days after each
        prices=[price(1, "2024-03-28", 25.0)],
        rates=[rate("2024-03-28", "GBP", 1.27)],
    )

`fixture_db` returns an in-memory sqlite3 connection. Every figure you do not give takes the plain default
in FILING_DEFAULTS; pass None for a figure that was not reported (NULL). Dates are ISO strings.
"""

import sqlite3
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE companies (
    company_id INTEGER PRIMARY KEY, ticker TEXT NOT NULL UNIQUE, name TEXT NOT NULL, sector TEXT NOT NULL,
    listing_currency TEXT NOT NULL, reporting_currency TEXT NOT NULL, listed_on TEXT NOT NULL, delisted_on TEXT
);
CREATE TABLE filings (
    filing_id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies (company_id),
    fiscal_year INTEGER NOT NULL, fiscal_quarter INTEGER NOT NULL, period_end TEXT NOT NULL, published_on TEXT NOT NULL,
    revenue_m REAL, ebitda_m REAL, net_income_m REAL, free_cash_flow_m REAL, dividends_m REAL,
    total_equity_m REAL, total_debt_m REAL, cash_m REAL, shares_m REAL,
    UNIQUE (company_id, fiscal_year, fiscal_quarter, published_on)
);
CREATE TABLE prices (
    company_id INTEGER NOT NULL REFERENCES companies (company_id), date TEXT NOT NULL, close REAL NOT NULL,
    PRIMARY KEY (company_id, date)
) WITHOUT ROWID;
CREATE TABLE fx_rates (
    date TEXT NOT NULL, currency TEXT NOT NULL, usd_per_unit REAL NOT NULL, PRIMARY KEY (date, currency)
) WITHOUT ROWID;
"""

FIGURES = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m",
           "total_equity_m", "total_debt_m", "cash_m", "shares_m"]
FILING_DEFAULTS = dict(revenue_m=100.0, ebitda_m=20.0, net_income_m=10.0, free_cash_flow_m=8.0, dividends_m=2.0,
                       total_equity_m=200.0, total_debt_m=50.0, cash_m=30.0, shares_m=10.0)
QUARTER_ENDS = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}


def period_end(fiscal_year: int, fiscal_quarter: int) -> str:
    month, day = QUARTER_ENDS[fiscal_quarter]
    return date(fiscal_year, month, day).isoformat()


def company(company_id, ticker, *, name=None, sector="Industrials", listing_currency="USD",
            reporting_currency=None, listed_on="2000-01-03", delisted_on=None) -> dict:
    return dict(company_id=company_id, ticker=ticker, name=name or f"{ticker.title()} plc", sector=sector,
                listing_currency=listing_currency, reporting_currency=reporting_currency or listing_currency,
                listed_on=listed_on, delisted_on=delisted_on)


def filing(company_id, fiscal_year, fiscal_quarter, published_on, **figures) -> dict:
    unknown = set(figures) - set(FIGURES)
    if unknown:
        raise TypeError(f"unknown figure(s): {', '.join(sorted(unknown))}")
    return dict(company_id=company_id, fiscal_year=fiscal_year, fiscal_quarter=fiscal_quarter,
                period_end=period_end(fiscal_year, fiscal_quarter), published_on=published_on,
                **{**FILING_DEFAULTS, **figures})


def quarters(company_id, first, count, lag_days=30, **figures) -> list[dict]:
    """`count` consecutive quarters from `first` = (year, quarter), each published `lag_days` after it ends."""
    year, quarter = first
    out = []
    for _ in range(count):
        end = date.fromisoformat(period_end(year, quarter))
        out.append(filing(company_id, year, quarter, (end + timedelta(days=lag_days)).isoformat(), **figures))
        year, quarter = (year + 1, 1) if quarter == 4 else (year, quarter + 1)
    return out


def price(company_id, day, close) -> dict:
    return dict(company_id=company_id, date=day, close=close)


def rate(day, currency, usd_per_unit) -> dict:
    return dict(date=day, currency=currency, usd_per_unit=usd_per_unit)


def fixture_db(companies=(), filings=(), prices=(), rates=()) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO companies VALUES (:company_id, :ticker, :name, :sector, :listing_currency, "
        ":reporting_currency, :listed_on, :delisted_on)", list(companies))
    ordered = sorted(filings, key=lambda f: f["published_on"])
    conn.executemany(
        f"INSERT INTO filings VALUES (?, ?, ?, ?, ?, ?, {', '.join('?' * len(FIGURES))})",
        [(n, f["company_id"], f["fiscal_year"], f["fiscal_quarter"], f["period_end"], f["published_on"],
          *[f[c] for c in FIGURES]) for n, f in enumerate(ordered, start=1)])
    conn.executemany("INSERT INTO prices VALUES (:company_id, :date, :close)", list(prices))
    conn.executemany("INSERT INTO fx_rates VALUES (:date, :currency, :usd_per_unit)", list(rates))
    conn.commit()
    return conn
