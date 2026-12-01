from qcheck import CheckFailed, ResultSet, check, expect

VIEWS = {
    "committee_exposure": ["client_id", "sector", "usd", "gbp", "eur", "zar", "total"],
    "committee_valuation_rank": ["quarter_end", "ticker", "sector", "fiscal_year", "pe", "sector_rank"],
    "committee_monthly_returns": ["month", "ticker", "close", "monthly_return"],
    "committee_limit_breaches": ["client_id", "ticker", "value_usd", "family_value_usd", "weight"],
    "committee_position_breaks": ["account_id", "ticker", "replayed_quantity", "book_quantity"],
}

# References, written independently of the solution and from the source tables only. A company is identified
# by the ticker it uses today; `lineage` walks each change backwards, and every ticker's period is [since, until).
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
POSITIONS = LINEAGE + """,
day AS (SELECT as_of FROM parameters),
held AS (
    SELECT t.account_id, pr.company,
           SUM(CASE t.type WHEN 'BUY' THEN t.quantity WHEN 'SELL' THEN -t.quantity END) AS quantity
    FROM transactions AS t
    JOIN periods AS pr ON pr.ticker = t.ticker AND pr.since <= t.date AND t.date < pr.until
    WHERE t.type IN ('BUY', 'SELL') AND t.date <= (SELECT as_of FROM day)
    GROUP BY t.account_id, pr.company
),
last_close AS (
    SELECT company, close FROM (
        SELECT pr.company, p.close, ROW_NUMBER() OVER (PARTITION BY pr.company ORDER BY p.date DESC) AS newest
        FROM prices AS p
        JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
        WHERE p.date <= (SELECT as_of FROM day))
    WHERE newest = 1
),
last_rate AS (
    SELECT currency, usd_per_unit FROM (
        SELECT currency, usd_per_unit, ROW_NUMBER() OVER (PARTITION BY currency ORDER BY date DESC) AS newest
        FROM fx_rates WHERE date <= (SELECT as_of FROM day))
    WHERE newest = 1
    UNION ALL SELECT 'USD', 1.0
),
valued AS (
    SELECT a.client_id, h.account_id, h.company, s.sector, s.currency,
           h.quantity * c.close * r.usd_per_unit AS value_usd
    FROM held AS h
    JOIN accounts AS a ON a.account_id = h.account_id
    JOIN securities AS s ON s.ticker = h.company
    JOIN last_close AS c ON c.company = h.company
    JOIN last_rate AS r ON r.currency = s.currency
    WHERE h.quantity <> 0
)"""
EXPOSURE = POSITIONS + """
SELECT client_id, sector,
       ROUND(SUM(CASE WHEN currency = 'USD' THEN value_usd ELSE 0 END), 2) AS usd,
       ROUND(SUM(CASE WHEN currency = 'GBP' THEN value_usd ELSE 0 END), 2) AS gbp,
       ROUND(SUM(CASE WHEN currency = 'EUR' THEN value_usd ELSE 0 END), 2) AS eur,
       ROUND(SUM(CASE WHEN currency = 'ZAR' THEN value_usd ELSE 0 END), 2) AS zar,
       ROUND(SUM(value_usd), 2) AS total
FROM valued
GROUP BY client_id, sector
"""
BREACHES = POSITIONS + """,
cash AS (
    SELECT a.client_id, SUM(t.amount * r.usd_per_unit) AS cash_usd
    FROM transactions AS t
    JOIN accounts AS a ON a.account_id = t.account_id
    JOIN last_rate AS r ON r.currency = a.currency
    WHERE t.date <= (SELECT as_of FROM day)
    GROUP BY a.client_id
),
names AS (
    SELECT client_id, company, SUM(value_usd) AS value_usd FROM valued GROUP BY client_id, company
),
families AS (
    SELECT n.client_id, SUM(n.value_usd) + (SELECT COALESCE(SUM(c.cash_usd), 0) FROM cash AS c WHERE c.client_id = n.client_id) AS family_value_usd
    FROM names AS n GROUP BY n.client_id
)
SELECT n.client_id, pr.ticker, ROUND(n.value_usd, 2) AS value_usd, ROUND(f.family_value_usd, 2) AS family_value_usd,
       ROUND(n.value_usd / f.family_value_usd, 4) AS weight
FROM names AS n
JOIN families AS f ON f.client_id = n.client_id
JOIN periods AS pr ON pr.company = n.company AND pr.since <= (SELECT as_of FROM day) AND (SELECT as_of FROM day) < pr.until
WHERE n.value_usd / f.family_value_usd > 0.10
"""
VALUATION = LINEAGE + """,
quarters (k, quarter_end) AS (
    SELECT 0, '2023-12-31'
    UNION ALL
    SELECT k + 1, date('2024-01-01', '+' || (3 * (k + 1)) || ' months', '-1 day') FROM quarters WHERE k < 40
),
asked AS (SELECT quarter_end FROM quarters WHERE quarter_end <= (SELECT as_of FROM parameters)),
closes AS (
    SELECT q.quarter_end, pr.company, p.close,
           ROW_NUMBER() OVER (PARTITION BY q.quarter_end, pr.company ORDER BY p.date DESC) AS newest
    FROM asked AS q
    JOIN prices AS p ON p.date <= q.quarter_end
    JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
),
figures AS (
    SELECT q.quarter_end, pr.company, f.fiscal_year, f.net_income_m, f.shares_m,
           ROW_NUMBER() OVER (PARTITION BY q.quarter_end, pr.company ORDER BY f.fiscal_year DESC, f.received_on DESC) AS newest
    FROM asked AS q
    JOIN filings AS f ON f.received_on <= q.quarter_end
    JOIN periods AS pr ON pr.ticker = f.ticker AND pr.since <= f.received_on AND f.received_on < pr.until
),
valued AS (
    SELECT q.quarter_end, pr.ticker, s.sector, g.fiscal_year,
           CASE WHEN g.net_income_m > 0 THEN c.close * g.shares_m / g.net_income_m END AS pe
    FROM asked AS q
    JOIN periods AS pr ON pr.since <= q.quarter_end AND q.quarter_end < pr.until
    JOIN securities AS s ON s.ticker = pr.company
    LEFT JOIN closes AS c ON c.quarter_end = q.quarter_end AND c.company = pr.company AND c.newest = 1
    LEFT JOIN figures AS g ON g.quarter_end = q.quarter_end AND g.company = pr.company AND g.newest = 1
),
ranked AS (
    SELECT quarter_end, ticker, RANK() OVER (PARTITION BY quarter_end, sector ORDER BY pe) AS sector_rank
    FROM valued WHERE pe IS NOT NULL
)
SELECT v.quarter_end, v.ticker, v.sector, v.fiscal_year, v.pe, r.sector_rank
FROM valued AS v
LEFT JOIN ranked AS r ON r.quarter_end = v.quarter_end AND r.ticker = v.ticker
"""
MONTHLY = LINEAGE + """,
dated AS (
    SELECT pr.company, p.date, p.close, substr(p.date, 1, 7) AS month,
           ROW_NUMBER() OVER (PARTITION BY pr.company, substr(p.date, 1, 7) ORDER BY p.date DESC) AS from_end
    FROM prices AS p
    JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
),
month_ends AS (
    SELECT company, month, date, close FROM dated
    WHERE from_end = 1 AND date(month || '-01', '+1 month', '-1 day') <= (SELECT as_of FROM parameters)
)
SELECT m.month, pr.ticker, m.close,
       (m.close - LAG(m.close) OVER (PARTITION BY m.company ORDER BY m.month)) / LAG(m.close) OVER (PARTITION BY m.company ORDER BY m.month) AS monthly_return
FROM month_ends AS m
JOIN periods AS pr ON pr.company = m.company AND pr.since <= m.date AND m.date < pr.until
"""
BREAKS = LINEAGE + """,
replayed AS (
    SELECT t.account_id, pr.company,
           SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) AS quantity
    FROM transactions AS t
    JOIN periods AS pr ON pr.ticker = t.ticker AND pr.since <= t.date AND t.date < pr.until
    WHERE t.type IN ('BUY', 'SELL') AND t.date <= '2026-10-30'
    GROUP BY t.account_id, pr.company
    HAVING SUM(CASE t.type WHEN 'BUY' THEN t.quantity ELSE -t.quantity END) <> 0
),
book AS (
    SELECT h.account_id, pr.company, h.quantity
    FROM holdings AS h
    JOIN periods AS pr ON pr.ticker = h.ticker AND pr.since <= '2026-10-30' AND '2026-10-30' < pr.until
)
SELECT account_id, company AS ticker, quantity AS replayed_quantity, NULL AS book_quantity FROM replayed AS r
WHERE NOT EXISTS (SELECT 1 FROM book AS b WHERE b.account_id = r.account_id AND b.company = r.company)
UNION ALL
SELECT account_id, company, NULL, quantity FROM book AS b
WHERE NOT EXISTS (SELECT 1 FROM replayed AS r WHERE r.account_id = b.account_id AND r.company = b.company)
UNION ALL
SELECT r.account_id, r.company, r.quantity, b.quantity FROM replayed AS r
JOIN book AS b ON b.account_id = r.account_id AND b.company = r.company
WHERE r.quantity <> b.quantity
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
# Kimber's 2025 figures restated to a loss, arriving the day after the June quarter end.
LATE_FILING = """
INSERT INTO filings (ticker, fiscal_year, received_on, document, revenue_m, ebitda_m, net_income_m, total_assets_m,
                     total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share)
