import contextlib
import itertools
import re
import shutil
import sqlite3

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

# Written independently of today's query and of the solution: the last close comes from one ranked pass
# over prices, the positions from one pass over trades, and the dollar rate from an outer join.
REFERENCE = """
WITH last_close AS (
    SELECT ticker, close
    FROM (SELECT ticker, close, ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) AS newest
          FROM prices WHERE date <= '2026-09-30')
    WHERE newest = 1
),
held AS (
    SELECT account_id, ticker, SUM(CASE type WHEN 'BUY' THEN quantity ELSE -quantity END) AS quantity
    FROM transactions
    WHERE type IN ('BUY', 'SELL') AND date <= '2026-09-30'
    GROUP BY account_id, ticker
)
SELECT a.client_id AS client_id, s.currency AS currency,
       ROUND(SUM(h.quantity * lc.close * COALESCE(fx.usd_per_unit, 1.0)), 2) AS exposure_usd
FROM held AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN securities AS s ON s.ticker = h.ticker
JOIN last_close AS lc ON lc.ticker = h.ticker
LEFT JOIN fx_rates AS fx ON fx.currency = s.currency AND fx.date = '2026-09-30'
WHERE h.quantity > 0
GROUP BY a.client_id, s.currency
ORDER BY a.client_id, s.currency
"""

# pandas: positions rebuilt from transactions.csv to 30 September 2026, valued at the last close on or
# before it (Tarn Steel suspended from 21 September: its close of 18 September, 8.87), converted at the
# fixings of 30 September (EUR 1.054082, GBP 1.21317, ZAR 0.058687 dollars per unit), summed by client.
BY_HAND = [
    ("C001", "GBP", 1553779.12), ("C002", "GBP", 785546.38), ("C003", "EUR", 10166868.81),
    ("C003", "USD", 7538005.7), ("C004", "EUR", 9780959.12), ("C004", "GBP", 3155767.2),
    ("C004", "USD", 18636836.0), ("C005", "USD", 4537498.11), ("C006", "USD", 2234473.18),
    ("C007", "EUR", 11737524.8), ("C007", "GBP", 6193733.89), ("C007", "USD", 5685995.1),
    ("C008", "GBP", 748804.56), ("C008", "USD", 2512011.84), ("C009", "EUR", 9409575.09),
    ("C009", "GBP", 9553024.67), ("C009", "USD", 8333414.3), ("C010", "GBP", 3969656.02),
    ("C010", "USD", 2454075.0), ("C011", "GBP", 1867836.32), ("C011", "USD", 3896236.9),
    ("C012", "EUR", 4422333.04), ("C012", "GBP", 9444965.19), ("C012", "USD", 23933624.0),
    ("C013", "ZAR", 1571676.98), ("C014", "EUR", 12992403.92), ("C014", "USD", 33421578.25),
    ("C015", "GBP", 1839385.43), ("C016", "EUR", 1927173.69), ("C017", "EUR", 10583244.06),
    ("C017", "USD", 8317932.0), ("C018", "EUR", 1462470.58), ("C018", "GBP", 7218730.3),
    ("C019", "EUR", 3026564.67), ("C019", "USD", 5219491.6), ("C020", "USD", 31503927.6),
    ("C021", "USD", 5981816.2), ("C021", "ZAR", 4905633.71), ("C022", "GBP", 5482833.25),
    ("C022", "USD", 68306294.4), ("C023", "GBP", 6847131.48), ("C023", "USD", 7535439.0),
    ("C023", "ZAR", 28552687.6), ("C024", "EUR", 4691841.26), ("C024", "USD", 2622462.2),
    ("C025", "GBP", 2666947.3), ("C025", "USD", 2258544.42), ("C026", "USD", 3372380.6),
    ("C026", "ZAR", 1208697.72), ("C027", "EUR", 6592813.63), ("C027", "USD", 12373715.8),
    ("C028", "USD", 5955448.8), ("C028", "ZAR", 1718186.3), ("C029", "EUR", 1249516.92),
    ("C030", "GBP", 1122504.23), ("C030", "USD", 2688328.59), ("C031", "EUR", 965590.74),
    ("C032", "GBP", 1710981.33), ("C032", "USD", 1774020.0), ("C033", "GBP", 1864487.13),
    ("C034", "ZAR", 6213020.38), ("C035", "EUR", 6749457.39), ("C036", "GBP", 2933979.46),
    ("C037", "USD", 1751583.22), ("C038", "USD", 2607539.2), ("C039", "USD", 675053.28),
    ("C039", "ZAR", 1780190.96), ("C040", "EUR", 2016649.21), ("C041", "USD", 1482304.3),
]

