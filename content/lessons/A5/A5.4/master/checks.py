import os
import shutil
import sqlite3
import time
import uuid

from qcheck import CheckFailed, check, expect

COLUMNS = ["household_id", "household", "base_currency", "accounts", "value_base"]

# Written independently of the solution: comma-delimited trails that start at the household itself,
# correlated TOTAL() subqueries for account values, and rates joined from a list with a USD row.
REFERENCE = """
WITH RECURSIVE
route(root, entity_id, share, trail, steps) AS (
    SELECT entity_id, entity_id, 1.0, ',' || entity_id || ',', 0 FROM entities WHERE kind = 'household'
    UNION ALL
    SELECT r.root, o.owned_id, r.share * (o.percent / 100.0), r.trail || o.owned_id || ',', r.steps + 1
    FROM route r JOIN ownership o ON o.owner_id = r.entity_id
    WHERE instr(r.trail, ',' || o.owned_id || ',') = 0 AND r.steps < 60
),
rate(currency, usd) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30' UNION ALL SELECT 'USD', 1.0
),
value(account_id, usd) AS (
    SELECT a.account_id,
           r.usd * ((SELECT TOTAL(market_value) FROM holdings h WHERE h.account_id = a.account_id)
                  + (SELECT TOTAL(amount) FROM transactions t WHERE t.account_id = a.account_id))
    FROM accounts a JOIN rate r ON r.currency = a.currency
),
reached(root, account_id, usd) AS (
    SELECT route.root, ea.account_id, route.share * value.usd
    FROM route
    JOIN entity_accounts ea ON ea.entity_id = route.entity_id
    JOIN value ON value.account_id = ea.account_id
    WHERE route.steps > 0
)
SELECT e.entity_id AS household_id, e.name AS household, e.base_currency,
       (SELECT COUNT(DISTINCT account_id) FROM reached WHERE root = e.entity_id) AS accounts,
       ROUND((SELECT TOTAL(usd) FROM reached WHERE root = e.entity_id) / base.usd, 2) AS value_base
FROM entities e JOIN rate base ON base.currency = e.base_currency
WHERE e.kind = 'household'
ORDER BY e.entity_id
"""

# Computed in Python: a depth-first walk of the register from each household (product along each route,
# sum across routes, never re-entering an entity on the route), account values from pandas, converted by
# dividing by the base currency's US dollars per unit.
BY_HAND = [
    ("HRT", "Hartwell household", "GBP", 3, 17386602.9),
    ("LDQ", "Lindqvist household", "EUR", 3, 18194139.98),
    ("OKF", "Okafor household", "USD", 6, 48508263.23),
]
EXPECTED = {row[0]: row for row in BY_HAND}

# Two loops typed into the register: the Ridgeway SPV owning a tenth of its own grandparent, and Hartwell
# Ventures owning 5 per cent of the company that owns it. The second opens a new route for the Okafors.
LOOPS = """
INSERT INTO ownership VALUES ('RPS', 'ADZ', 10), ('HVL', 'HFO', 5);
"""

# A chain of twenty companies, each 95 per cent owned by the one above, below the Lindqvist Foundation;
# the last holds a new account. The account is 21 levels below the household.
DEEP = """
INSERT INTO entities VALUES ('D01', 'Lindqvist Skog Holding 1 AB', 'company', NULL), ('D02', 'Lindqvist Skog Holding 2 AB', 'company', NULL), ('D03', 'Lindqvist Skog Holding 3 AB', 'company', NULL), ('D04', 'Lindqvist Skog Holding 4 AB', 'company', NULL), ('D05', 'Lindqvist Skog Holding 5 AB', 'company', NULL), ('D06', 'Lindqvist Skog Holding 6 AB', 'company', NULL), ('D07', 'Lindqvist Skog Holding 7 AB', 'company', NULL), ('D08', 'Lindqvist Skog Holding 8 AB', 'company', NULL), ('D09', 'Lindqvist Skog Holding 9 AB', 'company', NULL), ('D10', 'Lindqvist Skog Holding 10 AB', 'company', NULL), ('D11', 'Lindqvist Skog Holding 11 AB', 'company', NULL), ('D12', 'Lindqvist Skog Holding 12 AB', 'company', NULL), ('D13', 'Lindqvist Skog Holding 13 AB', 'company', NULL), ('D14', 'Lindqvist Skog Holding 14 AB', 'company', NULL), ('D15', 'Lindqvist Skog Holding 15 AB', 'company', NULL), ('D16', 'Lindqvist Skog Holding 16 AB', 'company', NULL), ('D17', 'Lindqvist Skog Holding 17 AB', 'company', NULL), ('D18', 'Lindqvist Skog Holding 18 AB', 'company', NULL), ('D19', 'Lindqvist Skog Holding 19 AB', 'company', NULL), ('D20', 'Lindqvist Skog Holding 20 AB', 'company', NULL);
INSERT INTO ownership VALUES ('LFN', 'D01', 95), ('D01', 'D02', 95), ('D02', 'D03', 95), ('D03', 'D04', 95), ('D04', 'D05', 95), ('D05', 'D06', 95), ('D06', 'D07', 95), ('D07', 'D08', 95), ('D08', 'D09', 95), ('D09', 'D10', 95), ('D10', 'D11', 95), ('D11', 'D12', 95), ('D12', 'D13', 95), ('D13', 'D14', 95), ('D14', 'D15', 95), ('D15', 'D16', 95), ('D16', 'D17', 95), ('D17', 'D18', 95), ('D18', 'D19', 95), ('D19', 'D20', 95);
INSERT INTO accounts VALUES ('ACC0075', 'C003', 'discretionary', 'EUR', '2026-10-05');
INSERT INTO holdings VALUES ('ACC0075', 'ASE', 50000, 52.10, 2750000.00), ('ACC0075', 'SBT', 30000, 70.40, 2250000.00);
INSERT INTO entity_accounts VALUES ('ACC0075', 'D20');
"""

