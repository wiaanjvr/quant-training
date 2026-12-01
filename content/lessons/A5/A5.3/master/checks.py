import os
import shutil
import sqlite3
import time
import uuid

from qcheck import CheckFailed, check, expect

COLUMNS = ["client_id", "name", "adviser", "segment", "aum_usd", "fee_change_usd"]

# Written independently of the solution: rates and fee scales as tables, the family book built first, the
# rule applied in WHERE over the finished totals.
REFERENCE = """
WITH rate(currency, usd) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30'
    UNION ALL SELECT 'USD', 1.0
), scale(segment, account_type, annual) AS (
    VALUES ('HNW', 'discretionary', 0.0100), ('HNW', 'advisory', 0.0065), ('HNW', 'trust', 0.0080),
           ('UHNW', 'discretionary', 0.0070), ('UHNW', 'advisory', 0.0045), ('UHNW', 'trust', 0.0055)
), position AS (
    SELECT a.client_id, a.account_type, h.market_value * r.usd AS usd
    FROM holdings h JOIN accounts a USING (account_id) JOIN rate r ON r.currency = a.currency
), family AS (
    SELECT c.client_id, c.name, c.adviser, c.segment,
           TOTAL(p.usd) AS aum,
           TOTAL(p.usd * (other.annual - own.annual)) AS change
    FROM clients c
    LEFT JOIN position p ON p.client_id = c.client_id
    LEFT JOIN scale own ON own.segment = c.segment AND own.account_type = p.account_type
    LEFT JOIN scale other
           ON other.segment = CASE c.segment WHEN 'UHNW' THEN 'HNW' ELSE 'UHNW' END
          AND other.account_type = p.account_type
    GROUP BY c.client_id, c.name, c.adviser, c.segment
)
SELECT client_id, name, adviser, segment, ROUND(aum, 2) AS aum_usd, ROUND(change, 2) AS fee_change_usd
FROM family
WHERE (segment = 'UHNW' AND aum < 20000000) OR (segment = 'HNW' AND aum >= 10000000)
ORDER BY aum_usd DESC, client_id
"""

# Computed with pandas (holdings converted at the 30 October rates, grouped by family, fee scales applied
# holding by holding), independently of any SQL.
BY_HAND = [
    ("C027", "Kaltenbach Family Office", "Henrik Aasen", "UHNW", 19551187.99, 45624.05),
    ("C017", "Marchetti Family Office", "Camille Laurent", "UHNW", 18926830.8, 48160.06),
    ("C003", "Lindqvist Foundation", "Camille Laurent", "UHNW", 18213818.62, 45534.55),
    ("C021", "Bekker Family Trust", "Lerato Mabuza", "HNW", 10882972.82, -27207.43),
]
EXPECTED = {row[0]: row for row in BY_HAND}

# Families with nothing invested yet: one with an empty account, one with no account at all, and an HNW
# family with nothing, which does not belong on the list.
NOTHING_INVESTED = """
INSERT INTO clients VALUES ('C042', 'Achterberg Foundation', 'UHNW', 'EUR', 'conservative', '2026-10-01', 'Henrik Aasen');
INSERT INTO accounts VALUES ('ACC0073', 'C042', 'trust', 'EUR', '2026-10-20');
INSERT INTO clients VALUES ('C043', 'Ferreira Family Office', 'UHNW', 'USD', 'growth', '2026-10-28', 'Priya Nair');
INSERT INTO clients VALUES ('C044', 'Quayle Family', 'HNW', 'GBP', 'balanced', '2026-10-29', 'Thomas Ellery');
"""

