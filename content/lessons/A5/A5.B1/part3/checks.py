import re
import sqlite3
from pathlib import Path

import pandas as pd
from qcheck import CheckFailed, check, expect

COLUMNS = ["ticker", "name", "sector", "fiscal_year", "pe", "fcf_yield", "roe", "score"]
RANK_BY = ["pe", "fcf_yield", "roe"]
LOSS_MAKERS = ["ELB", "HLD", "HXR", "LDR", "SBT", "TRS"]  # no FY2025 P/E, so no score on 30 October 2026

# ---- Screener v1, verbatim from A3.P1 (part 3's reference solution), run on the market files -------------
COLUMNS_V1 = [
    "name", "sector", "currency", "price_date", "close", "market_cap_m",
    "pe", "pb", "ev_ebitda", "fcf_yield", "dividend_yield", "roe", "debt_to_equity",
]
def positive_ratio(numerator, denominator):
    """numerator / denominator where the denominator is positive; NaN where it is not, or is missing."""
    return (numerator / denominator).where(denominator > 0)

def latest_closes(prices):
    """Each ticker's close on the latest date for which it has one, indexed by ticker."""
    in_date_order = prices.sort_values(["ticker", "date"])
    return in_date_order.groupby("ticker").tail(1).set_index("ticker")[["date", "close"]]

