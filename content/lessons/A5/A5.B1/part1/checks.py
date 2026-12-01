import re
import sqlite3

from qcheck import CheckFailed, ResultSet, check, expect, short

SPEC = {
    "security_master": ["security_id", "name", "sector", "currency", "listed"],
    "ticker_history": ["security_id", "ticker", "valid_from", "valid_to"],
    "price_history": ["security_id", "date", "close", "volume"],
    "fundamentals_pit": [
        "security_id", "fiscal_year", "basis", "known_from", "known_to", "revenue_m", "ebitda_m", "net_income_m",
        "total_assets_m", "total_equity_m", "total_debt_m", "free_cash_flow_m", "shares_m", "dividend_per_share",
    ],
}
FIGURES = SPEC["fundamentals_pit"][5:]
LOOKUP_COLUMNS = ["ticker", "name", "sector", "price_date", "close", "fiscal_year", "basis", "net_income_m"]

# Written independently of the solution, from the source tables only. A company is identified by the ticker
# it uses today; `lineage` walks each change backwards, and every ticker's period is [since, until).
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

LOOKUP = LINEAGE + """,
day AS (SELECT as_of FROM parameters),
closes AS (
    SELECT pr.company, p.date, p.close,
           ROW_NUMBER() OVER (PARTITION BY pr.company ORDER BY p.date DESC) AS newest
    FROM prices AS p
    JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
    WHERE p.date <= (SELECT as_of FROM day)
),
documents AS (
    SELECT pr.company, f.fiscal_year, f.received_on, f.net_income_m,
           ROW_NUMBER() OVER (PARTITION BY pr.company, f.fiscal_year ORDER BY f.received_on) AS version
    FROM filings AS f
    JOIN periods AS pr ON pr.ticker = f.ticker AND pr.since <= f.received_on AND f.received_on < pr.until
    WHERE f.received_on <= (SELECT as_of FROM day)
),
known AS (
    SELECT company, fiscal_year, version, net_income_m,
           ROW_NUMBER() OVER (PARTITION BY company ORDER BY fiscal_year DESC, received_on DESC) AS newest
    FROM documents
)
SELECT pr.ticker AS ticker, s.name AS name, s.sector AS sector, c.date AS price_date, c.close AS close,
       k.fiscal_year AS fiscal_year,
       CASE WHEN k.version = 1 THEN 'as_reported' WHEN k.version > 1 THEN 'restated' END AS basis,
       k.net_income_m AS net_income_m
FROM periods AS pr
JOIN securities AS s ON s.ticker = pr.company
LEFT JOIN closes AS c ON c.company = pr.company AND c.newest = 1
LEFT JOIN known AS k ON k.company = pr.company AND k.newest = 1
WHERE pr.since <= (SELECT as_of FROM day) AND (SELECT as_of FROM day) < pr.until
ORDER BY pr.ticker
"""

# Every close, by the company's ticker today.
SOURCE_PRICES = LINEAGE + """
SELECT pr.company, p.date, p.close, p.volume
FROM prices AS p
JOIN periods AS pr ON pr.ticker = p.ticker AND pr.since <= p.date AND p.date < pr.until
"""

# Every version of every company's figures, by the company's ticker today.
SOURCE_VERSIONS = LINEAGE + """,
documents AS (
    SELECT pr.company, f.*,
           ROW_NUMBER() OVER (PARTITION BY pr.company, f.fiscal_year ORDER BY f.received_on) AS version,
           (SELECT MIN(g.received_on) FROM filings AS g
            JOIN periods AS gp ON gp.ticker = g.ticker AND gp.since <= g.received_on AND g.received_on < gp.until
            WHERE gp.company = pr.company AND g.fiscal_year = f.fiscal_year AND g.received_on > f.received_on) AS next_on
    FROM filings AS f
    JOIN periods AS pr ON pr.ticker = f.ticker AND pr.since <= f.received_on AND f.received_on < pr.until
)
SELECT company, fiscal_year, CASE WHEN version = 1 THEN 'as_reported' ELSE 'restated' END, received_on, next_on,
       revenue_m, ebitda_m, net_income_m, total_assets_m, total_equity_m, total_debt_m, free_cash_flow_m,
       shares_m, dividend_per_share
FROM documents
"""

