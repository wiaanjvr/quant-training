import re

from qcheck import CheckFailed, check, expect, short

# Words that can follow a table name and are not an alias for it.
NOT_ALIASES = {
    "where", "join", "on", "left", "right", "full", "inner", "outer", "cross", "natural", "group", "order",
    "limit", "using", "as", "union", "except", "intersect", "window", "having", "set", "and", "or", "not",
    "select", "from", "values", "indexed", "when", "then", "else", "end", "by", "asc", "desc", "returning",
}


def without_comments(sql):
    return re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S)


def without_strings(sql):
    return re.sub(r"'(?:''|[^'])*'", " ", without_comments(sql))


def steps(s, sql=None, alias_source=None):
    """Every SCAN and SEARCH step in the plan of `sql` (default: the player's last query), as
    (verb, table, detail), with aliases such as `p` resolved to the table they stand for."""
    if sql is None:
        sql = final_query(s)
    known = {row[0].lower() for row in s.query("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')").rows}
    names = {name: name for name in known}
    text = without_strings(alias_source or sql)
    for match in re.finditer(r"\b(?=(\w+)\s+(?:as\s+)?(\w+))", text, flags=re.I):
        table, alias = match.group(1).lower(), match.group(2).lower()
        if table in known and alias not in NOT_ALIASES:
            names.setdefault(alias, table)
    found = []
    for line in s.plan(sql).splitlines():
        step = re.match(r"\s*(SCAN|SEARCH)\s+(\S+)(.*)", line)
        if step:
            found.append((step.group(1), names.get(step.group(2).lower(), step.group(2).lower()), line.strip()))
    return found


def final_query(s):
    """The text of the player's last statement, which must be the query itself."""
    if not s.statements:
        raise CheckFailed("Your script has no statements to run.")
    last = without_comments(s.statements[-1]).strip()
    if last.lower().startswith("explain"):
        raise CheckFailed(
            "Your script ends with EXPLAIN QUERY PLAN, so its result is the plan, not the rows. Use EXPLAIN "
            "while you work, then make the last statement the query itself: the checks read its plan for you."
        )
    if not last.lower().startswith(("select", "with")):
        raise CheckFailed(f"Your script's last statement should be the query, but it is `{last.splitlines()[0][:60]}`.")
    return last


def indexes(s, fresh=False):
    """{index name: (table, [columns])}, primary-key indexes included."""
    rows = s.query(
        "SELECT m.name, m.tbl_name, ii.name FROM sqlite_master AS m, pragma_index_info(m.name) AS ii "
        "WHERE m.type = 'index' ORDER BY m.name, ii.seqno",
        fresh=fresh,
    ).rows
    found = {}
    for name, table, column in rows:
        found.setdefault(name, (table, []))[1].append(column or "<expression>")
    return found


def new_indexes(s):
    before = indexes(s, fresh=True)
    return {name: value for name, value in indexes(s).items() if name not in before}


def redundant(s):
    """New indexes whose columns are the leading columns of another index on the same table."""
    every = indexes(s)
    found = []
    for name, (table, columns) in new_indexes(s).items():
        for other, (other_table, other_columns) in every.items():
            if other != name and other_table == table and other_columns[: len(columns)] == columns:
                found.append((name, table, columns, other, other_columns))
                break
    return found


def describe(name, table, columns):
    return f"{name} on {table} ({', '.join(columns)})"


def plan_summary(found):
    return "; ".join(detail for _, _, detail in found) or "(no table steps)"




# ---------------------------------------------------------------------------------------------- the task

STATEMENT = """
SELECT transaction_id, date, type, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0021' AND date >= '2026-07-01' AND date < '2026-10-01'
ORDER BY date, transaction_id
"""

# Written independently of the solution: each day's average is taken over its own 20 most recent closes.
CHART_REFERENCE = """
SELECT p.date AS date, p.close AS close,
       (SELECT AVG(recent.close)
        FROM (SELECT q.close FROM prices AS q
              WHERE q.ticker = 'KGN' AND q.date <= p.date
              ORDER BY q.date DESC LIMIT 20) AS recent) AS ma20
FROM prices AS p
WHERE p.ticker = 'KGN' AND p.date >= '2026-09-01' AND p.date < '2026-10-01'
ORDER BY p.date
"""

