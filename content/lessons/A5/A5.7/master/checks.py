import contextlib
import itertools
import shutil
import sqlite3

from qcheck import CheckFailed, check, expect, short

FILE_ACCOUNTS = ("ACC0006", "ACC0021", "ACC0035", "ACC0057")
EARLY, LATE = "2026-11-02 07:00", "2026-11-02 10:40"

# The book the 10:40 file describes: its lines with a quantity above zero, typed out from the file.
EXPECTED = {
    ("ACC0006", "AMM"): 83000, ("ACC0006", "DNP"): 64000, ("ACC0006", "HVU"): 28100,
    ("ACC0006", "KGN"): 38000, ("ACC0006", "WRW"): 250000, ("ACC0006", "YRP"): 120000,
    ("ACC0021", "AVP"): 668000, ("ACC0021", "BKL"): 786000, ("ACC0021", "DNP"): 351000,
    ("ACC0021", "KGN"): 353440, ("ACC0021", "MSG"): 237158, ("ACC0021", "WRW"): 715000,
    ("ACC0021", "YRP"): 267785,
    ("ACC0035", "AMM"): 7240, ("ACC0035", "BKL"): 3000, ("ACC0035", "CDG"): 41600,
    ("ACC0035", "DNP"): 26400, ("ACC0035", "HVU"): 8500, ("ACC0035", "KGN"): 17500,
    ("ACC0035", "MSG"): 10140, ("ACC0035", "SRR"): 12840, ("ACC0035", "YRP"): 23300,
    ("ACC0057", "AMM"): 132300, ("ACC0057", "AVP"): 49300, ("ACC0057", "HVU"): 47600,
    ("ACC0057", "MSG"): 27900, ("ACC0057", "SRR"): 75300, ("ACC0057", "WRW"): 122800,
    ("ACC0057", "YRP"): 127800,
}
CHANGED = {("ACC0006", "WRW"), ("ACC0021", "KGN"), ("ACC0035", "BKL"), ("ACC0035", "DNP")}
RESTRICTED = {("ACC0006", "WRW"), ("ACC0021", "AVP"), ("ACC0057", "AMM")}
IN_FILE = "account_id IN ('ACC0006', 'ACC0021', 'ACC0035', 'ACC0057')"

OPEN = (
    "Your script ends with a transaction still open: a BEGIN that was never followed by COMMIT. Nothing "
    "since that BEGIN has been committed, so the advisers still see the 07:00 book, and the correction "
    "will be rolled back when the connection closes."
)
BAD_LINE = "INSERT INTO custodian_snapshot (account_id, ticker, quantity) VALUES ('ACC0035', 'BKLX', 500);"
DELETE_FAILS = """
CREATE TRIGGER crash_on_delete BEFORE DELETE ON positions
BEGIN SELECT RAISE(ABORT, 'disk I/O error while writing positions'); END;
"""
_copies = itertools.count(1)


def committed(s, sql):
    """Rows as a second connection sees them: only what the player's script committed."""
    if not s.in_transaction:
        return s.query(sql, committed=True).rows
    # A transaction left open may hold a lock: read with a short wait rather than the default five seconds.
    try:
        with contextlib.closing(sqlite3.connect(s.database_path, timeout=0.2)) as reader:
            return reader.execute(sql).fetchall()
    except sqlite3.OperationalError:
        raise CheckFailed(OPEN) from None


def book(rows):
    """{(account, ticker): (quantity, restricted, updated_at)} from rows of positions."""
    return {(row[0], row[1]): tuple(row[2:]) for row in rows}


ALL = "SELECT account_id, ticker, quantity, restricted, updated_at FROM positions ORDER BY account_id, ticker"


def replay(s, prepare=None, passes=1):
    """Run the player's statements on a fresh copy of the 07:00 database, `passes` times.

    Each pass uses a new connection and stops at the first failing statement, as the workstation does;
    closing the connection rolls back anything uncommitted. Returns the book after each pass and where
    each pass stopped."""
    path = f"replay_{next(_copies)}.db"
    shutil.copyfile(s.reference_path, path)
    if prepare:
        with contextlib.closing(sqlite3.connect(path)) as connection:
            connection.executescript(prepare)
    books, stops = [], []
    for _ in range(passes):
        stopped = None
        connection = sqlite3.connect(path, isolation_level=None, timeout=0.5)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            for text in s.statements:
                try:
                    connection.execute(text).fetchall()
                except sqlite3.Error as error:
                    stopped = (text.splitlines()[0][:80], str(error))
                    break
        finally:
            connection.close()
        with contextlib.closing(sqlite3.connect(path)) as reader:
            books.append(book(reader.execute(ALL).fetchall()))
        stops.append(stopped)
    return books, stops


def differences(found, wanted, limit=3):
    keys = sorted(set(found) | set(wanted))
    diff = [(k, found.get(k), wanted.get(k)) for k in keys if found.get(k) != wanted.get(k)]
    return "; ".join(f"{k[0]} {k[1]}: {short(f)} where it should be {short(w)}" for k, f, w in diff[:limit])