# Worked out by hand from the sources for 24 April 2025, the day the committee approved Kimber: Arden traded
# as ARD; Kimber's 2024 figure was the 341.95 reported in March, not the 303.31 of November; Queensway's 2024
# report did not arrive until 30 April, so its newest year was still 2023.
BY_HAND = {
    "ARD": ("ARD", "Arden Motors", "Consumer Discretionary", "2025-04-24", 76.97, 2024, "as_reported", 44.87),
    "GRB": ("GRB", "Garrowby Bank", "Financials", "2025-04-24", 11.86, 2024, "as_reported", 5041.6),
    "KMP": ("KMP", "Kimber Paper", "Materials", "2025-04-24", 34.35, 2024, "as_reported", 341.95),
    "QWL": ("QWL", "Queensway Land", "Real Estate", "2025-04-24", 5.79, 2023, "as_reported", 1762.8),
}

# A second change the player has not seen: Verity Cloud traded as VCS until 30 August 2024.
VERITY = """
INSERT INTO securities (ticker, name, sector, currency, listed, beta)
SELECT 'VCS', 'Verity Computing', sector, currency, listed, beta FROM securities WHERE ticker = 'VRC';
INSERT INTO ticker_changes (old_ticker, new_ticker, effective, notice)
VALUES ('VCS', 'VRC', '2024-09-02', 'Verity Computing renamed Verity Cloud');
UPDATE prices SET ticker = 'VCS' WHERE ticker = 'VRC' AND date < '2024-09-02';
UPDATE transactions SET ticker = 'VCS' WHERE ticker = 'VRC' AND date < '2024-09-02';
UPDATE filings SET ticker = 'VCS' WHERE ticker = 'VRC' AND received_on < '2024-09-02';
"""
# A restatement of Garrowby's 2024 figures that arrives the day after the committee.
LATE_FILING = """
INSERT INTO filings (ticker, fiscal_year, received_on, document, revenue_m, ebitda_m, net_income_m, total_assets_m,
                     total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share)
SELECT ticker, fiscal_year, '2025-04-25', 'restatement', revenue_m, ebitda_m, 4410.25, total_assets_m,
       total_equity_m - 631.35, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share
FROM filings WHERE ticker = 'GRB' AND fiscal_year = 2024;
"""

# The source tables, summarised so that any change to them shows.
SOURCES = {
    "prices": "SELECT ticker, COUNT(*), TOTAL(close), TOTAL(volume) FROM prices GROUP BY ticker ORDER BY ticker",
    "filings": "SELECT * FROM filings ORDER BY filing_id",
    "securities": "SELECT * FROM securities ORDER BY ticker",
    "ticker_changes": "SELECT * FROM ticker_changes ORDER BY old_ticker, effective",
    "transactions": "SELECT ticker, type, COUNT(*), TOTAL(quantity), TOTAL(amount) FROM transactions GROUP BY ticker, type ORDER BY ticker, type",
    "holdings": "SELECT * FROM holdings ORDER BY account_id, ticker",
    "fundamentals": "SELECT * FROM fundamentals ORDER BY ticker, fiscal_year",
}

TOO_STRICT = (
    "The specification allows this, so a design that refuses it is stricter than the rules. A key on the "
    "security and fiscal year alone leaves no room for a restatement; a ticker that must be unique for ever "
    "leaves no room for a ticker to pass to another company."
)


def as_of(day):
    return f"UPDATE parameters SET as_of = '{day}';"