# A household whose only trust holds no account yet.
EMPTY = """
INSERT INTO entities VALUES ('BKR', 'Bekker household', 'household', 'ZAR'), ('BFT', 'Bekker Family Trust', 'trust', NULL);
INSERT INTO ownership VALUES ('BKR', 'BFT', 100);
"""

LIMIT_S = 1.5


def replay(s, mutation):
    """The player's statements and the reference, run on a copy of the untouched database with `mutation`.
    A progress handler stops a query that runs away, which a loop in the register can cause."""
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
        return columns, rows or [], expected
    finally:
        connection.close()
        os.remove(path)


def same(a, b, tol=0.011):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
            if abs(x - y) > tol:
                return False
        elif x != y:
            return False
    return True


def expect_variant(s, mutation, households):
    """Compare what the variant changes, household by household, against what it changes in the reference:
    the number of accounts gained and the factor by which the value grows. Comparing changes rather than
    levels means a hidden check fails for its own reason, not for a mistake the visible checks report."""
    base_columns, base_rows, base_expected = replay(s, "")
    columns, rows, expected = replay(s, mutation)
    if columns != COLUMNS:
        raise CheckFailed("On the other register your result does not have the specified columns.")
    mine_base = {r[0]: r for r in base_rows} if base_columns == COLUMNS else {}
    mine = {r[0]: r for r in rows}
    want_base = {e[0]: e for e in base_expected}
    want = {e[0]: e for e in expected}
    for household_id in sorted(households):
        if household_id not in mine:
            raise CheckFailed(f"On the other register your result has no row for {household_id}.")
        got, target = mine[household_id], want[household_id]
        if household_id not in want_base:
            if not same(got[3:], target[3:]):
                raise CheckFailed(f"On the other register your row for {household_id} is {got}; it should be {target}.")
            continue
        before = mine_base.get(household_id)
        if before is None:
            raise CheckFailed(f"Your result has no row for {household_id} on the visible register.")
        gained, should_gain = number(got[3], "accounts") - number(before[3], "accounts"), target[3] - want_base[household_id][3]
        if gained != should_gain:
            raise CheckFailed(f"On the other register {household_id} gains {gained} accounts; it should gain {should_gain}.")
        if not number(before[4], "value_base"):
            raise CheckFailed(f"Your value for {household_id} on the visible register is zero.")
        factor = number(got[4], "value_base") / before[4]
        should = target[4] / want_base[household_id][4]
        if abs(factor - should) > 1e-6:
            raise CheckFailed(f"On the other register {household_id}'s value changes by a factor of {factor:.6f}; it should be {should:.6f}.")


def rows_by_household(s, first=False):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        if not first:
            raise CheckFailed("This check reads the five columns of the specification; fix the column names first.")
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); the specification asks for ({', '.join(COLUMNS)}), "
            "in that order."
        )
    got = {}
    for row in s.result.rows:
        if row[0] in got:
            raise CheckFailed(f"{row[0]} appears on more than one row. One row is one household.")
        got[row[0]] = row
    return got


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


@check("Five columns, named and ordered as specified", concept="sql.ctes")
def shape(s):
    rows_by_household(s, first=True)


