import os
import shutil
import sqlite3
import time
import uuid

from qcheck import CheckFailed, check, expect

COLUMNS = ["account_id", "client_id", "holdings_usd", "cash_usd", "value_usd", "share_of_firm", "traded_since_july"]

# Written independently of the solution: a rates list with a USD row, and correlated TOTAL() subqueries
# per account instead of grouped steps.
REFERENCE = """
WITH rate(currency, usd) AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30'
    UNION ALL SELECT 'USD', 1.0
), v AS (
    SELECT a.account_id, a.client_id,
           r.usd * (SELECT TOTAL(h.market_value) FROM holdings h WHERE h.account_id = a.account_id) AS hu,
           r.usd * (SELECT TOTAL(t.amount) FROM transactions t WHERE t.account_id = a.account_id) AS cu,
           (SELECT COUNT(*) FROM transactions t
             WHERE t.account_id = a.account_id AND t.type IN ('BUY', 'SELL') AND t.date >= '2026-07-01') > 0 AS traded
    FROM accounts a JOIN rate r ON r.currency = a.currency
)
SELECT account_id, client_id, ROUND(hu, 2) AS holdings_usd, ROUND(cu, 2) AS cash_usd, ROUND(hu + cu, 2) AS value_usd,
       ROUND((hu + cu) / (SELECT TOTAL(hu + cu) FROM v), 6) AS share_of_firm, traded AS traded_since_july
FROM v
ORDER BY account_id
"""