class Trial:
    """Writes made by a check, inside a savepoint that is always rolled back."""

    def __init__(self, s):
        if s.db is None:
            raise CheckFailed("Your script did not leave a database to inspect.")
        self.db = s.db

    def __enter__(self):
        self.db.execute("SAVEPOINT check_trial")
        return self

    def __exit__(self, *exc):
        self.db.execute("ROLLBACK TO check_trial")
        self.db.execute("RELEASE check_trial")
        return False

    def run(self, sql, params=()):
        try:
            self.db.execute(sql, params)
            return None
        except sqlite3.Error as error:
            return str(error)

    def rows(self, sql, params=()):
        try:
            return [tuple(row) for row in self.db.execute(sql, params).fetchall()]
        except sqlite3.Error as error:
            raise CheckFailed(f"I could not read your tables ({error}). Are they named as specified?") from None

    def accepted(self, sql, params, what):
        error = self.run(sql, params)
        if error is not None:
            raise CheckFailed(f"{what} should be accepted, but the database refused it: {error}. {TOO_STRICT}")

    def refused(self, sql, params, what, why):
        error = self.run(sql, params)
        if error is None:
            raise CheckFailed(f"{what} was accepted. {why}")
        if "no such table" in error or "no such column" in error or "has no column" in error:
            raise CheckFailed(f"I could not test your design: {error}. Are the tables and columns named as specified?")


def columns_of(s, table):
    return [row[1].lower() for row in s.query(f"PRAGMA table_info({table})").rows]


def require_tables(s):
    for table, wanted in SPEC.items():
        if columns_of(s, table) != wanted:
            raise CheckFailed(f"This check needs `{table}` as specified first; the check on the tables explains what is wrong.")


def company_ids(s):
    """{today's ticker: security_id} from the player's ticker_history."""
    rows = s.query("SELECT ticker, security_id FROM ticker_history WHERE valid_to IS NULL").rows
    ids = {ticker: security_id for ticker, security_id in rows}
    for ticker in ("ALD", "ARDM", "KMP"):
        if ticker not in ids:
            raise CheckFailed(f"`ticker_history` has no current period for {ticker}, so this check cannot find the company. Load the tickers first.")
    return ids


def parameters_untouched(s):
    if s.query("SELECT * FROM parameters").rows != s.query("SELECT * FROM parameters", fresh=True).rows:
        raise CheckFailed(
            "Your script changes `parameters`. Do that while you explore, then take it out: the answer must be for the "
            "day the table holds, and the checks change it themselves to ask about other days."
        )


def final_query(s):
    if not s.statements:
        raise CheckFailed("Your script has no statements to run.")
    last = re.sub(r"--[^\n]*|/\*.*?\*/", " ", s.statements[-1], flags=re.S).strip()
    if last.lower().startswith("explain"):
        raise CheckFailed(
            "Your script ends with EXPLAIN QUERY PLAN, so its result is the plan, not the rows. Use EXPLAIN while "
            "you work, then make the last statement the lookup itself: the checks read its plan for you."
        )
    if not last.lower().startswith(("select", "with")):
        raise CheckFailed(f"Your script's last statement should be the as-at lookup, but it is `{last.splitlines()[0][:60]}`.")
    return last


def plan_steps(s, sql):
    """(verb, table, detail) for every SCAN and SEARCH in the plan, aliases resolved to their tables."""
    known = {row[0].lower() for row in s.query("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')").rows}
    names = {name: name for name in known}
    text = re.sub(r"'(?:''|[^'])*'", " ", re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S))
    for match in re.finditer(r"\b(?=(\w+)\s+(?:as\s+)?(\w+))", text, flags=re.I):
        table, alias = match.group(1).lower(), match.group(2).lower()
        if table in known:
            names.setdefault(alias, table)
    try:
        plan = s.plan(sql)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"I could not read the plan of `{sql.split(chr(10))[0][:60]}...`: {error}") from None
    found = []
    for line in plan.splitlines():
        step = re.match(r"\s*(SCAN|SEARCH)\s+(\S+)(.*)", line)
        if step:
            found.append((step.group(1), names.get(step.group(2).lower(), step.group(2).lower()), line.strip()))
    return found


def narrowed_by(detail):
    """The columns an index search narrows by: the last parentheses of a plan step."""
    found = re.findall(r"\(([^()]*)\)", detail)
    return found[-1] if found else ""


