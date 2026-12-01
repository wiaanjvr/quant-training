from qcheck import CheckFailed, check

COLUMNS = ["transaction_id", "date", "security", "description", "amount"]

# Written independently of the solution: the account is found through its key, the period with explicit
# comparisons, the exclusion with SQLite's null-safe IS NOT, and the text with CASE.
REFERENCE = """
SELECT transaction_id AS transaction_id,
       date AS date,
       CASE WHEN ticker IS NULL THEN 'CASH' ELSE ticker END AS security,
       CASE WHEN ticker IS NULL THEN type ELSE type || ' ' || quantity || ' ' || ticker END AS description,
       amount AS amount
FROM transactions
WHERE account_id = (SELECT account_id FROM accounts WHERE client_id = 'C014' AND account_type = 'trust')
  AND date >= '2026-04-01' AND date <= '2026-06-30'
  AND ticker IS NOT 'TMH'
ORDER BY date, transaction_id
"""

# Read off the custodian's movement list for ACC0054 by hand: twelve movements in the quarter, three of
# them in TMH (T005303, T005420, T005440).
BY_HAND = [
    ("T004873", "2026-04-02", "CASH", "WITHDRAWAL", -69000.0),
    ("T004926", "2026-04-06", "KSC", "DIVIDEND 4130 KSC", 23359.69),
    ("T004927", "2026-04-06", "NGB", "DIVIDEND 11700 NGB", 129347.01),
    ("T005300", "2026-05-18", "JNF", "SELL 3600 JNF", 411588.0),
    ("T005301", "2026-05-18", "NGB", "BUY 710 NGB", -154922.0),
    ("T005302", "2026-05-18", "ABE", "BUY 2500 ABE", -117175.0),
    ("T005336", "2026-05-20", "ABE", "DIVIDEND 30330 ABE", 146809.33),
    ("T005441", "2026-06-02", "ELB", "BUY 920 ELB", -43746.0),
    ("T005623", "2026-06-30", "CASH", "FEE", -15759.36),
]
EXPECTED = {row[0]: row for row in BY_HAND}
TMH_LINES = {"T005303", "T005420", "T005440"}
CASH_LINES = {"T004873", "T005623"}


def rows_by_id(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT on `transactions`.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        raise CheckFailed(
            f"This check needs the specified columns first. Yours are ({', '.join(s.result.columns)}); Camille asks "
            f"for ({', '.join(COLUMNS)}). Name computed columns with `AS`."
        )
    return {row[0]: row for row in s.result.rows}


@check("The columns are the ones Camille specified, in her order", concept="sql.select")
def columns(s):
    rows_by_id(s)


@check("Only the trust account's movements, inside the quarter", concept="sql.relational_model")
def right_account(s):
    got = rows_by_id(s)
    allowed = {row[0] for row in s.query(
        "SELECT transaction_id FROM transactions WHERE account_id = 'ACC0054' "
        "AND date >= '2026-04-01' AND date <= '2026-06-30'", fresh=True).rows}
    stray = sorted(set(got) - allowed)
    if stray:
        raise CheckFailed(
            f"Your result includes {len(stray)} movement{'s' if len(stray) > 1 else ''} (such as {stray[0]}) that "
            "did not happen on the trust account in the quarter. Client C014 has three accounts and only one of "
            "them is a trust: find it in `accounts` and filter `transactions` on its `account_id`."
        )


@check("No Tamar Homeware line appears", concept="sql.select")
def tmh_excluded(s):
    got = rows_by_id(s)
    found = sorted(TMH_LINES & set(got))
    if found:
        raise CheckFailed(f"{', '.join(found)} {'is a' if len(found) == 1 else 'are'} TMH line{'s' if len(found) > 1 else ''}, which belong on the separate schedule.")


@check("Cash movements survive the Tamar Homeware exclusion", concept="sql.null_semantics")
def cash_kept(s):
    got = rows_by_id(s)
    missing = sorted(CASH_LINES - set(got))
    if len(missing) == len(CASH_LINES):
        raise CheckFailed(
            "The withdrawal on 2 April and the fee on 30 June are both missing. A cash movement has no ticker, so "
            "`ticker <> 'TMH'` (or `NOT IN ('TMH')`) is NULL for it, not TRUE, and WHERE drops it. Ask for it: "
            "keep the rows with no ticker, or whose ticker is not TMH."
        )
    if "T004873" in missing:
        raise CheckFailed("The withdrawal on 2 April (T004873) is missing, but it is a movement on the account in the quarter.")


@check(
    "The quarter-end fee on 30 June is included",
    category="edge",
    concept="sql.select",
)
def quarter_end(s):
    got = rows_by_id(s)
    if "T004873" in got and "T005623" not in got:
        raise CheckFailed(
            "The fee charged on 30 June 2026 (T005623) is missing. The quarter includes its last day: `BETWEEN` "
            "includes both ends, but `date < '2026-06-30'` stops a day short."
        )
    if "T005623" not in got:
        raise CheckFailed("The fee on 30 June is missing; the check on cash movements explains why.")


@check("security reads CASH where a movement has no ticker", concept="sql.null_semantics")
def security_column(s):
    got = rows_by_id(s)
    for tid, want in EXPECTED.items():
        if tid in got and got[tid][2] != want[2]:
            raise CheckFailed(
                f"For {tid}, `security` is {got[tid][2]!r}; it should be {want[2]!r}. COALESCE returns its first "
                "argument that is not NULL, which is exactly 'the ticker, or CASH'."
            )


@check(
    "A cash movement's description is its type, not NULL",
    category="edge",
    concept="sql.null_semantics",
)
def cash_description(s):
    got = rows_by_id(s)
    for tid in sorted(CASH_LINES & set(got)):
        if got[tid][3] != EXPECTED[tid][3]:
            raise CheckFailed(
                f"For the cash movement {tid}, `description` is {got[tid][3]!r}; it should be {EXPECTED[tid][3]!r}. "
                "`||` returns NULL when any part is NULL, so `type || ' ' || ticker` is NULL for every movement "
                "without a ticker. Build the security part on its own and COALESCE it to empty text."
            )


@check("A security movement's description reads like BUY 2500 ABE", concept="sql.select")
def security_description(s):
    got = rows_by_id(s)
    for tid, want in EXPECTED.items():
        if tid in got and tid not in CASH_LINES and got[tid][3] != want[3]:
            raise CheckFailed(
                f"For {tid}, `description` is {got[tid][3]!r}; it should be {want[3]!r}: the type, the quantity and "
                "the ticker, separated by single spaces."
            )


@check("Every movement, in date and transaction order, matches an independent query", concept="sql.select")
def reference(s):
    rows_by_id(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The extract matches the movement list read by hand", concept="sql.null_semantics")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