COLUMNS = ["client_id", "currency", "exposure_usd"]
TODAY_WORK = 121_000_000  # SQLite VM steps for today's query on this database, counted once by hand
BUDGET = 6_000_000  # a twentieth of today's work, rounded down
# A second suspension, which the brief never mentions: Avalon Petroleum, the last five business days.
ANOTHER_SUSPENSION = "DELETE FROM prices WHERE ticker = 'AVP' AND date BETWEEN '2026-09-24' AND '2026-09-30';"
_copies = itertools.count(1)


def work(s, sql, cap):
    """Engine steps for one run of `sql` on the player's database, counting in thousands and stopping at `cap`."""
    count = [0]

    def tick():
        count[0] += 1
        return 1 if count[0] * 1000 > cap else 0

    s.db.set_progress_handler(tick, 1000)
    try:
        s.db.execute(sql).fetchall()
    except sqlite3.OperationalError:
        pass  # interrupted at the cap
    finally:
        s.db.set_progress_handler(None, 0)
    return count[0] * 1000


def narrowed_by(detail):
    """The columns an index search narrows by: the last parentheses of a plan step."""
    groups = re.findall(r"\(([^()]*)\)", detail)  # a LEFT-JOIN step ends with a word after them
    return groups[-1] if groups else ""


def same_figures(found, wanted):
    """Rows equal in order, with money compared to the cent."""
    if len(found) != len(wanted):
        return f"{len(found)} rows where there should be {len(wanted)}"
    for index, (a, b) in enumerate(zip(found, wanted), start=1):
        if a[:2] != b[:2] or a[2] is None or abs(a[2] - b[2]) > 0.006:
            return f"row {index} is {short(a)} where it should be {short(b)}"
    return None


@check(
    "The script ends with the exposure query and its three columns",
    concept="sql.query_plans",
    feedback="Use EXPLAIN QUERY PLAN while you work; the last statement is the query itself, returning "
    "client_id, currency and exposure_usd.",
)
def ends_with_query(s):
    final_query(s)
    names = [c.lower() for c in s.result.columns] if s.result is not None else []
    expect.equal(names, COLUMNS, what="the columns of your last query")


@check(
    "The rewrite returns exactly today's figures",
    concept="sql.sargability",
    feedback="A rewrite must not change a figure. If rows are missing, look for positions that disappear. "
    "Dollar securities have no fixing: the LEFT JOIN keeps them with a NULL rate, which COALESCE turns into "
    "1.0, but a condition on `fx` moved into WHERE discards them and makes the outer join an inner one. "
    "And a security with no close on the month end itself still has a last close before it. If figures "
    "differ, compare how each lookup chooses its row.",
)
def same_rows(s):
    s.expect_result(REFERENCE, ordered=True)


@check(
    "The figures match the report worked out independently",
    category="edge",
    concept="sql.sargability",
    feedback="Tarn Steel had no close between 21 September and 9 October; its positions are valued at "
    "8.87, the close of 18 September, and not dropped. `p.date = '2026-09-30'` would drop them.",
)
def figures_by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)


@check(
    "Every lookup of a price searches prices by ticker and date",
    concept="sql.indexes",
    feedback="Read each step on prices. SCAN means every price is read (with USING COVERING INDEX, every "
    "entry of an index). SEARCH with only `date` in the parentheses walks back through every security's "
    "prices to find this one's. `(ticker=?)` alone reads, and sorts, the security's whole history for each "
    "position. The lookup asks for one ticker's latest date up to the month end: compare the dates as they "
    "are stored, and give it an index that starts with ticker and continues with date.",
)
def prices_by_ticker(s):
    found = [step for step in steps(s) if step[1] == "prices"]
    expect.true(found, "Your query's plan has no step that reads prices.")
    bad = [detail for verb, _, detail in found
           if verb != "SEARCH" or "ticker=?" not in narrowed_by(detail) or "date" not in narrowed_by(detail)]
    expect.true(not bad, f"These steps on prices do not search by ticker and date: `{'; '.join(bad)}`.")


