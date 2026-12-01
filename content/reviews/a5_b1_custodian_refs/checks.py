from qcheck import CheckFailed, check

COLUMNS = ["account_id", "custody_fees"]
# Added up by hand from the lines: six months under two references each, and VH-0007's June line for ACC0041.
BY_HAND = [("ACC0012", -2508.15), ("ACC0021", -7767.85), ("ACC0034", -589.1), ("ACC0041", -2210.0)]
# Written independently of the solution: a correlated lookup of each line's account.
REFERENCE = """
SELECT account_id, ROUND(SUM(amount), 2) AS custody_fees
FROM (
    SELECT f.amount,
           (SELECT r.account_id FROM custodian_refs AS r
            WHERE r.custodian_ref = f.custodian_ref AND r.valid_from <= f.booked_on
              AND COALESCE(r.valid_to, '9999-12-31') > f.booked_on) AS account_id
    FROM custody_fees AS f
)
WHERE account_id IS NOT NULL
GROUP BY account_id
ORDER BY account_id
"""
# Another account moves platform late, keeping its old reference until 1 April, when the custodian hands that
# reference straight to a new account; and a line under VH-0007 booked while it named nobody.
LATE_MOVER = """
INSERT INTO custodian_refs VALUES ('VH-0023', 'ACC0055', '2021-02-01', '2026-04-01');
INSERT INTO custodian_refs VALUES ('CX-55190', 'ACC0055', '2026-04-01', NULL);
INSERT INTO custodian_refs VALUES ('VH-0023', 'ACC0060', '2026-04-01', NULL);
INSERT INTO custody_fees (custodian_ref, booked_on, amount) VALUES
    ('VH-0023', '2026-03-31', -250.00), ('CX-55190', '2026-04-30', -251.20), ('VH-0007', '2026-03-31', -12.00),
    ('VH-0023', '2026-04-01', -75.00);
"""


def checked_rows(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); Dev asks for ({', '.join(COLUMNS)}), in that order.")
    return dict(s.result.rows)


@check("Each account's custody fees for the first half of 2026", concept="sql.security_master",
       feedback="Each line belongs to the account its reference named on the day the line was booked: join on the "
       "reference and on the period that contains `booked_on`.")
def by_hand(s):
    checked_rows(s)
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)


@check("The reused reference is split by date", category="edge", concept="sql.security_master",
       feedback="VH-0007 named ACC0012 until 2 March and ACC0041 from 1 June. Joined on the reference alone, each "
       "of its lines meets both accounts and is counted twice.")
def reused_reference(s):
    rows = checked_rows(s)
    if rows.get("ACC0041") != -2210.0:
        raise CheckFailed(f"ACC0041 should be charged only VH-0007's June line, -2210.0; your total is {rows.get('ACC0041')}.")
    if rows.get("ACC0012") != -2508.15:
        raise CheckFailed(f"ACC0012's total should be -2508.15; yours is {rows.get('ACC0012')}. Look at which VH-0007 lines it received.")


@check("The query works from the periods on references you have not seen", category="edge", concept="sql.security_master",
       feedback="This check adds an account that moved platform a month late and whose old reference passed to another "
       "account the same day, and a line under VH-0007 booked while it named nobody. On the day of a handover only the "
       "new period applies: the start is included and the end is not. A line in no period belongs to no account.")
def other_references(s):
    checked_rows(s)
    s.expect_rerun(LATE_MOVER, REFERENCE, ordered=True)