SELECT ticker, fiscal_year, '2026-07-01', 'restatement', revenue_m, ebitda_m - 300.0, -24.4, total_assets_m - 301.0,
       total_equity_m - 301.0, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share
FROM filings WHERE ticker = 'KMP' AND fiscal_year = 2025;
"""
# A purchase the trade loader never booked, and a position the book holds that no trade explains.
UNBOOKED = """
DELETE FROM transactions
WHERE transaction_id = (SELECT MIN(transaction_id) FROM transactions WHERE ticker = 'ARD' AND type = 'BUY'
                        AND account_id IN (SELECT account_id FROM holdings WHERE ticker = 'ARDM'));
INSERT INTO holdings (account_id, ticker, quantity, average_cost, market_value) VALUES ('ACC0001', 'RVD', 2500, 60.0, 150000.0);
"""

# Worked out with pandas from the market files, independently of SQL: the Vale Charitable Foundation's (C001) holdings on
# 30 September 2026, rebuilt from its trades, valued at that day's closes and rates; its cash is 92,874.79.
C001_BREACHES = [
    ("C001", "FLM", 512694.74, 1646653.91, 0.3114),
    ("C001", "CFA", 387807.99, 1646653.91, 0.2355),
    ("C001", "QWL", 295042.94, 1646653.91, 0.1792),
    ("C001", "GWC", 182827.63, 1646653.91, 0.111),
    ("C001", "LWO", 175405.82, 1646653.91, 0.1065),
]


def as_of(day):
    return f"UPDATE parameters SET as_of = '{day}';"


def columns_of(s, view):
    return [row[1].lower() for row in s.query(f"PRAGMA table_info({view})").rows]


def view_result(s, view):
    """The view's rows as a ResultSet, or a failure that says what is missing."""
    found = columns_of(s, view)
    if not found:
        raise CheckFailed(f"There is no view called `{view}`.")
    if found != VIEWS[view]:
        raise CheckFailed(f"This check needs `{view}` with the specified columns first; the check on the views explains what is wrong.")
    try:
        return s.query(f"SELECT * FROM {view}")
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`SELECT * FROM {view}` failed: {error}") from None


