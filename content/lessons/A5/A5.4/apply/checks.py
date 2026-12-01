import os
import shutil
import sqlite3
import time
import uuid

from qcheck import CheckFailed, check, expect

COLUMNS = ["account_id", "holder_id", "effective_share", "value_usd", "attributable_usd"]

# Written independently of the solution: the walk carries a comma-delimited path and starts from the root
# itself; account values come from correlated TOTAL() subqueries and a rates list with a USD row.
REFERENCE = """
WITH RECURSIVE
route(entity_id, share, trail) AS (
    SELECT 'OKF', 1.0, ',OKF,'
    UNION ALL
    SELECT o.owned_id, r.share * (o.percent / 100.0), r.trail || o.owned_id || ','
    FROM route r JOIN ownership o ON o.owner_id = r.entity_id
    WHERE instr(r.trail, ',' || o.owned_id || ',') = 0 AND length(r.trail) < 400
),
rate(currency, usd) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30' UNION ALL SELECT 'USD', 1.0
),
value(account_id, usd) AS (
    SELECT a.account_id,
           r.usd * ((SELECT TOTAL(market_value) FROM holdings h WHERE h.account_id = a.account_id)
                  + (SELECT TOTAL(amount) FROM transactions t WHERE t.account_id = a.account_id))
    FROM accounts a JOIN rate r ON r.currency = a.currency
)
SELECT ea.account_id, ea.entity_id AS holder_id,
       ROUND(SUM(route.share), 6) AS effective_share,
       ROUND(value.usd, 2) AS value_usd,
       ROUND(SUM(route.share) * value.usd, 2) AS attributable_usd
FROM route
JOIN entity_accounts ea ON ea.entity_id = route.entity_id
JOIN value ON value.account_id = ea.account_id
WHERE route.entity_id <> 'OKF'
GROUP BY ea.account_id, ea.entity_id, value.usd
ORDER BY ea.account_id
"""

# Computed in Python: a depth-first walk of the register from OKF (product along each route, sum across
# routes), with account values from pandas groupby on holdings and transactions.
BY_HAND = [
    ("ACC0002", "HVL", 0.2, 5755018.39, 1151003.68),
    ("ACC0026", "ADZ", 1.0, 4679542.13, 4679542.13),
    ("ACC0027", "OET", 1.0, 9951895.15, 9951895.15),
    ("ACC0053", "OFT", 1.0, 25452324.77, 25452324.77),
    ("ACC0073", "IKG", 1.0, 6424550.0, 6424550.0),
    ("ACC0074", "RPS", 0.45, 1886549.99, 848947.5),
]
EXPECTED = {row[0]: row for row in BY_HAND}
HOUSEHOLD_TOTAL = 48_508_263.23

# Three more companies between Lagos Lane and the Ridgeway SPV: the SPV is now seven levels below the
# household, with a 90 per cent link on the way.
DEEPER = """
INSERT INTO entities VALUES ('RPH', 'Ridgeway Property Holdings Ltd', 'company', NULL),
                            ('RPM', 'Ridgeway Midco Ltd', 'company', NULL),
                            ('RPB', 'Ridgeway Bidco Ltd', 'company', NULL);
DELETE FROM ownership WHERE owner_id = 'LLI' AND owned_id = 'RPS';
INSERT INTO ownership VALUES ('LLI', 'RPH', 60), ('RPH', 'RPM', 100), ('RPM', 'RPB', 90), ('RPB', 'RPS', 100);
"""
LIMIT_S = 1.5


def replay(s, mutation):
    """The player's statements and the reference, run on a copy of the untouched database with `mutation`."""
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


def rows_by_account(s, first=False):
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
            raise CheckFailed(
                f"{row[0]} appears on more than one row. An account reached by two routes is still one account: "
                "add the routes' shares up with GROUP BY before joining the accounts."
            )
        got[row[0]] = row
    return got


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


def share_of(got, account_id):
    return number(got[account_id][2], f"effective_share for {account_id}")


@check("Five columns, named and ordered as specified", concept="sql.recursive_ctes")
def shape(s):
    rows_by_account(s, first=True)


@check("Every account the household reaches, at every depth, and no other", concept="sql.recursive_ctes")
def reach(s):
    got = rows_by_account(s)
    missing = sorted(set(EXPECTED) - set(got))
    extra = sorted(set(got) - set(EXPECTED))
    notes = {
        "ACC0074": "ACC0074 is held four levels down (OKF, OFT, ADZ, LLI, RPS): the walk must repeat its step until "
        "there is nothing left below.",
        "ACC0002": "ACC0002 is held by Hartwell Ventures, a fifth of which belongs to the Okafor Family Trust: follow "
        "the register, not the client list.",
        "ACC0073": "ACC0073 is held by Ikenga Capital, owned half by each trust.",
    }
    if missing:
        message = f"Your result has no row for {', '.join(missing)}. " + " ".join(notes.get(m, "") for m in missing)
        if {"ACC0073", "ACC0074"} & set(missing):
            message += (
                " Note too that ACC0073 and ACC0074 were opened in October and have no transactions yet: an inner "
                "join to a per-account cash step drops them."
            )
        raise CheckFailed(message)
    if extra:
        raise CheckFailed(
            f"Your result includes {', '.join(map(str, extra))}, which no route from OKF reaches. Start the walk from "
            "the rows of `ownership` whose owner is 'OKF'."
        )


