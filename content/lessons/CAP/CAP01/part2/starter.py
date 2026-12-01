"""Equity screening engine (CAP01). Below: the reference solution to part 1."""

import sqlite3
from datetime import date

import pandas as pd


# ====================================================================================================
# Part 1: the point-in-time layer
# ====================================================================================================

FLOWS = ["revenue_m", "ebitda_m", "net_income_m", "free_cash_flow_m", "dividends_m"]
BALANCES = ["total_equity_m", "total_debt_m", "cash_m", "shares_m"]
FIGURES = FLOWS + BALANCES

# A view, not a table: it is computed whenever it is read, so tomorrow's filings appear in it without
# rebuilding anything. No new index is needed: the UNIQUE constraint on filings already indexes
# (company_id, fiscal_year, fiscal_quarter, published_on), the order the window function reads in, and
# the primary key of prices serves "the last close on or before the day" for each company.
PIT_LAYER = """
CREATE VIEW IF NOT EXISTS filing_versions AS
SELECT f.*,
       f.published_on AS known_from,
       LEAD(f.published_on) OVER (
           PARTITION BY f.company_id, f.fiscal_year, f.fiscal_quarter
           ORDER BY f.published_on
       ) AS known_to
FROM filings AS f;
"""


def add_pit_layer(conn: sqlite3.Connection) -> None:
    """Create the `filing_versions` view and its indexes. Safe to run more than once."""
    conn.executescript(PIT_LAYER)
    conn.commit()


def known_filings(conn: sqlite3.Connection, as_of: date) -> pd.DataFrame:
    """The version of every quarterly filing the firm held on `as_of`: one row per company and quarter."""
    query = f"""
        SELECT company_id, fiscal_year, fiscal_quarter, period_end, published_on, {", ".join(FIGURES)}
        FROM filing_versions
        WHERE known_from <= :day AND (known_to IS NULL OR known_to > :day)
        ORDER BY company_id, fiscal_year, fiscal_quarter
    """
    frame = pd.read_sql_query(query, conn, params={"day": as_of.isoformat()})
    frame["period_end"] = pd.to_datetime(frame["period_end"])
    frame["published_on"] = pd.to_datetime(frame["published_on"])
    frame[FIGURES] = frame[FIGURES].astype("float64")
    return frame


def trailing(panel: pd.DataFrame, latest: pd.Series, column: str, offsets: range) -> pd.Series:
    """Sum of `column` over the quarters `latest - k` for k in `offsets`; NaN if any is unknown or missing."""
    parts = []
    for k in offsets:
        keys = pd.MultiIndex.from_arrays([latest.index, latest.to_numpy() - k])
        parts.append(panel[column].reindex(keys).to_numpy())
    return pd.Series(pd.DataFrame(parts).T.sum(axis=1, skipna=False).to_numpy(), index=latest.index)


def listed_companies(conn: sqlite3.Connection, day: str) -> pd.DataFrame:
    """The companies listed on `day` (an ISO date), indexed by ticker, A to Z."""
    return pd.read_sql_query(
        """
        SELECT ticker, company_id, name, sector, listing_currency, reporting_currency
        FROM companies
        WHERE listed_on <= :day AND (delisted_on IS NULL OR delisted_on > :day)
        """,
        conn,
        params={"day": day},
    ).set_index("ticker").sort_index()


def last_closes(conn: sqlite3.Connection, day: str) -> pd.DataFrame:
    """Each company's last close on or before `day`, indexed by company_id."""
    return pd.read_sql_query(
        """
        SELECT p.company_id, p.date AS price_date, p.close
        FROM prices AS p
        JOIN (SELECT company_id, MAX(date) AS date FROM prices WHERE date <= :day GROUP BY company_id) AS last
          ON last.company_id = p.company_id AND last.date = p.date
        """,
        conn,
        params={"day": day},
    ).set_index("company_id")


def figures_as_known(known: pd.DataFrame) -> pd.DataFrame:
    """Per company: the latest known quarter's end, trailing flows, prior-year revenue and latest balances."""
    known = known.assign(q=known["fiscal_year"] * 4 + known["fiscal_quarter"] - 1)
    panel = known.set_index(["company_id", "q"])
    latest = known.groupby("company_id")["q"].max()
    figures = pd.DataFrame(index=latest.index)
    figures["period_end"] = panel["period_end"].reindex(pd.MultiIndex.from_arrays([latest.index, latest.to_numpy()])).to_numpy()
    for column in FLOWS:
        figures[column] = trailing(panel, latest, column, range(0, 4))
    figures["revenue_prior_m"] = trailing(panel, latest, "revenue_m", range(4, 8))
    for column in BALANCES:
        figures[column] = trailing(panel, latest, column, range(0, 1))
    return figures


def point_in_time(conn: sqlite3.Connection, as_of: date) -> pd.DataFrame:
    """Every company listed on `as_of`, with its last close and its figures as the firm knew them that day.

    Flows are trailing twelve months (the four quarters up to the latest quarter known); balances are
    those of the latest quarter known. Money is in millions of the reporting currency; the close is in
    the listing currency. Nobody is dropped: what is not known is NaN or NaT.
    """
    day = as_of.isoformat()
    out = listed_companies(conn, day)
    prices = last_closes(conn, day)
    figures = figures_as_known(known_filings(conn, as_of))
    ids = out["company_id"]
    out["price_date"] = pd.to_datetime(prices["price_date"].reindex(ids).to_numpy())
    out["close"] = prices["close"].reindex(ids).to_numpy(dtype="float64")
    out["period_end"] = pd.to_datetime(figures["period_end"].reindex(ids).to_numpy())
    for column in [*FLOWS, "revenue_prior_m", *BALANCES]:
        out[column] = figures[column].reindex(ids).to_numpy(dtype="float64")
    out["company_id"] = out["company_id"].astype("int64")
    return out


# Part 2: one currency.
# Write snapshot(conn, as_of, currency="USD") as the brief specifies.