def lookup_rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the as-at lookup.")
    if [c.lower() for c in s.result.columns] != LOOKUP_COLUMNS:
        raise CheckFailed(
            f"Your lookup's columns are ({', '.join(s.result.columns)}); the specification asks for "
            f"({', '.join(LOOKUP_COLUMNS)}), in that order."
        )
    return s.result.rows


def shaped(s):
    return s.result is not None and [c.lower() for c in s.result.columns] == LOOKUP_COLUMNS


# ------------------------------------------------------------------------------------------------- checks


@check(
    "The four tables have exactly the specified columns",
    concept="sql.normal_forms",
    feedback="Each fact lives in one place: name, sector, currency and listing date belong to the company "
    "(`security_master`); a ticker belongs to a period of a company's life (`ticker_history`); a close to a "
    "company and a day; a set of figures to a company, a fiscal year and the day it became known.",
)
def tables(s):
    for table, wanted in SPEC.items():
        found = columns_of(s, table)
        expect.true(found, f"There is no table called `{table}`.")
        if found != wanted:
            raise CheckFailed(f"`{table}` has the columns ({', '.join(found)}); the specification asks for ({', '.join(wanted)}), in that order.")


@check(
    "One row per company, and Arden's three tickers in one history",
    concept="sql.security_master",
    feedback="The legacy `securities` table has a row for every ticker the vendor ever sent, so a company whose "
    "ticker changed appears more than once. A ticker that a change replaced (`ticker_changes.old_ticker`) is "
    "not a company. Walk each company's changes backwards from today's ticker: a company may have changed "
    "more than once, and each period ends on the day the next begins.",
)
def master_and_tickers(s):
    require_tables(s)
    count = s.query("SELECT COUNT(*) FROM security_master").rows[0][0]
    expect.equal(count, 60, what="the number of companies in security_master")
    current = company_ids(s)
    today = {row[0] for row in s.query(
        "SELECT ticker FROM securities WHERE ticker NOT IN (SELECT old_ticker FROM ticker_changes)", fresh=True).rows}
    if set(current) != today or len(current) != 60:
        stray = sorted(set(current) - today)[:3] or sorted(today - set(current))[:3]
        raise CheckFailed(
            f"The tickers in use today (valid_to NULL) should be the 60 that no change has replaced, one per company; "
            f"yours differ, for example at {', '.join(stray) or 'a duplicated ticker'}."
        )
    name = s.query("SELECT name FROM security_master WHERE security_id = ?", (current["ARDM"],)).rows
    expect.equal(name[0][0] if name else None, "Arden Motors", what="the name of the company that trades as ARDM")
    history = s.query(
        "SELECT ticker, valid_from, valid_to FROM ticker_history WHERE security_id = ? ORDER BY valid_from",
        (current["ARDM"],),
    ).rows
    wanted = [("AHL", "2014-06-06", "2024-03-04"), ("ARD", "2024-03-04", "2025-06-02"), ("ARDM", "2025-06-02", None)]
    if [tuple(row) for row in history] != wanted:
        shown = "; ".join(f"{t} from {a} to {b or 'today'}" for t, a, b in history) or "nothing"
        raise CheckFailed(
            "Arden Motors' history should be AHL from 2014-06-06 (its listing) to 2024-03-04, ARD to 2025-06-02, "
            f"then ARDM with no end. Yours is: {shown}."
        )
    expect.equal(s.query("SELECT COUNT(*) FROM ticker_history").rows[0][0], 62, what="the number of rows in ticker_history")