def build_universe(folder, fiscal_year=2025):
    """The universe table: one row per security, multiples computed from statements and latest closes."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv")
    fundamentals = pd.read_csv(folder / "fundamentals.csv")
    prices = pd.read_csv(folder / "prices.csv", parse_dates=["date"])

    universe = securities.set_index("ticker")[["name", "sector", "currency"]].sort_index()
    statements = fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker").reindex(universe.index)
    latest = latest_closes(prices).reindex(universe.index)

    universe["price_date"] = latest["date"]
    universe["close"] = latest["close"]
    universe["market_cap_m"] = universe["close"] * statements["shares_m"]

    market_cap = universe["market_cap_m"]
    enterprise_value = market_cap + statements["total_debt_m"]  # no cash figure: gross debt, not net
    universe["pe"] = positive_ratio(market_cap, statements["net_income_m"])
    universe["pb"] = positive_ratio(market_cap, statements["total_equity_m"])
    universe["ev_ebitda"] = positive_ratio(enterprise_value, statements["ebitda_m"]).where(
        universe["sector"] != "Financials"
    )
    universe["fcf_yield"] = positive_ratio(statements["free_cash_flow_m"], market_cap)
    universe["dividend_yield"] = positive_ratio(statements["dividend_per_share"], universe["close"])
    universe["roe"] = positive_ratio(statements["net_income_m"], statements["total_equity_m"])
    universe["debt_to_equity"] = positive_ratio(statements["total_debt_m"], statements["total_equity_m"])

    universe.index.name = "ticker"
    return universe[COLUMNS_V1]

def sector_zscores(universe, columns, limits=(0.05, 0.95)):
    """Each column winsorised across the universe, then standardised within each sector.

    Returns a DataFrame with the universe's index and one float column per name in `columns`. NaN stays
    NaN and takes no part in any quantile, mean or standard deviation; a sector with no spread gives NaN.
    """
    values = universe[list(columns)].astype(float)
    # Quantiles skip NaN; clip(axis=1) applies each column's own bounds.
    clipped = values.clip(lower=values.quantile(limits[0]), upper=values.quantile(limits[1]), axis=1)
    by_sector = clipped.groupby(universe["sector"])
    spread = by_sector.transform("std")
    zscores = (clipped - by_sector.transform("mean")) / spread
    # One defined value gives a NaN spread; identical values a spread of exactly zero, while their mean can
    # be off in the last digit, which would make (x - mean) / 0 an infinity. Neither can measure anyone.
    return zscores.where(spread > 0)

LOWER_IS_BETTER = ["pe", "pb", "ev_ebitda", "debt_to_equity"]
HIGHER_IS_BETTER = ["fcf_yield", "dividend_yield", "roe"]
DIRECTION = pd.Series({**{metric: -1.0 for metric in LOWER_IS_BETTER}, **{metric: 1.0 for metric in HIGHER_IS_BETTER}})

def screen(universe, rank_by, *, max_pe=None, max_pb=None, max_ev_ebitda=None, max_debt_to_equity=None,
           min_fcf_yield=None, min_dividend_yield=None, min_roe=None, sectors=None, top=None,
           limits=(0.05, 0.95)):
    """The companies that pass every criterion given, ranked by their sector-relative score."""
    rank_by = list(rank_by)
    unknown = [metric for metric in rank_by if metric not in DIRECTION.index]
    if not rank_by or unknown:
        raise ValueError(f"rank_by must name one or more of {list(DIRECTION.index)}; got {rank_by!r}")

    # Scores come from the whole universe, before any criterion: a company's standing in its sector
    # must not depend on which other companies a screen happens to keep.
    signed = sector_zscores(universe, rank_by, limits) * DIRECTION[rank_by]
    score = signed.mean(axis=1, skipna=False)  # undefined on any metric: no score at all

    keep = pd.Series(True, index=universe.index)
    for metric, limit in [("pe", max_pe), ("pb", max_pb), ("ev_ebitda", max_ev_ebitda),
                          ("debt_to_equity", max_debt_to_equity)]:
        if limit is not None:
            keep &= universe[metric] <= limit  # NaN <= limit is False: undefined never passes
    for metric, limit in [("fcf_yield", min_fcf_yield), ("dividend_yield", min_dividend_yield), ("roe", min_roe)]:
        if limit is not None:
            keep &= universe[metric] >= limit
    if sectors is not None:
        keep &= universe["sector"].isin(list(sectors))

    result = universe.loc[keep, ["name", "sector", *rank_by]].assign(score=score[keep])
    # Highest score first, ties by ticker; companies with no score last, by ticker.
    result = result.sort_values(["score", "ticker"], ascending=[False, True], na_position="last")
    return result if top is None else result.head(top)


# ---- The reference for any day: written independently of the solution, from the source tables only -------
# A company is identified by the ticker it uses today; `lineage` walks each change backwards, and every
# ticker's period is [since, until). Each metric is winsorised and standardised in its own block.
LINEAGE = """
WITH RECURSIVE lineage (company, ticker, until) AS (
    SELECT s.ticker, s.ticker, '9999-12-31'
    FROM securities AS s
    WHERE NOT EXISTS (SELECT 1 FROM ticker_changes AS c WHERE c.old_ticker = s.ticker)
    UNION ALL
    SELECT l.company, c.old_ticker, c.effective
    FROM lineage AS l
    JOIN ticker_changes AS c ON c.new_ticker = l.ticker AND c.effective < l.until
),
periods AS (
    SELECT l.company, l.ticker, l.until,
           COALESCE((SELECT MAX(e.until) FROM lineage AS e WHERE e.company = l.company AND e.until < l.until),
                    '0000-01-01') AS since
    FROM lineage AS l
)"""

def _bounds(metric, q):
    """The q-quantile of one metric, interpolated between the order statistics either side of q(n - 1)."""
    pos = f"({q} * (k.total - 1))"
    lo = f"CAST({pos} AS INTEGER)"
    return (f"(SELECT a.value + (b.value - a.value) * ({pos} - {lo}) "
            f"FROM {metric}_sorted AS a, {metric}_sorted AS b "
            f"WHERE a.i = {lo} AND b.i = MIN({lo} + 1, k.total - 1))")

def _metric(metric, direction):
    return f""",
{metric}_sorted AS (
    SELECT {metric} AS value, ROW_NUMBER() OVER (ORDER BY {metric}) - 1 AS i, COUNT(*) OVER () AS n
    FROM metrics WHERE {metric} IS NOT NULL
),
{metric}_limits AS (
    SELECT {_bounds(metric, 0.05)} AS low, {_bounds(metric, 0.95)} AS high
    FROM (SELECT COUNT(*) AS total FROM {metric}_sorted) AS k
),
{metric}_clipped AS (
    SELECT m.company, m.sector, MAX(l.low, MIN(l.high, m.{metric})) AS value
    FROM metrics AS m, {metric}_limits AS l
    WHERE m.{metric} IS NOT NULL
),
{metric}_means AS (
    SELECT sector, AVG(value) AS mean, COUNT(*) AS n FROM {metric}_clipped GROUP BY sector
),
{metric}_spread AS (
    SELECT c.sector, sqrt(SUM((c.value - a.mean) * (c.value - a.mean)) / (a.n - 1)) AS sd
    FROM {metric}_clipped AS c JOIN {metric}_means AS a ON a.sector = c.sector
    WHERE a.n > 1
    GROUP BY c.sector
),
{metric}_z AS (
    SELECT c.company, {direction} * (c.value - a.mean) / d.sd AS z
    FROM {metric}_clipped AS c
    JOIN {metric}_means AS a ON a.sector = c.sector
    JOIN {metric}_spread AS d ON d.sector = c.sector
    WHERE d.sd > 0
)"""

SCREEN = LINEAGE + """,
day AS (SELECT as_of FROM parameters),
closes AS (
    SELECT pr.company, p.close, ROW_NUMBER() OVER (PARTITION BY pr.company ORDER BY p.date DESC) AS newest
    FROM prices AS p
    JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
    WHERE p.date <= (SELECT as_of FROM day)
),
documents AS (
    SELECT pr.company, f.*,
           ROW_NUMBER() OVER (PARTITION BY pr.company ORDER BY f.fiscal_year DESC, f.received_on DESC) AS newest
    FROM filings AS f
    JOIN periods AS pr ON pr.ticker = f.ticker AND pr.since <= f.received_on AND f.received_on < pr.until
    WHERE f.received_on <= (SELECT as_of FROM day)
),
metrics AS (
    SELECT pr.company, pr.ticker, s.name, s.sector, d.fiscal_year,
           CASE WHEN d.net_income_m > 0 THEN c.close * d.shares_m / d.net_income_m END AS pe,
           CASE WHEN c.close * d.shares_m > 0 THEN d.free_cash_flow_m / (c.close * d.shares_m) END AS fcf_yield,
           CASE WHEN d.total_equity_m > 0 THEN d.net_income_m / d.total_equity_m END AS roe
    FROM periods AS pr
    JOIN securities AS s ON s.ticker = pr.company
    LEFT JOIN closes AS c ON c.company = pr.company AND c.newest = 1
    LEFT JOIN documents AS d ON d.company = pr.company AND d.newest = 1
    WHERE pr.since <= (SELECT as_of FROM day) AND (SELECT as_of FROM day) < pr.until
)""" + _metric("pe", -1.0) + _metric("fcf_yield", 1.0) + _metric("roe", 1.0) + """,
scored AS (
    SELECT m.*, (zp.z + zf.z + zr.z) / 3.0 AS score
    FROM metrics AS m
    LEFT JOIN pe_z AS zp ON zp.company = m.company
    LEFT JOIN fcf_yield_z AS zf ON zf.company = m.company
    LEFT JOIN roe_z AS zr ON zr.company = m.company
)
SELECT ticker, name, sector, fiscal_year, pe, fcf_yield, roe, score
FROM scored
ORDER BY CASE WHEN score IS NULL THEN 1 ELSE 0 END, score DESC, ticker
"""

# A ticker change the player has not seen: Verity Cloud traded as VCS until 30 August 2024.
VERITY = """
INSERT INTO securities (ticker, name, sector, currency, listed, beta)
SELECT 'VCS', 'Verity Computing', sector, currency, listed, beta FROM securities WHERE ticker = 'VRC';
INSERT INTO ticker_changes (old_ticker, new_ticker, effective, notice)
VALUES ('VCS', 'VRC', '2024-09-02', 'Verity Computing renamed Verity Cloud');
UPDATE prices SET ticker = 'VCS' WHERE ticker = 'VRC' AND date < '2024-09-02';
UPDATE transactions SET ticker = 'VCS' WHERE ticker = 'VRC' AND date < '2024-09-02';
UPDATE filings SET ticker = 'VCS' WHERE ticker = 'VRC' AND received_on < '2024-09-02';
"""
# Corran Apparel's 2025 figures restated to a loss, arriving the day after Screener v1 was run.
LATE_FILING = """
INSERT INTO filings (ticker, fiscal_year, received_on, document, revenue_m, ebitda_m, net_income_m, total_assets_m,
                     total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share)
