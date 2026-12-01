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




TODAY = """
SELECT substr(date, 1, 7) AS month, AVG(usd_per_unit) AS average_rate, COUNT(*) AS fixings
FROM fx_rates WHERE currency = 'ZAR' AND strftime('%Y', date) = '2025'
GROUP BY month ORDER BY month
"""
# pandas: fx_rates.csv, ZAR, 2025, mean and count by month.
BY_HAND = [
    ("2025-01", 0.050662217391304346, 23), ("2025-02", 0.0513897, 20), ("2025-03", 0.052571238095238094, 21),
    ("2025-04", 0.05450531818181818, 22), ("2025-05", 0.052714227272727274, 22), ("2025-06", 0.05373790476190476, 21),
    ("2025-07", 0.055206304347826085, 23), ("2025-08", 0.0579897619047619, 21), ("2025-09", 0.057175954545454544, 22),
    ("2025-10", 0.05958813043478261, 23), ("2025-11", 0.06087825, 20), ("2025-12", 0.05985830434782609, 23),
]


@check("The rewrite returns exactly Dev's rows", concept="sql.sargability",
       feedback="A rewrite that changes the rows is not an optimisation. The year runs from 2025-01-01 up to, "
       "but not including, 2026-01-01.")
def same_rows(s):
    final_query(s)
    s.expect_result(TODAY, ordered=True, tol=1e-9)
    s.expect_result(rows=BY_HAND, columns=["month", "average_rate", "fixings"], ordered=True, tol=1e-9)


@check("The plan searches fx_rates by a date range", concept="sql.sargability",
       feedback="A function on the column, such as `strftime('%Y', date)`, must be computed for every row before "
       "it can be compared, and SQLite's `LIKE` ignores case, so it cannot use an ordinary index either. "
       "Compare the column as it is stored and the primary key's index can find 2025 directly.")
def searched(s):
    found = [step for step in steps(s) if step[1] == "fx_rates"]
    expect.true(any(verb == "SEARCH" and "date>?" in d and "date<?" in d for verb, _, d in found),
                f"Your query's plan says `{plan_summary(found)}`; it should search `(date>? AND date<?)`.")


@check("No index is created", category="quality", concept="sql.sargability",
       feedback="The index that is needed exists already. Rewrite the filter instead of adding a structure "
       "every fixing would have to be written into.")
def no_new_index(s):
    expect.true(not new_indexes(s), "Your script creates an index.")