@check(
    "Every close is loaded once, against the company that traded under the ticker that day",
    concept="sql.reconciliation",
    feedback="A close carries the ticker in use on its date, so it belongs to whichever company used that ticker "
    "then: join on the ticker and the period, never on today's tickers. Reconcile the load with its source: the "
    "same number of rows, and the same close for each company and day. The source tables stay as they were.",
)
def prices_loaded(s):
    require_tables(s)
    tickers = {security_id: ticker for ticker, security_id in company_ids(s).items()}
    mine = {}
    for security_id, day, close, volume in s.query("SELECT security_id, date, close, volume FROM price_history").rows:
        mine[(tickers.get(security_id, f"security {security_id}"), day)] = (close, volume)
    source = {(company, day): (close, volume) for company, day, close, volume in s.query(SOURCE_PRICES, fresh=True).rows}
    expect.equal(len(mine), len(source), what="the number of closes in price_history")
    for key, value in sorted(source.items()):
        if mine.get(key) != value:
            raise CheckFailed(
                f"The {key[1]} close of the company that trades as {key[0]} today should be {value[0]} "
                f"(volume {value[1]}); in price_history it is {short(mine.get(key, ('missing',))[0])}."
            )
    for table, sql in SOURCES.items():
        if s.query(sql).rows != s.query(sql, fresh=True).rows:
            raise CheckFailed(f"`{table}` has changed. The sources are read, never written: the load copies from them.")


@check(
    "One version of the figures per document, each known until the next arrives",
    concept="sql.point_in_time",
    feedback="Each document belongs to the company whose ticker it carried on the day it arrived, and its "
    "versions are numbered per company and fiscal year in order of arrival, not per ticker: Arden's 2024 report "
    "and its restatement carry different tickers. The first version is 'as_reported'; `known_to` is the arrival "
    "of the next version of the same company and year, and NULL for the last.",
)
def fundamentals_loaded(s):
    require_tables(s)
    tickers = {security_id: ticker for ticker, security_id in company_ids(s).items()}
    rows = s.query("SELECT * FROM fundamentals_pit").rows
    names = columns_of(s, "fundamentals_pit")
    mine = {}
    for row in rows:
        record = dict(zip(names, row))
        key = (tickers.get(record["security_id"], f"security {record['security_id']}"), record["fiscal_year"], record["known_from"])
        mine[key] = (record["basis"], record["known_to"], *[record[f] for f in FIGURES])
    source = {(r[0], r[1], r[3]): (r[2], r[4], *r[5:]) for r in s.query(SOURCE_VERSIONS, fresh=True).rows}
    expect.equal(len(mine), len(source), what="the number of versions in fundamentals_pit")
    for key, value in sorted(source.items()):
        got = mine.get(key)
        if got is None:
            raise CheckFailed(f"There is no version of {key[0]}'s {key[1]} figures known from {key[2]}.")
        if got[:2] != value[:2]:
            raise CheckFailed(
                f"{key[0]}'s {key[1]} figures known from {key[2]} should have basis {value[0]!r} and known_to "
                f"{short(value[1])}; yours have {got[0]!r} and {short(got[1])}."
            )
        if any(abs(a - b) > 1e-9 for a, b in zip(got[2:], value[2:])):
            raise CheckFailed(f"{key[0]}'s {key[1]} figures known from {key[2]} are not the figures of that document.")