@check(
    "The accounts in the file hold the file's positions, at the file's quantities",
    concept="sql.upserts",
    feedback="Every line with a quantity above zero must end up in the book: updated where the position "
    "exists, inserted where it does not.",
)
def file_quantities(s):
    found = {k: v[0] for k, v in book(committed(s, ALL)).items() if k[0] in FILE_ACCOUNTS}
    wrong = {k: q for k, q in EXPECTED.items() if found.get(k) != q}
    expect.true(not wrong, "Positions in the file's accounts do not match the file: " +
                differences({k: found.get(k) for k in wrong}, wrong))


@check(
    "Positions the file lists at zero, or does not list, are gone from its accounts",
    category="edge",
    concept="sql.upserts",
    feedback="The file is complete for the accounts it mentions: a position it lists at zero, or leaves "
    "out, has been closed. An upsert cannot remove rows; that takes a DELETE. And the book's CHECK "
    "refuses a quantity of zero, so a zero line must never be upserted.",
)
def closed_positions_removed(s):
    found = {k for k in book(committed(s, ALL)) if k[0] in FILE_ACCOUNTS}
    extra = sorted(found - set(EXPECTED))
    expect.true(not extra, f"The book still holds positions the file says are closed: "
                f"{', '.join(f'{a} {t}' for a, t in extra)}.")


@check(
    "Compliance restrictions survive the reload, and new positions start unrestricted",
    concept="sql.upserts",
    feedback="Deleting a row and inserting it again, which is also what INSERT OR REPLACE does, gives every "
    "column the file does not supply its default. An upsert's DO UPDATE changes only the columns in its SET.",
)
def restrictions_survive(s):
    found = book(committed(s, ALL))
    wrong = [f"{a} {t} has restricted = {found[(a, t)][1]}" for (a, t) in EXPECTED
             if (a, t) in found and found[(a, t)][1] != (1 if (a, t) in RESTRICTED else 0)]
    expect.true(not wrong, "The compliance flags are not as they should be: " + "; ".join(wrong[:3]) +
                ". Only ACC0006 WRW, ACC0021 AVP and ACC0057 AMM are restricted in the file's accounts.")


@check(
    "updated_at moves to 10:40 only on rows the file inserts or changes",
    concept="sql.upserts",
    feedback="An upsert's DO UPDATE can carry its own WHERE: `WHERE positions.quantity <> excluded.quantity` "
    "leaves a row whose quantity has not changed exactly as it was, time included.",
)
def updated_at_honest(s):
    found = book(committed(s, ALL))
    wanted = {k: (LATE if k in CHANGED else EARLY) for k in EXPECTED}
    wrong = {k: found[k][2] for k in EXPECTED if k in found and found[k][2] != wanted[k]}
    expect.true(not wrong, "Some rows carry the wrong `updated_at`: " +
                differences(wrong, {k: wanted[k] for k in wrong}) +
                f". Only the four rows the file changes or adds should say {LATE}.")


@check(
    "The reload is committed: no transaction is left open",
    concept="sql.acid",
    feedback="BEGIN before the first change, COMMIT after the last, and the summary query after COMMIT.",
)
def committed_at_the_end(s):
    expect.true(not s.in_transaction, OPEN)


@check(
    "The script ends with the per-account summary",
    concept="sql.upserts",
    feedback="One row for each account in the file, ordered by account_id, with the columns account_id, "
    "positions and shares, counted from the book after the reload.",
)
def summary(s):
    s.expect_result(
        rows=[("ACC0006", 6, 583100), ("ACC0021", 7, 3378383), ("ACC0035", 9, 150520), ("ACC0057", 7, 583000)],
        columns=["account_id", "positions", "shares"],
        ordered=True,
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.upserts",
    feedback="The file speaks only for the accounts it lists. Every account it does not mention, including "
    "other rand accounts, must be exactly as the 07:00 load left it: a DELETE of 'everything not in the "
    "file' has to be limited to the file's own accounts.",
)
def other_accounts_untouched(s):
    query = f"SELECT account_id, ticker, quantity, restricted, updated_at FROM positions WHERE NOT {IN_FILE} ORDER BY 1, 2"
    expect.true(committed(s, query) == s.query(query, fresh=True).rows, "other accounts changed")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.upserts",
    feedback="A second run of the same file must find nothing to do: no error, no change in any column, "
    "including the times. Set quantities rather than adding to them, skip rows that would not change, and "
    "do not create anything that already exists after the first run.",
)
def second_run_changes_nothing(s):
    books, stops = replay(s, passes=2)
    expect.true(stops[1] is None, "the second run stopped with an error")
    expect.true(books[0] == books[1], "the second run changed the book")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.acid",
    feedback="A hidden replay gives the file a line that cannot be loaded. The specification says the book "
    "must then stay exactly as it was at 07:00: not partly corrected, and not corrected without that "
    "line. Every change belongs in one transaction, and nothing should quietly drop a line it cannot load.",
)
def bad_line_changes_nothing(s):
    books, _ = replay(s, prepare=BAD_LINE)
    expect.true(books[0] == book(s.query(ALL, fresh=True).rows), "the book changed")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.acid",
    feedback="A hidden replay makes a later write fail part way through the reload. Whatever had already "
    "run must not be committed: the upsert and the removal of closed positions belong in the same "
    "transaction, committed only after both.",
)
def failure_part_way_changes_nothing(s):
    books, _ = replay(s, prepare=DELETE_FAILS)
    expect.true(books[0] == book(s.query(ALL, fresh=True).rows), "the book changed")