def expect_view(s, view, reference):
    """The view, on the data as given, must hold the reference's rows (row order is not part of a view)."""
    saved = s.result
    s.result = view_result(s, view)
    try:
        s.expect_result(reference)
    except CheckFailed as failure:
        raise CheckFailed(f"`{view}`: {failure}") from None
    finally:
        s.result = saved


def expect_view_rerun(s, view, changes, reference):
    """The whole script, load included, run again on changed sources; then the view must match the reference.

    This is `s.expect_rerun` with a larger time budget: the view's own query is part of the timed rerun.
    """
    saved_statements, saved_result = s.statements, s.result
    s.statements = [*saved_statements, f"SELECT * FROM {view}"]
    try:
        s.result = s.rerun(changes, seconds=5)
        s.expect_result(reference, fresh=False, against=changes)
    finally:
        s.statements, s.result = saved_statements, saved_result


def parameters_untouched(s):
    if s.query("SELECT * FROM parameters").rows != s.query("SELECT * FROM parameters", fresh=True).rows:
        raise CheckFailed(
            "Your script changes `parameters`. Do that while you explore, then take it out: the answer must be for the "
            "day the table holds, and the checks change it themselves to ask about other days."
        )


def shaped(s, *views):
    return all(columns_of(s, view) == VIEWS[view] for view in views)


