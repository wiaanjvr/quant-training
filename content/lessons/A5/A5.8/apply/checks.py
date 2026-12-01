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

# Today's queries, as Camille's team runs them: the definition of "the same rows".
TODAY = {
    "september_statement": """
        SELECT transaction_id, date, type, ticker, quantity, price, amount FROM transactions
        WHERE account_id = 'ACC0021' AND strftime('%Y-%m', date) = '2026-09'
        ORDER BY date, transaction_id""",
    "large_cash_movements": """
        SELECT transaction_id, account_id, date, type, amount, currency FROM transactions
        WHERE type IN ('DEPOSIT', 'WITHDRAWAL') AND abs(amount) >= 1000000
          AND substr(date, 1, 7) BETWEEN '2026-07' AND '2026-09'
        ORDER BY date, transaction_id""",
    "kgn_closes_2026": """
        SELECT date, close FROM prices WHERE upper(ticker) = 'KGN' AND date >= '2026-01-01' ORDER BY date""",
}

# pandas: transactions.csv for ACC0021 in September 2026, plus the timestamped deposit the setup adds.
STATEMENT_BY_HAND = [
    ("T005906", "2026-09-07", "SELL", "YRP", 116000, 146.5, 16994000.0),
    ("T005907", "2026-09-07", "BUY", "KGN", 61000, 205.58, -12540380.0),
    ("T005908", "2026-09-07", "BUY", "SRR", 38000, 195.95, -7446100.0),
    ("T005984", "2026-09-30", "FEE", None, None, None, -683003.79),
    ("T006167", "2026-09-30 17:05:00", "DEPOSIT", None, None, None, 1500000.0),
]

HALF_OPEN = (
    " Dates are stored as text, and a late booking carries its time: '2026-09-30 17:05:00' sorts after "
    "'2026-09-30', so a range that ends at '2026-09-30' leaves it out. End the range before the first day "
    "of the next period instead: `date < '2026-10-01'`."
)


def view_rows(s, view):
    try:
        return s.query(f"SELECT * FROM {view}")
    except Exception as error:  # the view is missing or does not compile
        raise CheckFailed(f"I could not read the view `{view}`: {error}. Your script must leave it in the database.") from None


def expect_same_rows(s, view, **expected):
    """Compare a view's rows with today's query (or with literal rows), using the standard comparison."""
    saved = s.result
    s.result = view_rows(s, view)
    try:
        if expected:
            s.expect_result(ordered=True, **expected)
        else:
            s.expect_result(TODAY[view], ordered=True)
    except CheckFailed as failure:
        raise CheckFailed(f"`SELECT * FROM {view}`: " + str(failure).replace("Your query", "The view")) from None
    finally:
        s.result = saved


def expect_search(s, view, table, wanted):
    view_rows(s, view)
    definition = s.query("SELECT sql FROM sqlite_master WHERE type = 'view' AND name = ?", (view,)).rows[0][0]
    found = [step for step in steps(s, f"SELECT * FROM {view}", alias_source=definition) if step[1] == table]
    expect.true(
        found and all(verb == "SEARCH" for verb, _, _ in found) and any(wanted in detail for _, _, detail in found),
        f"`EXPLAIN QUERY PLAN SELECT * FROM {view}` says `{plan_summary(found)}`. It should be a SEARCH on "
        f"{table} using an index `{wanted}`.",
    )


@check(
    "september_statement returns today's rows, late booking included",
    concept="sql.sargability",
    feedback="A rewrite is only an optimisation if the rows are the same." + HALF_OPEN,
)
def statement_rows(s):
    expect_same_rows(s, "september_statement")


@check(
    "september_statement matches the statement worked out independently",
    category="edge",
    concept="sql.sargability",
    feedback="Five rows: three trades on 7 September, the quarterly fee on the 30th, and the deposit stamped "
    "17:05 that evening." + HALF_OPEN,
)
def statement_by_hand(s):
    expect_same_rows(
        s, "september_statement", rows=STATEMENT_BY_HAND,
        columns=["transaction_id", "date", "type", "ticker", "quantity", "price", "amount"],
    )


@check(
    "september_statement searches by account and date range",
    concept="sql.query_plans",
    feedback="`(account_id=?)` alone means the index found ACC0021's rows and then tested every one of them "
    "against the date condition. The date can be part of the search only if the column is compared as it "
    "is stored, with `>=` and `<`. A function on it hides it, and so does `LIKE`, which in SQLite ignores "
    "case and so cannot use an ordinary index.",
)
def statement_plan(s):
    expect_search(s, "september_statement", "transactions", "(account_id=? AND date>? AND date<?)")


@check(
    "large_cash_movements returns today's rows",
    concept="sql.sargability",
    feedback="The quarter runs from 1 July up to, but not including, 1 October; the type and size tests "
    "stay as they were." + HALF_OPEN,
)
def movements_rows(s):
    expect_same_rows(s, "large_cash_movements")


@check(
    "large_cash_movements searches by date range",
    concept="sql.sargability",
    feedback="`substr(date, 1, 7)` must be computed for every row before it can be compared, so the date "
    "index cannot help. `abs(amount)` may stay: it is not what the index searches by.",
)
def movements_plan(s):
    expect_search(s, "large_cash_movements", "transactions", "(date>? AND date<?)")


@check(
    "kgn_closes_2026 returns today's rows",
    concept="sql.sargability",
    feedback="Every close of KGN from 1 January 2026, in date order, as today.",
)
def chart_rows(s):
    expect_same_rows(s, "kgn_closes_2026")


@check(
    "kgn_closes_2026 searches by ticker and date",
    concept="sql.query_plans",
    feedback="With `upper(ticker)`, SQLite can use only the primary key's date order, `(date>?)`: every "
    "security's prices since January, to keep KGN's. The tickers are already stored in capitals, so the "
    "function changes nothing except the plan.",
)
def chart_plan(s):
    expect_search(s, "kgn_closes_2026", "prices", "(ticker=? AND date>?)")


@check(
    "The indexes are exactly the ones Tobias approved",
    category="quality",
    concept="sql.indexes",
    feedback="The task is to make the queries fit the indexes. A new index, even on an expression, is paid "
    "for on every write; dropping one breaks someone else's query.",
)
def indexes_unchanged(s):
    before, after = indexes(s, fresh=True), indexes(s)
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    expect.true(not added and not removed,
                f"Indexes added: {', '.join(added) or 'none'}; removed: {', '.join(removed) or 'none'}.")