@check(
    "fx_rates is searched by date with its own index",
    concept="sql.sargability",
    feedback="fx_rates already has an index on (date, currency), its primary key. `strftime(...)` on the "
    "column hides the date from it, and SQLite falls back on a temporary AUTOMATIC index on currency that "
    "it builds on every run and that still reads every day's fixing. Compare `fx.date` as it is stored.",
)
def fx_searched(s):
    found = [step for step in steps(s) if step[1] == "fx_rates"]
    bad = [detail for verb, _, detail in found
           if verb != "SEARCH" or "AUTOMATIC" in detail or "date" not in narrowed_by(detail)]
    expect.true(found and not bad, f"The steps on fx_rates are `{plan_summary(found)}`; each should search "
                "fx_rates' own index by date: `(date=? AND currency=?)`.")


@check(
    "At most two new indexes, none repeating the start of another",
    category="quality",
    concept="sql.indexes",
    feedback="Every index is paid for on every write, and the advisers write all day. An index whose "
    "columns begin another index's serves nothing the other does not.",
)
def index_budget(s):
    created = new_indexes(s)
    expect.true(len(created) <= 2, f"Your script creates {len(created)} indexes: "
                f"{', '.join(describe(n, t, c) for n, (t, c) in created.items())}.")
    found = redundant(s)
    expect.true(not found, "; ".join(f"{describe(n, t, c)} repeats the start of {describe(o, t, oc)}"
                                     for n, t, c, o, oc in found) + ".")


@check(
    "The query does at most a twentieth of today's work",
    category="efficiency",
    concept="sql.query_plans",
    feedback="The work that matters is what runs once per position. A subquery that scans, or sorts, "
    "every time it is evaluated multiplies its cost by the number of positions; one that searches an "
    "index does a few steps each time.",
)
def a_twentieth_of_the_work(s):
    steps_taken = work(s, final_query(s), BUDGET)
    expect.true(
        steps_taken <= BUDGET,
        f"Your query took more than {BUDGET:,} engine steps before the check stopped counting. Today's "
        f"query takes about {TODAY_WORK // 1_000_000} million; the target is a twentieth of that.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.sargability",
    feedback="A hidden case suspends a different security over the last days of September. The rule is "
    "the last close on or before the month end for every security, whatever it is and however long it "
    "was suspended; nothing about Tarn Steel or its dates belongs in the query.",
)
def any_suspension(s):
    path = f"replay_{next(_copies)}.db"
    shutil.copyfile(s.reference_path, path)
    connection = sqlite3.connect(path, isolation_level=None, timeout=0.5)
    try:
        connection.execute(ANOTHER_SUSPENSION)
        rows = None
        for text in s.statements:
            cursor = connection.execute(text)
            fetched = cursor.fetchall()
            if cursor.description is not None:
                rows = fetched
        wanted = connection.execute(REFERENCE).fetchall()
    finally:
        connection.close()
    problem = same_figures(rows or [], wanted)
    expect.true(problem is None, f"with another suspension, {problem}")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.indexes",
    feedback="The task changes how the figures are found, never the data they come from. Indexes may be "
    "added; prices, trades, rates, accounts and securities must be exactly as they were.",
)
def data_unchanged(s):
    totals = """
        SELECT (SELECT COUNT(*) || '/' || TOTAL(close) FROM prices),
               (SELECT COUNT(*) || '/' || TOTAL(amount) FROM transactions),
               (SELECT COUNT(*) || '/' || TOTAL(usd_per_unit) FROM fx_rates),
               (SELECT COUNT(*) FROM accounts), (SELECT COUNT(*) FROM securities), (SELECT COUNT(*) FROM clients)
    """
    expect.true(s.query(totals).rows == s.query(totals, fresh=True).rows, "the data changed")