SELECT ticker, fiscal_year, '2026-10-31', 'restatement', revenue_m, ebitda_m - 260.0, -42.5, total_assets_m - 250.0,
       total_equity_m - 250.0, total_debt_m, free_cash_flow_m - 120.0, shares_m, dividend_per_share
FROM filings WHERE ticker = 'CRA' AND fiscal_year = 2025;
"""


def as_of(day):
    return f"UPDATE parameters SET as_of = '{day}';"


def missing(value):
    return value is None or value != value


def screener_v1_rows():
    """Screener v1's ranking on the market files, as rows of the v2 result (v1 always reads FY2025)."""
    ranked = screen(build_universe("."), RANK_BY)
    rows = []
    for ticker, row in ranked.iterrows():
        values = [None if missing(row[c]) else float(row[c]) for c in ["pe", "fcf_yield", "roe", "score"]]
        rows.append((ticker, row["name"], row["sector"], 2025, *values))
    return rows


def result_rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the screen.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(
            f"Your screen's columns are ({', '.join(s.result.columns)}); the specification asks for "
            f"({', '.join(COLUMNS)}), in that order."
        )
    return s.result.rows


def parameters_untouched(s):
    if s.query("SELECT * FROM parameters").rows != s.query("SELECT * FROM parameters", fresh=True).rows:
        raise CheckFailed(
            "Your script changes `parameters`. Do that while you explore, then take it out: the answer must be for the "
            "day the table holds, and the checks change it themselves to ask about other days."
        )


