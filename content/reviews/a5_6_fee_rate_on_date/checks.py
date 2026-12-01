import sqlite3

from qcheck import CheckFailed, check, expect

COLUMNS = ["segment", "account_type", "rate_bps"]
# Read off the schedule by hand: the rates whose period contains 1 January 2027.
ON_THE_DAY = [
    ("HNW", "advisory", 65), ("HNW", "discretionary", 95), ("HNW", "trust", 80),
    ("UHNW", "advisory", 45), ("UHNW", "discretionary", 65), ("UHNW", "trust", 50),
]


@check("The six rates in force on 1 January 2027", concept="sql.point_in_time",
       feedback="A rate applies from its valid_from, inclusive, until its valid_to, exclusive. On 1 January "
       "2027 the old discretionary and UHNW trust rates have just ended and the new ones have just begun.")
def on_the_day(s):
    s.expect_result(rows=ON_THE_DAY, columns=COLUMNS, ordered=True)


@check("The query finds the rates from the dates", category="edge", concept="sql.point_in_time",
       feedback="This check adds a change you have not seen: HNW advisory falls to 60 bps from 1 January 2027. "
       "A query that tests the dates finds it; a list of rates typed in by hand does not.")
def from_the_dates(s):
    source = sqlite3.connect(s.reference_path)
    copy = sqlite3.connect(":memory:", isolation_level=None)
    try:
        source.backup(copy)
    finally:
        source.close()
    try:
        copy.execute("UPDATE fee_schedule SET valid_to = '2027-01-01' WHERE segment = 'HNW' AND account_type = 'advisory'")
        copy.execute("INSERT INTO fee_schedule VALUES ('HNW', 'advisory', 60, '2027-01-01', NULL)")
        rows = None
        for statement in s.statements:
            cursor = copy.execute(statement)
            if cursor.description is not None:
                rows = [tuple(row) for row in cursor.fetchall()]
    except sqlite3.Error as error:
        raise CheckFailed(f"Your query failed on the changed schedule: {error}") from None
    finally:
        copy.close()
    want = [("HNW", "advisory", 60)] + ON_THE_DAY[1:]
    expect.equal(rows, want, what="your result on a schedule where HNW advisory changes to 60 bps on 2027-01-01")


@check("Rates still in force have no end date, and are included", category="edge", concept="sql.point_in_time",
       feedback="`valid_to IS NULL` means the rate has not ended. A comparison with NULL is never true, so "
       "`'2027-01-01' < valid_to` alone drops every open rate: test for NULL explicitly.")
def open_rates(s):
    if s.result is None:
        raise CheckFailed("Your SQL did not return any rows to check. The last statement should be a `SELECT`.")
    names = [c.lower() for c in s.result.columns]
    expect.true("account_type" in names and "segment" in names, "Your result needs `segment` and `account_type` columns.")
    pairs = {(row[names.index("segment")], row[names.index("account_type")]) for row in s.result.rows}
    expect.true(("HNW", "advisory") in pairs and ("UHNW", "advisory") in pairs,
                "The advisory rates, which have never changed and have no valid_to, are missing from your result.")