# Families on either side of a threshold: exactly USD 10 million (HNW, listed), R 150 million (HNW, not
# listed once converted), GBP 16.5 million (UHNW, not listed once converted), exactly USD 20 million (UHNW,
# not listed), and an HNW family across three currencies and account types (listed, fee falls).
THRESHOLDS = """
INSERT INTO clients VALUES ('C045', 'Ostrowski Family', 'HNW', 'USD', 'growth', '2026-09-01', 'Sophie Bramwell');
INSERT INTO accounts VALUES ('ACC0074', 'C045', 'discretionary', 'USD', '2026-09-02');
INSERT INTO holdings VALUES ('ACC0074', 'ALD', 100000, 61.20, 6643000.0), ('ACC0074', 'ELB', 60230, 52.10, 3357000.0);
INSERT INTO clients VALUES ('C046', 'Dlamini Family Trust', 'HNW', 'ZAR', 'balanced', '2026-09-01', 'Lerato Mabuza');
INSERT INTO accounts VALUES ('ACC0075', 'C046', 'trust', 'ZAR', '2026-09-02');
INSERT INTO holdings VALUES ('ACC0075', 'AMM', 600000, 230.00, 150000000.0);
INSERT INTO clients VALUES ('C047', 'Ashcombe Settlement', 'UHNW', 'GBP', 'conservative', '2026-09-01', 'Camille Laurent');
INSERT INTO accounts VALUES ('ACC0076', 'C047', 'trust', 'GBP', '2026-09-02'), ('ACC0077', 'C047', 'advisory', 'GBP', '2026-09-02');
INSERT INTO holdings VALUES ('ACC0076', 'BWS', 944000, 10.20, 10000000.0), ('ACC0077', 'HBR', 1078000, 5.90, 6500000.0);
INSERT INTO clients VALUES ('C048', 'Lowther Family Office', 'UHNW', 'USD', 'growth', '2026-09-01', 'Priya Nair');
INSERT INTO accounts VALUES ('ACC0078', 'C048', 'advisory', 'USD', '2026-09-02');
INSERT INTO holdings VALUES ('ACC0078', 'KSC', 121286, 150.00, 20000000.0);
INSERT INTO clients VALUES ('C049', 'Varga Family', 'HNW', 'EUR', 'balanced', '2026-09-01', 'Henrik Aasen');
INSERT INTO accounts VALUES ('ACC0079', 'C049', 'discretionary', 'EUR', '2026-09-02'),
                            ('ACC0080', 'C049', 'advisory', 'USD', '2026-09-02'),
                            ('ACC0081', 'C049', 'trust', 'GBP', '2026-09-02');
INSERT INTO holdings VALUES ('ACC0079', 'ASE', 90000, 55.00, 5000000.0), ('ACC0080', 'CGP', 94500, 41.00, 4000000.0),
                            ('ACC0081', 'GRB', 150000, 13.00, 2000000.0);
"""

LIMIT_S = 1.5


def replay(s, mutation):
    """Run the reference and the player's statements on a copy of the untouched database with `mutation`
    applied. Returns (columns, rows) for the player's last query and the reference rows."""
    path = f"variant_{uuid.uuid4().hex[:10]}.db"
    shutil.copyfile(s.reference_path, path)
    connection = sqlite3.connect(path, isolation_level=None)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(mutation)
        expected = [tuple(r) for r in connection.execute(REFERENCE).fetchall()]
        deadline = time.perf_counter() + LIMIT_S
        connection.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 10_000)
        columns, rows = None, None
        for statement in s.statements:
            try:
                cursor = connection.execute(statement)
                if cursor.description is not None:
                    columns = [d[0].lower() for d in cursor.description]
                    rows = [tuple(r) for r in cursor.fetchmany(10_001)]
            except sqlite3.Error as exc:
                if "interrupted" in str(exc):
                    raise CheckFailed("Your query did not finish in time.", raised="TimeLimitExceeded") from None
                raise CheckFailed(f"Your script raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
        return columns, rows, expected
    finally:
        connection.close()
        os.remove(path)


def same(a, b, tol=0.011):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            if abs(x - y) > tol:
                return False
        elif x != y:
            return False
    return True


def expect_variant(s, mutation, families):
    """Compare only the rows of the families the mutation adds, so that a hidden check fails for its own
    reason and not because of a mistake the visible checks already report."""
    columns, rows, expected = replay(s, mutation)
    if columns != COLUMNS:
        raise CheckFailed("Your result on the other data does not have the specified columns.")
    rows = [r for r in rows if r[0] in families]
    expected = [e for e in expected if e[0] in families]
    if len(rows) != len(expected) or not all(same(r, e) for r, e in zip(rows, expected)):
        raise CheckFailed(f"On the other data your rows for the added families are {rows}; they should be {expected}.")


def rows_by_family(s, first=False):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the grouped SELECT.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        if not first:
            raise CheckFailed("This check reads the six columns of the specification; fix the column names first.")
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); the specification asks for ({', '.join(COLUMNS)}), "
            "in that order."
        )
    got = {}
    for row in s.result.rows:
        if row[0] in got:
            raise CheckFailed(f"{row[0]} appears on more than one row. One output row should be one family.")
        got[row[0]] = row
    return got


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