@check(
    "The database refuses what the rules forbid and accepts the documented procedures",
    concept="sql.constraints",
    feedback="Keys (`PRIMARY KEY`, `REFERENCES`), `NOT NULL`, `CHECK` and partial unique indexes (`CREATE UNIQUE "
    "INDEX ... WHERE valid_to IS NULL`) state the rules; `STRICT` tables refuse text where a number belongs. A "
    "change of ticker and a restatement are both 'close the current row, add a new one', and must be allowed.",
)
def rules(s):
    require_tables(s)
    ids = company_ids(s)
    ald, kmp = ids["ALD"], ids["KMP"]
    master = "INSERT INTO security_master (name, sector, currency, listed) VALUES (?, ?, ?, ?)"
    ticker = "INSERT INTO ticker_history (security_id, ticker, valid_from, valid_to) VALUES (?, ?, ?, ?)"
    close = "INSERT INTO price_history (security_id, date, close, volume) VALUES (?, ?, ?, ?)"
    version = (
        "INSERT INTO fundamentals_pit (security_id, fiscal_year, basis, known_from, known_to, revenue_m, ebitda_m, "
        "net_income_m, total_assets_m, total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share) "
        "VALUES (?, ?, ?, ?, ?, 2495.71, 622.92, ?, 2121.84, 1076.26, 279.83, 239.23, 90.099, 0.935)"
    )
    unknown = max(ids.values()) + 1000
    with Trial(s) as trial:
        trial.accepted("UPDATE ticker_history SET valid_to = '2026-11-02' WHERE security_id = ? AND valid_to IS NULL", (ald,),
                       "Closing Aldermoor's current ticker on 2026-11-02")
        trial.accepted(ticker, (ald, "ALDS", "2026-11-02", None), "Aldermoor's new ticker ALDS from 2026-11-02")
        trial.accepted(close, (ald, "2026-11-02", 41.5, 120000), "Aldermoor's close on 2026-11-02")
        trial.refused(ticker, (ald, "ALDX", "2026-11-03", None), "A second current ticker for Aldermoor",
                      "A company trades under one ticker at a time.")
        trial.accepted("UPDATE ticker_history SET valid_to = '2026-11-03' WHERE security_id = ? AND valid_to IS NULL", (kmp,),
                       "Closing Kimber's current ticker on 2026-11-03")
        trial.refused(ticker, (kmp, "ALDS", "2026-11-03", None), "Kimber taking ALDS while Aldermoor still uses it",
                      "A ticker in use names one company.")
        trial.refused(ticker, (kmp, "KMP2", "2026-11-03", "2026-11-03"), "A ticker period that ends the day it starts",
                      "A period must end after it starts.")
        trial.refused(ticker, (unknown, "ZZZ", "2026-11-03", None), "A ticker for a company that is not in the master",
                      "Every ticker belongs to a company on file.")
        trial.refused(close, (ald, "2026-11-02", 41.6, 1000), "A second close for Aldermoor on 2026-11-02",
                      "A company has one close a day.")
        trial.refused(close, (unknown, "2026-11-02", 10.0, 1000), "A close for a company that is not in the master",
                      "Every close belongs to a company on file.")
        trial.refused(close, (ald, "2026-11-03", 0.0, 1000), "A close of 0.0", "A close is positive.")
        trial.refused(close, (ald, "2026-11-03", "n/a", 1000), "A close of 'n/a'", "A close must be a number.")
        trial.refused(close, (ald, "2026-11-03", 41.0, -5), "A volume of -5", "A volume is never negative.")
        trial.refused(master, ("Zephyr Cables", "Industrials", "CHF", "2026-01-05"), "A company quoted in CHF",
                      "The firm's currencies are USD, GBP, EUR and ZAR.")
        trial.refused(master, (None, "Industrials", "USD", "2026-01-05"), "A company with no name", "Every column of the master is required.")
    with Trial(s) as trial:
        trial.accepted("UPDATE fundamentals_pit SET known_to = '2026-12-01' WHERE security_id = ? AND fiscal_year = 2025 AND known_to IS NULL",
                       (kmp,), "Closing Kimber's current 2025 version on 2026-12-01")
        trial.accepted(version, (kmp, 2025, "restated", "2026-12-01", None, 251.4), "Kimber's restated 2025 figures, known from 2026-12-01")
        trial.refused(version, (kmp, 2025, "restated", "2026-12-02", None, 250.0), "A second current version of Kimber's 2025 figures",
                      "Only one version of a company's fiscal year is current.")
        trial.refused(version, (kmp, 2025, "as_reported", "2026-12-03", "2026-12-04", 250.0), "A second as-reported version of Kimber's 2025 figures",
                      "A fiscal year is reported once; later versions are restatements.")
        trial.refused(version, (kmp, 2025, "restated", "2026-12-01", "2026-12-05", 250.0), "A second version of Kimber's 2025 figures known from 2026-12-01",
                      "Two versions of the same company and year cannot become known on the same day.")
        trial.refused(version, (kmp, 2026, "as_reported", "2027-03-18", "2027-03-01", 250.0), "A version whose known_to is before its known_from",
                      "known_to must be later than known_from.")
        trial.refused(version, (kmp, 2026, "estimate", "2027-03-18", None, 250.0), "A version with basis 'estimate'",
                      "The basis is 'as_reported' or 'restated'.")
        trial.refused(version, (kmp, 2026, "as_reported", "2027-03-18", None, None), "A version with no net income", "Every figure is required.")
        trial.refused(version, (kmp, 2026, "as_reported", "2027-03-18", None, "n/a"), "A net income of 'n/a'", "A figure must be a number.")
        trial.refused(version, (unknown, 2026, "as_reported", "2027-03-18", None, 10.0), "Figures for a company that is not in the master",
                      "Every version belongs to a company on file.")