@check(
    "One row for each household in the register",
    concept="sql.recursive_ctes",
    feedback="Start the walk from every entity whose kind is 'household', and keep the household's id on every row "
    "of the walk so that the routes can be added up per household.",
)
def households(s):
    got = rows_by_household(s)
    if sorted(got) != sorted(EXPECTED):
        raise CheckFailed(f"Your households are {sorted(map(str, got))}; the register has {sorted(EXPECTED)}.")


@check("The Okafor household: six accounts and 48,508,263.23 US dollars", concept="sql.recursive_ctes")
def okafor(s):
    got = rows_by_household(s)
    if "OKF" not in got:
        raise CheckFailed("There is no row for OKF.")
    row = got["OKF"]
    expect.close(number(row[4], "value_base for OKF"), EXPECTED["OKF"][4], tol=0.011, what="value_base for OKF")


@check(
    "Each account counts once, however many routes reach it",
    category="edge",
    concept="sql.group_by",
    feedback="Ikenga Capital's account is reached through both Okafor trusts. Two routes are two rows of the walk, "
    "so count accounts with COUNT(DISTINCT ...).",
)
def accounts_once(s):
    got = rows_by_household(s)
    for household_id, want in EXPECTED.items():
        if household_id in got:
            expect.equal(got[household_id][3], want[3], what=f"accounts for {household_id}")


@check(
    "Values are expressed in each household's base currency",
    category="numerical",
    concept="sql.subqueries",
)
def base_currency(s):
    got = rows_by_household(s)
    rate = {"LDQ": 1.067683, "HRT": 1.230671}  # EUR and GBP, US dollars per unit on 2026-10-30
    usd = {h: EXPECTED[h][4] * r for h, r in rate.items()}  # the same values in US dollars
    for household_id in ["LDQ", "HRT"]:
        if household_id not in got:
            continue
        v = number(got[household_id][4], f"value_base for {household_id}")
        want = EXPECTED[household_id][4]
        if abs(v - usd[household_id]) < 1.0:
            raise CheckFailed(
                f"`value_base` for {household_id} is {v:,.2f}, which is the value in US dollars. Divide by the base "
                f"currency's `usd_per_unit` for 2026-10-30."
            )
        if v > usd[household_id] * 1.01:
            raise CheckFailed(
                f"`value_base` for {household_id} is {v:,.2f}, more than its value in US dollars, "
                f"{usd[household_id]:,.2f}. A euro or a pound is worth more than a dollar, so there are fewer of them: "
                "divide by `usd_per_unit`, do not multiply."
            )
        if abs(v - want) > 0.011:
            raise CheckFailed(f"`value_base` for {household_id} is {v:,.2f}; it should be {want:,.2f}.")


@check(
    "The Lindqvist household spans two client records, with half of the estate",
    concept="sql.recursive_ctes",
    feedback="The register, not the client list, decides what a household owns: the Lindqvist Foundation (client "
    "C003) belongs to the household outright and the Lindqvist Estate (client C031) half.",
)
def lindqvist(s):
    got = rows_by_household(s)
    if "LDQ" in got:
        expect.equal(got["LDQ"][3], 3, what="accounts for LDQ")


@check("The result matches the figures computed by hand, sorted by household_id", concept="sql.recursive_ctes")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
    s.expect_result(REFERENCE, ordered=True)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.recursive_ctes",
    feedback="A hidden register contains loops: a company that owns part of an entity above it. A walk with no "
    "guard never finishes. A depth limit alone makes it finish but counts every lap of the loop again until the "
    "limit, overstating the household. The rule is that a route never passes through the same entity twice: carry "
    "the route's path, with a delimiter on both sides of each id, and refuse a step into an id already on it.",
)
def loops(s):
    expect_variant(s, LOOPS, {"OKF", "HRT"})


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.recursive_ctes",
    feedback="A hidden register has a structure much deeper than any you can see, with an account held more than "
    "twenty levels below its household. The specification asks for at least 30 levels: a fixed number of joins, or "
    "a depth guard set just above today's deepest structure, stops too early.",
)
def deep(s):
    expect_variant(s, DEEP, {"LDQ"})


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.anti_joins",
    feedback="A hidden register has a household whose structure reaches no account yet. It still belongs in the "
    "report, with 0 accounts and 0.0: start the final query from the households and LEFT JOIN what they reach, and "
    "make sure a missing sum becomes zero and a currency with no accounts still finds its rate.",
)
def empty(s):
    expect_variant(s, EMPTY, {"BKR"})