@check(
    "effective_share is a decimal: 100 per cent is 1.0",
    category="numerical",
    concept="sql.recursive_ctes",
    feedback="`percent` is stored as a percentage. Divide by 100.0 at every step, so that a share of the whole "
    "is 1.0 and multiplying two shares gives a share.",
)
def decimal_shares(s):
    got = rows_by_account(s)
    for account_id in got:
        v = share_of(got, account_id)
        if v > 1.0000001:
            raise CheckFailed(f"`effective_share` for {account_id} is {v}, more than the whole of it.")


@check(
    "An entity owned through two routes gets the shares of both",
    category="edge",
    concept="sql.recursive_ctes",
)
def two_routes(s):
    got = rows_by_account(s)
    if "ACC0073" not in got:
        raise CheckFailed("ACC0073 (held by Ikenga Capital) is missing; see the reach check.")
    v = share_of(got, "ACC0073")
    if abs(v - 0.5) < 1e-6:
        raise CheckFailed(
            "`effective_share` for ACC0073 is 0.5. Ikenga Capital is owned 50 per cent by each trust, and the household "
            "owns both trusts outright, so it owns all of Ikenga. Both routes arrive with share 0.5 at depth 2: "
            "`UNION` treats the second as a duplicate row and drops it, where `UNION ALL` keeps it. Then add the "
            "routes up with SUM."
        )
    expect.close(v, 1.0, tol=1e-6, what="effective_share for ACC0073")


@check("Shares multiply down a chain of ownership", concept="sql.recursive_ctes")
def multiply(s):
    got = rows_by_account(s)
    if "ACC0074" not in got:
        raise CheckFailed("ACC0074 (held by Ridgeway Property SPV) is missing; see the reach check.")
    v = share_of(got, "ACC0074")
    if abs(v - 0.45) > 1e-6:
        raise CheckFailed(
            f"`effective_share` for ACC0074 is {v}; it should be 0.45. The household owns all of Adaeze, Adaeze "
            "owns 75 per cent of Lagos Lane and Lagos Lane owns 60 per cent of Ridgeway: 1 x 0.75 x 0.6. Carry the "
            "running product in the walk, multiplying by each step's percent / 100.0."
        )


@check(
    "value_usd is holdings plus cash, and an account with no transactions has no cash",
    category="edge",
    concept="sql.ctes",
    feedback="Sum holdings and transactions per account in separate steps and LEFT JOIN both to the account, with "
    "COALESCE(..., 0): the two new Okafor accounts have holdings but no transactions yet.",
)
def values(s):
    got = rows_by_account(s)
    for account_id, want in EXPECTED.items():
        if account_id in got:
            v = got[account_id][3]
            if v is None:
                raise CheckFailed(f"`value_usd` for {account_id} is NULL.")
            if abs(number(v, "value_usd") - want[3]) > 0.011:
                raise CheckFailed(f"`value_usd` for {account_id} is {v:,.2f}; it should be {want[3]:,.2f}.")


@check("The rows add up to the household's attributable total, 48,508,263.23", concept="sql.recursive_ctes")
def total(s):
    got = rows_by_account(s)
    for account_id, want in EXPECTED.items():
        if account_id in got:
            expect.close(number(got[account_id][4], "attributable_usd"), want[4], tol=0.011,
                         what=f"attributable_usd for {account_id}")
    expect.close(sum(number(r[4], "attributable_usd") for r in got.values()), HOUSEHOLD_TOTAL, tol=0.05,
                 what="the sum of your attributable_usd column")


@check(
    "Deeper structures work too: three more companies below Lagos Lane",
    category="edge",
    concept="sql.recursive_ctes",
    feedback="This check inserts three companies between Lagos Lane and the Ridgeway SPV, putting the SPV seven "
    "levels below the household with a 90 per cent link on the way. A query with a fixed number of joins, or a depth "
    "guard below 30, stops too early.",
)
def deeper(s):
    columns, rows, expected = replay(s, DEEPER)
    if columns != COLUMNS:
        raise CheckFailed("On the deeper structure your result no longer has the specified columns.")
    mine = [r for r in rows if r[0] == "ACC0074"]
    want = [e for e in expected if e[0] == "ACC0074"][0]
    if not mine:
        raise CheckFailed("On the deeper structure your result has no row for ACC0074.")
    if abs(number(mine[0][2], "effective_share") - want[2]) > 1e-6:
        raise CheckFailed(f"On the deeper structure your share of ACC0074 is {mine[0][2]}; it should be {want[2]}.")


@check("The rows match the figures computed by hand, sorted by account_id", concept="sql.recursive_ctes")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
    s.expect_result(REFERENCE, ordered=True)