@check(
    "Tobias's lookups are index searches, and every index earns its place",
    concept="sql.indexes",
    feedback="Read each plan's parentheses: they name the columns the index narrows by. Put the columns tested "
    "for equality first and the date last. A key can be the index a lookup needs; the rate lookup needs a "
    "currency-then-date index that `fx_rates` does not have. An index that no plan uses, or whose columns begin "
    "another index's columns, adds write cost and serves nothing.",
)
def lookups_search(s):
    require_tables(s)
    ids = company_ids(s)
    lookups = [
        ("a company's last close on or before a day", "price_history", ("security_id=?", "date"),
         f"SELECT date, close FROM price_history WHERE security_id = {ids['KMP']} AND date <= '2025-04-24' ORDER BY date DESC LIMIT 1"),
        ("a currency's last rate on or before a day", "fx_rates", ("currency=?", "date"),
         "SELECT usd_per_unit FROM fx_rates WHERE currency = 'GBP' AND date <= '2025-04-24' ORDER BY date DESC LIMIT 1"),
        ("the company a ticker named on a day", "ticker_history", ("ticker=?",),
         "SELECT security_id FROM ticker_history WHERE ticker = 'ARD' AND valid_from <= '2025-01-15' "
         "AND (valid_to IS NULL OR '2025-01-15' < valid_to)"),
        ("a company's figures as known on a day", "fundamentals_pit", ("security_id=?",),
         f"SELECT fiscal_year, net_income_m FROM fundamentals_pit WHERE security_id = {ids['KMP']} "
         "AND known_from <= '2025-04-24' AND (known_to IS NULL OR '2025-04-24' < known_to)"),
    ]
    plans = []
    for what, table, needs, sql in lookups:
        plans.append(s.plan(sql))
        steps = [step for step in plan_steps(s, sql) if step[1] == table]
        good = steps and all(verb == "SEARCH" and all(n in narrowed_by(d) for n in needs) for verb, _, d in steps)
        if not good:
            shown = "; ".join(d for _, _, d in steps) or "(no step reads it)"
            raise CheckFailed(f"The lookup of {what} runs as `{shown}`; it should search {table} by {' and '.join(needs)}.")
    rows = s.query(
        "SELECT m.name, m.tbl_name, i.\"unique\", i.partial, ii.name FROM sqlite_master AS m "
        "JOIN pragma_index_list(m.tbl_name) AS i ON i.name = m.name, pragma_index_info(m.name) AS ii "
        "WHERE m.type = 'index' ORDER BY m.name, ii.seqno"
    ).rows
    every = {}
    for name, table, unique, partial, column in rows:
        every.setdefault(name, [table, bool(unique) or bool(partial), []])[2].append(column)
    keys = s.query(
        "SELECT m.name, p.name FROM sqlite_master AS m, pragma_table_info(m.name) AS p "
        "WHERE m.type = 'table' AND p.pk > 0 AND m.sql LIKE '%WITHOUT ROWID%' ORDER BY m.name, p.pk"
    ).rows
    for table, column in keys:
        every.setdefault(f"(the key of {table})", [table, True, []])[2].append(column)
    for name, (table, constraint, cols) in every.items():
        if constraint:
            continue
        for other, (other_table, _, other_cols) in every.items():
            if other != name and other_table == table and other_cols[: len(cols)] == cols:
                raise CheckFailed(f"The index {name} on {table} ({', '.join(cols)}) repeats the leading columns of {other} "
                                  f"({', '.join(other_cols)}): every search it serves, the other serves too.")
    last = final_query(s)
    plans.append(s.plan(last))
    before = {row[0] for row in s.query("SELECT name FROM sqlite_master WHERE type = 'index'", fresh=True).rows}
    for name, (table, constraint, cols) in every.items():
        if not constraint and name not in before and not any(re.search(r"\b" + re.escape(name) + r"\b", p) for p in plans):
            raise CheckFailed(
                f"The index {name} on {table} ({', '.join(cols)}) appears in none of the plans: neither the four lookups "
                "nor your as-at lookup uses it. Every index is updated on every write; add one only when a plan shows "
                "it is needed."
            )
    steps = [step for step in plan_steps(s, last) if step[1] in ("price_history", "fundamentals_pit")]
    bad = [d for verb, table, d in steps
           if verb != "SEARCH" or "security_id=?" not in narrowed_by(d)
           or (table == "price_history" and "date" not in narrowed_by(d))]
    if not steps or bad:
        raise CheckFailed(
            f"In the plan of your as-at lookup, `{(bad or ['(no step reads price_history or fundamentals_pit)'])[0]}`. "
            "Every step on price_history should search by security_id and date, and every step on fundamentals_pit "
            "by security_id, so that the lookup's cost does not grow with the length of the history. A column "
            "wrapped in a function, such as `date(date)`, cannot be searched."
        )