# ------------------------------------------------------------------------------------------------- checks


@check(
    "The five views exist, with exactly the specified columns",
    concept="sql.ctes",
    feedback="Each answer is saved as a view, so that the pack can be asked again next quarter without anyone "
    "retyping a query. `CREATE VIEW name AS ...` with the columns named and ordered as specified.",
)
def views(s):
    parameters_untouched(s)
    for view, wanted in VIEWS.items():
        found = columns_of(s, view)
        expect.true(found, f"There is no view called `{view}`.")
        if found != wanted:
            raise CheckFailed(f"`{view}` has the columns ({', '.join(found)}); the specification asks for ({', '.join(wanted)}), in that order.")


@check(
    "Exposure by sector and listing currency for each family, 30 September 2026",
    concept="sql.conditional_aggregation",
    feedback="Positions are rebuilt from the trades up to the day, each trade translated to its company on its "
    "own date; each is valued at its last close on or before the day and converted at its currency's last rate "
    "on or before the day (a dollar at 1.0). One row per family and sector; each currency column sums only its "
    "own securities, with 0.0 where there are none. Round each column, not each position.",
)
def exposure(s):
    expect_view(s, "committee_exposure", EXPOSURE)


@check(
    "Each company's rank in its sector on P/E at every quarter end, on what was known then",
    concept="sql.window_ranking",
    feedback="For each calendar quarter end from 31 December 2023 to the day: the last close on or before it, and "
    "the newest fiscal year whose figures had arrived by it, as they stood then. P/E is defined only for positive "
    "earnings. Rank with RANK() within the quarter end and sector, lowest P/E first; a company without a P/E has "
    "no rank and takes no place from those that have one. SQLite sorts NULL first.",
)
def valuation_rank(s):
    expect_view(s, "committee_valuation_rank", VALUATION)


@check(
    "Month-on-month returns for every company, across its ticker changes",
    concept="sql.lag_lead",
    feedback="For each company, each completed month's last close, and the simple return from the previous "
    "month's last close: `close / LAG(close) - 1`, partitioned by the company, not the ticker, so that Arden's "
    "history runs straight through its changes. The first month has no return. A month counts once its last "
    "calendar day is on or before the day in `parameters`.",
)
def monthly_returns(s):
    expect_view(s, "committee_monthly_returns", MONTHLY)