def shaped(s):
    return s.result is not None and [c.lower() for c in s.result.columns] == COLUMNS


def tables_read(s, sql):
    """Every table the query reads, directly or through views, as SQLite's authorizer reports them."""
    seen = set()

    def authorizer(action, table, *_):
        if action == sqlite3.SQLITE_READ and table:
            seen.add(table.lower())
        return sqlite3.SQLITE_OK

    s.db.set_authorizer(authorizer)
    try:
        s.db.execute("EXPLAIN " + sql).fetchall()
    except sqlite3.Error as error:
        raise CheckFailed(f"I could not prepare your screen: {error}") from None
    finally:
        # Put back the workstation's rule: no database may be attached to the player's connection.
        s.db.set_authorizer(lambda action, *_: sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK)
    return seen


def final_query(s):
    if not s.statements:
        raise CheckFailed("Your script has no statements to run.")
    last = re.sub(r"--[^\n]*|/\*.*?\*/", " ", s.statements[-1], flags=re.S).strip()
    if not last.lower().startswith(("select", "with")):
        raise CheckFailed(f"Your script's last statement should be the screen, but it is `{last.splitlines()[0][:60]}`.")
    return last


# ------------------------------------------------------------------------------------------------- checks


@check(
    "One row per company, best score first, ties by ticker, unscored last",
    concept="sql.window_ranking",
    feedback="Sort by the score, highest first, then by ticker; the companies with no score come after all the "
    "scored ones, in ticker order. SQLite puts NULL first in an ascending sort and last in a descending one; "
    "say what you mean with `score IS NULL` as the first sort key, or `NULLS LAST`.",
)
def shape_and_order(s):
    rows = result_rows(s)
    parameters_untouched(s)
    expect.equal(len(rows), 60, what="the number of companies in the screen")
    expect.equal(len({row[0] for row in rows}), 60, what="the number of different tickers in the screen")
    scored = [row for row in rows if row[7] is not None]
    unscored = [row for row in rows if row[7] is None]
    if rows != scored + unscored:
        raise CheckFailed("A company with no score appears before a company with one. Unscored companies come last.")
    if [(-r[7], r[0]) for r in scored] != sorted((-r[7], r[0]) for r in scored):
        raise CheckFailed("The scored companies are not in order of score, highest first, with equal scores by ticker.")
    if [r[0] for r in unscored] != sorted(r[0] for r in unscored):
        raise CheckFailed("The companies with no score are not in ticker order.")


@check(
    "On 30 October 2026, the same ranking as Screener v1, score for score",
    concept="sql.ctes",
    feedback="Screener v1 ran A3.P1's `screen(build_universe(\".\"), [\"pe\", \"fcf_yield\", \"roe\"])` on the same "
    "prices and accounts. Compare one stage at a time: the metrics (undefined without positive earnings, market "
    "capitalisation or equity), the 5th and 95th percentiles across the universe by linear interpolation, the "
    "sector mean and sample standard deviation (n - 1) of the winsorised values, the signed average.",
)
def agrees_with_v1(s):
    result_rows(s)
    s.expect_result(rows=screener_v1_rows(), columns=COLUMNS, ordered=True, tol=1e-9)


