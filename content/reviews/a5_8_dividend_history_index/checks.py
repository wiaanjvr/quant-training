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




QUERY = """
SELECT transaction_id, date, ticker, quantity, price, amount
FROM transactions
WHERE account_id = 'ACC0053' AND type = 'DIVIDEND' AND date >= '2026-01-01'
ORDER BY date, transaction_id
"""
# pandas: transactions.csv, ACC0053, DIVIDEND, 2026.
BY_HAND = [
    ("T004643", "2026-03-05", "WRH", 29300, 1.151, 33724.3), ("T004924", "2026-04-06", "KSC", 9600, 5.6561, 54298.56),
    ("T004925", "2026-04-06", "NGB", 5780, 11.0553, 63899.63), ("T005040", "2026-04-13", "KMP", 29500, 0.935, 27582.5),
    ("T005117", "2026-04-16", "FEL", 35800, 5.3954, 193155.32), ("T005179", "2026-04-21", "OKG", 27600, 2.1699, 59889.24),
    ("T005199", "2026-04-22", "PNF", 58100, 2.8035, 162883.35), ("T005419", "2026-05-25", "IRA", 18300, 5.0043, 91578.69),
]


@check("The plan searches transactions by account, type and date", concept="sql.query_plans",
       feedback="An index is searched by its leading columns: put the two equality columns first and the "
       "date, which the query asks a range of, last.")
def searched(s):
    found = [step for step in steps(s, QUERY) if step[1] == "transactions"]
    expect.true(any(verb == "SEARCH" and "account_id=?" in d and "type=?" in d and "date>?" in d for verb, _, d in found),
                f"The query's plan says `{plan_summary(found)}`; it should search an index "
                "`(account_id=? AND type=? AND date>?)`, in any order of the first two.")


@check("One new index, and no more", category="efficiency", concept="sql.indexes",
       feedback="Every index is updated on every trade the firm books. One that serves the query is enough.")
def one_index(s):
    created = new_indexes(s)
    expect.true(len(created) == 1, f"Your script creates {len(created)} indexes"
                + (f": {', '.join(describe(n, t, c) for n, (t, c) in created.items())}." if created else "."))


@check("The script ends with the query and returns the eight dividends", concept="sql.indexes",
       feedback="An index never changes a result: end with Tobias's query exactly as given.")
def same_rows(s):
    final_query(s)
    s.expect_result(QUERY, ordered=True)
    s.expect_result(rows=BY_HAND, columns=["transaction_id", "date", "ticker", "quantity", "price", "amount"], ordered=True)