@check(
    "Single-name breaches: the Vale Charitable Foundation, worked out by hand, and every family",
    concept="fin.portfolio_weights",
    feedback="A family's value is all its positions in US dollars plus its cash: every amount booked up to the "
    "day, in each account's currency, converted at the day's rate. A name's weight is its value across all the "
    "family's accounts divided by that total. List a name only when its weight is above 0.10.",
)
def limit_breaches(s):
    result = view_result(s, "committee_limit_breaches")
    saved = s.result
    s.result = ResultSet(result.columns, [row for row in result.rows if row[0] == "C001"])
    try:
        s.expect_result(rows=C001_BREACHES, columns=VIEWS["committee_limit_breaches"])
    except CheckFailed as failure:
        raise CheckFailed(f"The Vale Charitable Foundation (C001): {failure}") from None
    finally:
        s.result = saved
    expect_view(s, "committee_limit_breaches", BREACHES)


@check(
    "The positions control: the replayed book agrees with the holdings book",
    concept="sql.reconciliation",
    feedback="Rebuild every position from all the trades and compare it with `holdings`, which records positions "
    "at the close of 30 October 2026: a row for a position only one side has, or for different quantities. "
    "Translate the trades' tickers on their own dates: Arden's early trades carry AHL and ARD. On the firm's data "
    "the list is empty, and a control that should return nothing is an assertion written in SQL.",
)
def position_control(s):
    result = view_result(s, "committee_position_breaks")
    if result.rows:
        raise CheckFailed(
            f"`committee_position_breaks` reports {len(result.rows)} break(s), for example {tuple(result.rows[0])}, but "
            "the book is rebuilt from these very trades and agrees with them. Look at which trades your replay misses."
        )


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="sql.point_in_time",
    feedback="Hidden questions ask the pack about other days, including one that is not a business day. Every "
    "view must take its day from `parameters`: the positions, closes and rates on or before it, the quarter "
    "ends and completed months up to it, and the tickers in use on it. Nothing may be fixed to 30 September.",
)
def other_days(s):
    if not shaped(s, *VIEWS):
        return
    for view, reference in [("committee_exposure", EXPOSURE), ("committee_valuation_rank", VALUATION),
                            ("committee_limit_breaches", BREACHES), ("committee_monthly_returns", MONTHLY)]:
        expect_view_rerun(s, view, as_of("2025-06-30"), reference)
    expect_view_rerun(s, "committee_exposure", as_of("2026-05-31"), EXPOSURE)
    expect_view_rerun(s, "committee_monthly_returns", as_of("2026-05-31"), MONTHLY)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="A hidden archive holds a restatement that arrived the day after a quarter end. The rank at that "
    "quarter end must use the figures as they stood on it; the next quarter end must use the restatement. A "
    "document counts from the day it arrived, never before.",
)
def late_restatement(s):
    if not shaped(s, "committee_valuation_rank"):
        return
    expect_view_rerun(s, "committee_valuation_rank", LATE_FILING, VALUATION)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.security_master",
    feedback="Hidden sources hold a ticker change you have not seen, for another company. Positions, returns and "
    "the control must all translate a ticker into a company with the date of the row, for any company in "
    "`ticker_changes`: a return series must not break at the change, and the control must stay empty.",
)
def another_ticker_change(s):
    if not shaped(s, "committee_exposure", "committee_monthly_returns", "committee_position_breaks"):
        return
    expect_view_rerun(s, "committee_monthly_returns", VERITY, MONTHLY)
    expect_view_rerun(s, "committee_exposure", VERITY, EXPOSURE)
    expect_view_rerun(s, "committee_position_breaks", VERITY, BREAKS)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.reconciliation",
    feedback="Hidden sources hold a purchase that was never booked and a position in the book that no trade "
    "explains. The control must report each of them, once, with the quantity on each side and an empty "
    "quantity on the side that has none.",
)
def control_finds_breaks(s):
    if not shaped(s, "committee_position_breaks"):
        return
    expect_view_rerun(s, "committee_position_breaks", UNBOOKED, BREAKS)