@check(
    "Companies without a score on 30 October 2026: the six loss-makers, in ticker order",
    category="edge",
    concept="sql.conditional_aggregation",
    feedback="A loss-maker has no P/E, so it has no z-score for P/E, so it has no score: an average of the "
    "z-scores that exist would rank it on two metrics against companies ranked on three. Count the z-scores "
    "each company has, and score only those with all three.",
)
def unscored(s):
    rows = result_rows(s)
    found = [row[0] for row in rows if row[7] is None]
    expect.equal(found, LOSS_MAKERS, what="the tickers with no score, in order")
    if any(row[4] is not None for row in rows if row[0] in LOSS_MAKERS):
        raise CheckFailed("A loss-maker has a P/E in your screen. P/E is defined only for positive earnings.")


@check(
    "The screen reads the research database, not the legacy tables",
    concept="sql.query_plans",
    feedback="The point of the research database is that every figure in it carries the day it became known. "
    "The legacy `fundamentals` table holds only today's figures, and `prices` and `filings` know only tickers: "
    "read `price_history`, `fundamentals_pit`, `ticker_history` and `security_master`.",
)
def reads_research_tables(s):
    found = tables_read(s, final_query(s))
    legacy = sorted(found & {"fundamentals", "filings", "prices"})
    if legacy:
        raise CheckFailed(f"Your screen reads {', '.join(legacy)}, directly or through a view. It should read only the research tables.")
    missing_tables = sorted({"price_history", "fundamentals_pit", "ticker_history"} - found)
    if missing_tables:
        raise CheckFailed(f"Your screen does not read {', '.join(missing_tables)}.")


@check(
    "Asked about 31 October 2025, it gives that day's answer",
    concept="sql.point_in_time",
    feedback="On 31 October 2025 every company's newest accounts were for 2024, Kimber's as first reported, and "
    "each price is the last close on or before the day. The universe, the percentiles, the sector statistics and "
    "the ranks are all recomputed from what was known then; only the day in `parameters` changes.",
)
def earlier_day(s):
    result_rows(s)
    s.expect_rerun(as_of("2025-10-31"), SCREEN, ordered=True, tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden question asks about a day between an annual report and its restatement. The screen must "
    "use the figures as they stood on that day, not the restated ones the firm received later: the legacy table "
    "and any 'latest version' shortcut answer with figures nobody had yet.",
)
def restated_later(s):
    if not shaped(s):
        return
    s.expect_rerun(as_of("2026-06-30"), SCREEN, ordered=True, tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden archive holds a document that arrived the day after the day asked about. It must not "
    "change that day's answer at all, and it must change the answer for any day from its arrival onwards, "
    "including a day that is not a business day.",
)
def arrived_next_day(s):
    if not shaped(s):
        return
    s.expect_rerun(LATE_FILING, SCREEN, ordered=True, tol=1e-9)
    s.expect_rerun(LATE_FILING + as_of("2026-11-01"), SCREEN, ordered=True, tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden question asks about a day in the reporting season, when some companies had published "
    "the year's accounts and others had not. Each company is measured on its own newest accounts as of the day, "
    "so the universe mixes fiscal years, and the percentiles and sector statistics are taken over that mix.",
)
def reporting_season(s):
    if not shaped(s):
        return
    s.expect_rerun(as_of("2026-03-31"), SCREEN, ordered=True, tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.security_master",
    feedback="Hidden questions ask about days when a company traded under an earlier ticker, including a change "
    "you have not seen. The screen shows the ticker in use on the day, and a company's history, figures and "
    "rank are the same whatever ticker it used.",
)
def ticker_on_the_day(s):
    if not shaped(s):
        return
    s.expect_rerun(as_of("2024-06-28"), SCREEN, ordered=True, tol=1e-9)
    s.expect_rerun(VERITY + as_of("2024-08-30"), SCREEN, ordered=True, tol=1e-9)