@check("Six columns, named and ordered as specified", concept="sql.group_by")
def shape(s):
    rows_by_family(s, first=True)


@check(
    "Today's list: the four families whose segment does not match their holdings",
    concept="sql.having",
    feedback="The thresholds test each family's total, so they belong in HAVING, and each threshold applies to one "
    "segment only: UHNW below USD 20 million, HNW at or above USD 10 million, in converted dollars.",
)
def todays_list(s):
    got = rows_by_family(s)
    missing = sorted(set(EXPECTED) - set(got))
    extra = sorted(set(got) - set(EXPECTED))
    if missing or extra:
        raise CheckFailed(
            f"Your list is {sorted(got)}. Missing: {', '.join(missing) or 'none'}; should not be there: "
            f"{', '.join(map(str, extra)) or 'none'}."
        )


@check("aum_usd is each family's holdings in US dollars", category="numerical", concept="sql.group_by")
def family_totals(s):
    got = rows_by_family(s)
    for client_id, want in EXPECTED.items():
        if client_id in got:
            v = number(got[client_id][4], f"aum_usd for {client_id}")
            if abs(v - want[4]) > 0.011:
                raise CheckFailed(
                    f"`aum_usd` for {client_id} ({want[1]}) is {v:,.2f}; it should be {want[4]:,.2f}. Convert each "
                    "holding at its account currency's rate for 2026-10-30 (1.0 for USD) before adding."
                )


@check(
    "fee_change_usd is positive when a UHNW family would move up the fee scale",
    concept="sql.conditional_aggregation",
    feedback="For each holding, the change is its dollar value times the gap between the HNW and the UHNW rate for "
    "its account type. Pick the gap with a CASE on the account type inside the SUM.",
)
def fee_up(s):
    got = rows_by_family(s)
    for client_id in ["C027", "C017", "C003"]:
        if client_id in got:
            expect.close(number(got[client_id][5], "fee_change_usd"), EXPECTED[client_id][5], tol=0.011,
                         what=f"fee_change_usd for {client_id} ({EXPECTED[client_id][1]})")


@check(
    "fee_change_usd is negative when an HNW family would move to the lower UHNW scale",
    category="edge",
    concept="sql.conditional_aggregation",
    feedback="The sign says which way the fee moves: an HNW family moved to UHNW pays less, so its change is "
    "negative. The size uses the same rate gaps.",
)
def fee_down(s):
    got = rows_by_family(s)
    if "C021" in got:
        expect.close(number(got["C021"][5], "fee_change_usd"), EXPECTED["C021"][5], tol=0.011,
                     what="fee_change_usd for C021 (Bekker Family Trust)")


@check("The list matches the figures computed by hand", concept="sql.having")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=False)


@check("Sorted by aum_usd, largest first, then by client_id", concept="sql.group_by")
def sorted_rows(s):
    try:
        s.expect_result(REFERENCE, ordered=False)
    except CheckFailed:
        raise CheckFailed("The order is checked once the rows themselves are right; see the checks above.") from None
    try:
        s.expect_result(REFERENCE, ordered=True)
    except CheckFailed as exc:
        raise CheckFailed(f"{exc} Sort with `ORDER BY aum_usd DESC, client_id`.") from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.having",
    feedback="A hidden version of the data has UHNW families that have not invested anything yet. They hold "
    "nothing with the firm, so they belong on the list with 0.0. A family with no positions has no rows after "
    "inner joins, and its SUM is NULL after left joins; a NULL compared with a threshold is never true, so HAVING "
    "drops it silently. Start from clients, keep every family, and say what nothing means.",
)
def nothing_invested(s):
    expect_variant(s, NOTHING_INVESTED, {"C042", "C043", "C044"})


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="sql.conditional_aggregation",
    feedback="A hidden version of the data has families on either side of a threshold: one exactly at a threshold, "
    "and others above or below one only once their holdings are converted to dollars, including a family with "
    "accounts in several currencies and of every type. Read each threshold's wording exactly (less than, at or "
    "above), compare converted totals, and price each holding's fee change by its own account type.",
)
def thresholds(s):
    expect_variant(s, THRESHOLDS, {"C045", "C046", "C047", "C048", "C049"})