# Computed with pandas (holdings and transactions each grouped by account, converted at the 30 October
# rates; the flag from a boolean mask on type and date), independently of any SQL.
BY_HAND = [
    ('ACC0001', 'C007', 12233370.62, 433030.84, 12666401.46, 0.02485, 1),
    ('ACC0002', 'C007', 5696695.1, 58323.29, 5755018.39, 0.011291, 1),
    ('ACC0003', 'C008', 750000.44, 28519.47, 778519.91, 0.001527, 1),
    ('ACC0004', 'C010', 4015774.23, 140653.71, 4156427.94, 0.008154, 1),
    ('ACC0005', 'C016', 1949795.43, 121225.83, 2071021.26, 0.004063, 0),
    ('ACC0006', 'C021', 4944218.02, 46290.79, 4990508.82, 0.009791, 1),
    ('ACC0007', 'C024', 4817748.07, 156693.17, 4974441.24, 0.009759, 1),
    ('ACC0008', 'C030', 2744058.55, 131939.33, 2875997.88, 0.005642, 0),
    ('ACC0009', 'C001', 1608166.65, 89784.17, 1697950.82, 0.003331, 0),
    ('ACC0010', 'C009', 9654943.81, 575376.08, 10230319.9, 0.02007, 1),
    ('ACC0011', 'C017', 8620430.0, 470191.81, 9090621.81, 0.017834, 1),
    ('ACC0012', 'C018', 1453619.01, 44781.56, 1498400.58, 0.00294, 1),
    ('ACC0013', 'C020', 17272609.5, 539956.25, 17812565.75, 0.034946, 1),
    ('ACC0014', 'C021', 5938754.8, 214460.77, 6153215.57, 0.012072, 1),
    ('ACC0015', 'C025', 2224023.0, 97211.12, 2321234.12, 0.004554, 0),
    ('ACC0016', 'C028', 6147869.7, 317069.25, 6464938.95, 0.012683, 1),
    ('ACC0017', 'C031', 943683.19, 55918.59, 999601.79, 0.001961, 1),
    ('ACC0018', 'C032', 1720308.59, 70307.68, 1790616.28, 0.003513, 1),
    ('ACC0019', 'C005', 4343035.45, 286295.59, 4629331.04, 0.009082, 1),
    ('ACC0020', 'C022', 24015538.0, 903456.12, 24918994.12, 0.048887, 1),
    ('ACC0021', 'C023', 28267968.7, 588260.94, 28856229.65, 0.056612, 1),
    ('ACC0022', 'C026', 3439200.7, 216241.51, 3655442.21, 0.007171, 1),
    ('ACC0023', 'C009', 9728613.89, 673819.42, 10402433.31, 0.020408, 1),
    ('ACC0024', 'C011', 1846688.91, 121104.08, 1967792.99, 0.003861, 1),
    ('ACC0025', 'C011', 3923211.5, 290596.81, 4213808.31, 0.008267, 1),
    ('ACC0026', 'C012', 4481178.51, 198363.62, 4679542.13, 0.009181, 1),
    ('ACC0027', 'C012', 9419138.64, 532756.52, 9951895.15, 0.019524, 1),
    ('ACC0028', 'C014', 13261354.01, 751523.25, 14012877.26, 0.027491, 1),
    ('ACC0029', 'C017', 10306400.8, 492349.94, 10798750.74, 0.021186, 1),
    ('ACC0030', 'C019', 5205389.0, 123400.68, 5328789.68, 0.010454, 0),
    ('ACC0031', 'C020', 13690220.6, 151589.54, 13841810.14, 0.027156, 0),
    ('ACC0032', 'C023', 6846998.1, 212683.13, 7059681.23, 0.01385, 1),
    ('ACC0033', 'C025', 2685777.08, 100004.18, 2785781.26, 0.005465, 1),
    ('ACC0034', 'C006', 2135691.8, 90954.13, 2226645.93, 0.004368, 1),
    ('ACC0035', 'C013', 1534446.51, 124818.44, 1659264.95, 0.003255, 1),
    ('ACC0036', 'C029', 1257793.95, 92378.9, 1350172.85, 0.002649, 1),
    ('ACC0037', 'C002', 791980.97, 48000.17, 839981.14, 0.001648, 1),
    ('ACC0038', 'C019', 2879683.91, 76135.17, 2955819.08, 0.005799, 1),
    ('ACC0039', 'C027', 6521674.79, 139806.98, 6661481.77, 0.013069, 1),
    ('ACC0040', 'C004', 3231552.28, 65037.65, 3296589.93, 0.006467, 0),
    ('ACC0041', 'C004', 18074202.0, 1100303.46, 19174505.46, 0.037618, 1),
    ('ACC0042', 'C010', 2494865.2, 10004.46, 2504869.66, 0.004914, 1),
    ('ACC0043', 'C022', 5606971.53, 147027.66, 5753999.2, 0.011289, 0),
    ('ACC0044', 'C023', 7558374.9, 256577.12, 7814952.02, 0.015332, 1),
    ('ACC0045', 'C024', 2585210.2, 58554.67, 2643764.87, 0.005187, 1),
    ('ACC0046', 'C004', 9813135.14, 363716.06, 10176851.2, 0.019966, 1),
    ('ACC0047', 'C009', 8748409.1, 665962.9, 9414372.0, 0.01847, 1),
    ('ACC0048', 'C028', 1723555.49, 67544.21, 1791099.71, 0.003514, 1),
    ('ACC0049', 'C030', 1197628.1, 54560.1, 1252188.2, 0.002457, 1),
    ('ACC0050', 'C015', 1886550.71, 60425.55, 1946976.26, 0.00382, 1),
    ('ACC0051', 'C003', 10519106.32, 364293.97, 10883400.29, 0.021352, 1),
    ('ACC0052', 'C007', 6338401.15, 90378.0, 6428779.16, 0.012612, 1),
    ('ACC0053', 'C012', 24172211.0, 1280113.77, 25452324.77, 0.049934, 1),
    ('ACC0054', 'C014', 10759136.05, 103183.3, 10862319.35, 0.02131, 1),
    ('ACC0055', 'C026', 1195780.26, 92608.72, 1288388.98, 0.002528, 0),
    ('ACC0056', 'C033', 1891450.75, 74973.45, 1966424.2, 0.003858, 1),
    ('ACC0057', 'C034', 5985372.61, 420165.99, 6405538.6, 0.012567, 0),
    ('ACC0058', 'C018', 7425762.98, 373515.06, 7799278.04, 0.015301, 1),
    ('ACC0059', 'C014', 22409247.6, 817367.93, 23226615.53, 0.045567, 1),
    ('ACC0060', 'C022', 43723696.0, 462490.52, 44186186.52, 0.086687, 1),
    ('ACC0061', 'C003', 7694712.3, 347660.47, 8042372.77, 0.015778, 1),
    ('ACC0062', 'C035', 6730191.25, 86680.38, 6816871.63, 0.013374, 1),
    ('ACC0063', 'C037', 1745542.16, 44553.42, 1790095.58, 0.003512, 1),
    ('ACC0064', 'C027', 13029513.2, 333147.35, 13362660.55, 0.026216, 1),
    ('ACC0065', 'C036', 3033107.56, 96420.45, 3129528.01, 0.00614, 1),
    ('ACC0066', 'C008', 2460662.5, 128693.33, 2589355.83, 0.00508, 1),
    ('ACC0067', 'C032', 1712174.7, 53549.46, 1765724.16, 0.003464, 1),
    ('ACC0068', 'C038', 2574594.0, 106321.52, 2680915.52, 0.00526, 1),
    ('ACC0069', 'C039', 1749092.9, 12757.13, 1761850.03, 0.003456, 1),
    ('ACC0070', 'C040', 2063092.96, 23072.91, 2086165.86, 0.004093, 1),
    ('ACC0071', 'C041', 1515655.2, 49339.91, 1564995.11, 0.00307, 0),
    ('ACC0072', 'C039', 703592.23, 33561.01, 737153.24, 0.001446, 1),
]
EXPECTED = {row[0]: row for row in BY_HAND}
HOLDINGS_TOTAL = 491_670_604.90
CASH_TOTAL = 18_050_834.75
FIRM_TOTAL = 509_721_439.65