@check(
    "The as-at lookup for 24 April 2025 matches an independent query",
    concept="sql.point_in_time",
    feedback="For the day in `parameters`: the ticker whose period contains the day, the last close on or before "
    "it, and the newest fiscal year with a version known that day (`known_from` on or before it, `known_to` "
    "empty or after it), with that version's basis and net income. Read the day from `parameters`.",
)
def as_at_lookup(s):
    lookup_rows(s)
    parameters_untouched(s)
    s.expect_result(LOOKUP, ordered=True)


@check(
    "The lookup shows what the committee knew on 24 April 2025, worked out by hand",
    concept="sql.security_master",
    feedback="On the day of the committee Arden traded as ARD, Kimber's 2024 net income was the 341.95 reported in "
    "March (the restatement came in November), and Queensway had not yet reported 2024.",
)
def as_at_by_hand(s):
    rows = {row[0]: row for row in lookup_rows(s)}
    for ticker, want in BY_HAND.items():
        if ticker not in rows:
            raise CheckFailed(
                f"Your lookup has no row for {ticker}, the ticker {want[1]} traded under on 24 April 2025. Show the "
                "ticker in use on the day, from the ticker's period, not today's ticker."
            )
    saved = s.result
    s.result = ResultSet(list(s.result.columns), [rows[t] for t in BY_HAND if t in rows])
    try:
        s.expect_result(rows=list(BY_HAND.values()), columns=LOOKUP_COLUMNS)
    finally:
        s.result = saved


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.security_master",
    feedback="A hidden version of the sources holds a ticker change you have not seen, for another company. The "
    "load must work from `ticker_changes` as it stands, for any company and any number of changes, and the lookup "
    "must show the ticker in use on the day, on either side of the change.",
)
def another_ticker_change(s):
    if not shaped(s):
        return
    s.expect_rerun(VERITY + as_of("2024-08-30"), LOOKUP, ordered=True)
    s.expect_rerun(VERITY + as_of("2024-09-02"), LOOKUP, ordered=True)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.point_in_time",
    feedback="Hidden questions ask about the day before a restatement arrived, the day it arrived, and a day on "
    "which a later document already sits in the archive. A version is known from its arrival, inclusive, until the "
    "next version's arrival, exclusive; nothing that arrived after the day may appear.",
)
def known_on_the_day(s):
    if not shaped(s):
        return
    s.expect_rerun(as_of("2025-11-03"), LOOKUP, ordered=True)
    s.expect_rerun(as_of("2025-11-04"), LOOKUP, ordered=True)
    s.expect_rerun(LATE_FILING, LOOKUP, ordered=True)
    s.expect_rerun(LATE_FILING + as_of("2025-04-25"), LOOKUP, ordered=True)