# pandas: prices.csv, KGN, close.rolling(20).mean(), September 2026.
CHART_BY_HAND = [
    ("2026-09-01", 202.39, 201.1935), ("2026-09-02", 200.2, 201.355), ("2026-09-03", 202.13, 201.5905),
    ("2026-09-04", 202.97, 201.8575), ("2026-09-07", 205.58, 202.258), ("2026-09-08", 201.2, 202.4915),
    ("2026-09-09", 199.97, 202.547), ("2026-09-10", 201.99, 202.809), ("2026-09-11", 203.3, 202.974),
    ("2026-09-14", 202.49, 203.1435), ("2026-09-15", 201.55, 203.2635), ("2026-09-16", 206.07, 203.345),
    ("2026-09-17", 212.05, 203.655), ("2026-09-18", 211.03, 204.014), ("2026-09-21", 210.62, 204.221),
    ("2026-09-22", 209.14, 204.3905), ("2026-09-23", 210.55, 204.6035), ("2026-09-24", 209.26, 204.856),
    ("2026-09-25", 212.95, 205.371), ("2026-09-28", 213.82, 205.963), ("2026-09-29", 215.26, 206.6065),
    ("2026-09-30", 217.03, 207.448),
]


@check(
    "The script ends with the chart query and its three columns",
    concept="sql.query_plans",
    feedback="Keep EXPLAIN QUERY PLAN for yourself while you work; the last statement is the chart query, "
    "returning date, close and ma20.",
)
def ends_with_chart(s):
    final_query(s)
    names = [c.lower() for c in s.result.columns] if s.result is not None else []
    expect.equal(names, ["date", "close", "ma20"], what="the columns of your last query")


@check(
    "Each day's ma20 averages that day's close and the 19 before it",
    concept="sql.window_frames",
    feedback="Each average is over exactly 20 closes: that day's and the 19 business days' before it. Two "
    "usual causes when it is not. A window function is computed after WHERE has removed rows, so if the "
    "query that computes the average sees only September, the first days average fewer than 20 closes: "
    "compute it over a range that starts in August and keep September in an outer query. Or the frame has "
    "the wrong size.",
)
def chart_rows(s):
    s.expect_result(CHART_REFERENCE, ordered=True)


@check(
    "The chart matches the figures worked out independently",
    concept="sql.window_frames",
    feedback="`ROWS BETWEEN 19 PRECEDING AND CURRENT ROW` is 20 rows; `20 PRECEDING` would be 21.",
)
def chart_by_hand(s):
    s.expect_result(rows=CHART_BY_HAND, columns=["date", "close", "ma20"], ordered=True)


@check(
    "The chart's plan searches prices by ticker and date",
    concept="sql.indexes",
    feedback="An index is searched by its leading columns. One that starts with date, like the primary key's, "
    "can narrow by date only and then reads every security's prices in that range. The chart needs an "
    "index that starts with the column it tests for equality, ticker, followed by the one it asks a range "
    "of, date. And the query must give it a date to start from.",
)
def chart_plan(s):
    found = [step for step in steps(s) if step[1] == "prices"]
    expect.true(found, "Your chart query's plan has no step that reads prices.")
    scans = [detail for verb, _, detail in found if verb == "SCAN"]
    expect.true(not scans, f"Your chart query's plan reads every row of prices: `{'; '.join(scans)}`.")
    expect.true(
        all("ticker=?" in detail and "date>" in detail for _, _, detail in found),
        f"Your chart query's plan says `{plan_summary(found)}`. It should narrow by ticker and by the start "
        "date, `(ticker=? AND date>? ...)`, so that it reads only KGN's prices from the start of the window.",
    )


@check(
    "The account statement's plan searches transactions by account and date range",
    concept="sql.query_plans",
    feedback="The statement asks for one account and a range of dates. An index on transactions whose "
    "columns are in that order lets SQLite jump to ACC0021's first July trade and stop after September.",
)
def statement_plan(s):
    found = [step for step in steps(s, STATEMENT) if step[1] == "transactions"]
    expect.true(
        any("(account_id=? AND date>? AND date<?)" in detail for _, _, detail in found),
        f"The statement's plan says `{plan_summary(found)}`; it should be a SEARCH using an index "
        "`(account_id=? AND date>? AND date<?)`.",
    )


@check(
    "No new index repeats the leading columns of another",
    category="quality",
    concept="sql.indexes",
    feedback="An index whose columns are the start of another index's columns can serve no query the other "
    "cannot, and it still costs a write on every insert. Drop it.",
)
def no_redundant_index(s):
    found = redundant(s)
    expect.true(not found, "; ".join(f"{describe(n, t, c)} repeats the start of {describe(o, t, oc)}"
                                     for n, t, c, o, oc in found) + ".")


@check(
    "At most two new indexes",
    category="efficiency",
    concept="sql.indexes",
    feedback="Two lookups, two indexes. Every index is another structure to update on every write.",
)
def two_indexes_at_most(s):
    created = new_indexes(s)
    expect.true(len(created) <= 2, f"Your script creates {len(created)} indexes: "
                f"{', '.join(describe(n, t, c) for n, (t, c) in created.items())}.")