# Accounts the visible data does not have: one with shares but no transactions yet (an in-specie
# transfer), one with cash movements but no shares and no trades, and one sold on 1 July 2026 exactly.
ONE_SIDE_MISSING = """
INSERT INTO accounts VALUES ('ACC0073', 'C012', 'discretionary', 'USD', '2026-10-01'),
                            ('ACC0074', 'C041', 'advisory', 'GBP', '2026-10-15'),
                            ('ACC0075', 'C041', 'advisory', 'EUR', '2026-06-15');
INSERT INTO holdings VALUES ('ACC0073', 'EMW', 30000, 58.4120, 1957800.00);
INSERT INTO transactions VALUES
    ('T900001', 'ACC0074', '2026-10-15', 'DEPOSIT', NULL, NULL, NULL, 250000.00, 'GBP'),
    ('T900002', 'ACC0074', '2026-10-20', 'WITHDRAWAL', NULL, NULL, NULL, -10000.00, 'GBP'),
    ('T900003', 'ACC0075', '2026-06-15', 'DEPOSIT', NULL, NULL, NULL, 500000.00, 'EUR'),
    ('T900004', 'ACC0075', '2026-06-30', 'BUY', 'ASE', 1000, 55.00, -55000.00, 'EUR'),
    ('T900005', 'ACC0075', '2026-07-01', 'SELL', 'ASE', 1000, 56.00, 56000.00, 'EUR');
"""
ADDED = {"ACC0073", "ACC0074", "ACC0075"}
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
            raise CheckFailed("This check reads the seven columns of the brief; fix the column names first.")
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}), in that "
            "order. Name each computed column with `AS`."
        )
    got = {}
    for row in s.result.rows:
        if row[0] in got:
            raise CheckFailed(
                f"{row[0]} appears on more than one row. One row is one account: has a join to holdings or "
                "transactions repeated it?"
            )
        got[row[0]] = row
    return got


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


def column_total(got, index):
    return sum(number(row[index], COLUMNS[index]) for row in got.values())


@check("One row per account, with the seven columns named and ordered as specified", concept="sql.ctes")
def shape(s):
    got = rows_by_account(s, first=True)
    missing = sorted(set(EXPECTED) - set(got))
    if missing:
        raise CheckFailed(
            f"{len(missing)} accounts have no row, for example {missing[0]}. Start from `accounts` so that every "
            "account appears once."
        )


@check("holdings_usd counts each holding once, converted at the 30 October rate", concept="sql.ctes")
def holdings(s):
    got = rows_by_account(s)
    total = column_total(got, 2)
    if total > HOLDINGS_TOTAL * 1.5:
        raise CheckFailed(
            f"Your `holdings_usd` adds up to {total:,.2f}, several times the firm's 491,670,604.90. Holdings and "
            "transactions joined in one FROM repeat every holding once per transaction. Sum the holdings per "
            "account in a step of their own, before they meet the transactions."
        )
    for account_id, want in EXPECTED.items():
        if account_id in got:
            v = number(got[account_id][2], f"holdings_usd for {account_id}")
            if abs(v - want[2]) > 0.011:
                raise CheckFailed(
                    f"`holdings_usd` for {account_id} is {v:,.2f}; it should be {want[2]:,.2f}. Convert at the "
                    "account currency's rate for 2026-10-30, 1.0 for USD."
                )


@check("cash_usd counts each transaction once, converted at the 30 October rate", concept="sql.ctes")
def cash(s):
    got = rows_by_account(s)
    total = column_total(got, 3)
    if total > CASH_TOTAL * 1.5:
        raise CheckFailed(
            f"Your `cash_usd` adds up to {total:,.2f}; the firm's cash is 18,050,834.75. Each transaction has been "
            "counted once per holding in its account. Sum the transactions per account in a step of their own."
        )
    for account_id, want in EXPECTED.items():
        if account_id in got:
            v = number(got[account_id][3], f"cash_usd for {account_id}")
            if abs(v - want[3]) > 0.011:
                raise CheckFailed(
                    f"`cash_usd` for {account_id} is {v:,.2f}; it should be {want[3]:,.2f}: the sum of all the "
                    "account's transaction amounts, converted to dollars."
                )


@check("value_usd is holdings plus cash, and the firm comes to 509,721,439.65", category="numerical", concept="sql.ctes")
def value(s):
    got = rows_by_account(s)
    for account_id, want in EXPECTED.items():
        if account_id in got:
            expect.close(number(got[account_id][4], "value_usd"), want[4], tol=0.011, what=f"value_usd for {account_id}")
    expect.close(column_total(got, 4), FIRM_TOTAL, tol=0.5, what="the sum of your value_usd column")


@check(
    "share_of_firm divides by the whole firm's value",
    category="numerical",
    concept="sql.subqueries",
    feedback="The denominator is one number, the same on every row: the sum of every account's value. A scalar "
    "subquery over the step that holds the values gives it, e.g. `(SELECT SUM(...) FROM valued)`.",
)
def share(s):
    got = rows_by_account(s)
    total = column_total(got, 5)
    if total > 1.5:
        raise CheckFailed(
            f"Your shares add up to {total:,.4f}; the shares of one firm add up to 1. Divide by the whole firm's "
            "value, and keep each share a decimal (0.01 is one per cent)."
        )
    for account_id, want in EXPECTED.items():
        if account_id in got:
            v = number(got[account_id][5], f"share_of_firm for {account_id}")
            if abs(v - want[5]) > 0.0000011:
                raise CheckFailed(f"`share_of_firm` for {account_id} is {v}; it should be {want[5]}.")


@check(
    "traded_since_july flags the accounts with a purchase or sale from 1 July 2026",
    concept="sql.subqueries",
    feedback="`EXISTS (SELECT 1 FROM transactions AS t WHERE t.account_id = <the outer account> AND ...)` is 1 if "
    "any such row exists and 0 otherwise. Deposits, withdrawals, dividends and fees are not trades.",
)
def traded(s):
    got = rows_by_account(s)
    quiet = sorted(a for a, row in got.items() if row[6] in (0, False))
    want = sorted(a for a, row in EXPECTED.items() if row[6] == 0)
    if any(row[6] not in (0, 1) for row in got.values()):
        raise CheckFailed("`traded_since_july` should be 1 or 0 on every row.")
    if quiet != want:
        raise CheckFailed(f"{len(quiet)} accounts have `traded_since_july` = 0; there should be {len(want)}: {', '.join(want)}.")


@check(
    "An account missing holdings or transactions still gets its row, with 0.0 for what it lacks",
    category="edge",
    concept="sql.anti_joins",
    feedback="This check adds three accounts: one with shares transferred in and no transactions, one with a deposit "
    "and a withdrawal but no shares or trades, and one whose only sale is dated 1 July 2026. Start from `accounts`, "
    "LEFT JOIN each per-account step, and COALESCE a missing sum to 0.",
)
def one_side_missing(s):
    columns, rows, expected = replay(s, ONE_SIDE_MISSING)
    if columns != COLUMNS:
        raise CheckFailed("With three extra accounts in the data, your result no longer has the specified columns.")
    got = {r[0]: r for r in rows if r[0] in ADDED}
    want = {e[0]: e for e in expected if e[0] in ADDED}
    for account_id, row in want.items():
        if account_id not in got:
            raise CheckFailed(f"With three extra accounts in the data, {account_id} has no row in your result.")
        for index in (2, 3, 4, 6):
            mine = got[account_id][index]
            if mine is None or abs(number(mine, COLUMNS[index]) - row[index]) > 0.011:
                raise CheckFailed(f"For the added account {account_id}, `{COLUMNS[index]}` is {mine!r}; it should be {row[index]!r}.")


@check("The result matches the figures computed by hand", concept="sql.ctes")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=False)


@check("Sorted by account_id", concept="sql.ctes")
def sorted_rows(s):
    try:
        s.expect_result(REFERENCE, ordered=False)
    except CheckFailed:
        raise CheckFailed("The order is checked once the rows themselves are right; see the checks above.") from None
    try:
        s.expect_result(REFERENCE, ordered=True)
    except CheckFailed as exc:
        raise CheckFailed(f"{exc} Sort with `ORDER BY account_id`.") from None
