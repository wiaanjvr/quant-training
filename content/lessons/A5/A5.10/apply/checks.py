import csv
import sqlite3
from pathlib import Path

import pandas as pd

from qcheck import CheckFailed, check, expect, short

CUSTODIAN = "custodian_positions_2026-10-31.csv"
BOOK = "book_2026-10-30.csv"
KEYS = ["custodian_positions", "custodian_quantity", "stated_quantity", "book_positions", "book_quantity"]
COLUMNS = ["account_id", "ticker", "book_quantity", "custodian_quantity", "difference", "kind"]
REAL_BREAKS = [
    ("ACC0034", "BSA", 6480, 5180, -1300, "quantity"),
    ("ACC0034", "EMW", 3980, 0, -3980, "missing at custodian"),
    ("ACC0034", "FEL", 4070, 4270, 200, "quantity"),
    ("ACC0034", "LDR", 2630, 1950, -680, "quantity"),
    ("ACC0034", "NGB", 474, 601, 127, "quantity"),
    ("ACC0034", "TMH", 0, 7833, 7833, "missing from book"),
]

CLEANING = (
    "Before two sources can be compared, they must describe positions the same way. The custodian's "
    "statement has two lines of preamble above its header, a TOTAL line at the end, quantities written "
    "as \"109,200\", six tickers typed with stray spaces or in lower case, and three positions sent "
    "twice. Clean each of those, or every one becomes a break that is not there."
)


def fresh(name):
    if Path(name).exists():
        Path(name).unlink()
    return name


def run(s, custodian, book, db, what=None):
    what = what or f'reconcile("{custodian}", "{book}", "{db}")'
    found = s.call("reconcile", custodian, book, db)
    if not (isinstance(found, tuple) and len(found) == 2):
        raise CheckFailed(f"`{what}` should return a tuple `(totals, breaks)`, but it returned {short(found)}.")
    totals, breaks = found
    expect.is_type(totals, dict, what=f"{what}[0]")
    expect.equal(sorted(totals), sorted(KEYS), what=f"the keys of {what}[0]")
    if not isinstance(breaks, pd.DataFrame):
        raise CheckFailed(f"`{what}[1]` should be a DataFrame, but it is {short(breaks)}.")
    expect.equal(list(breaks.columns), COLUMNS, what=f"list({what}[1].columns)")
    rows = [
        (str(a), str(t), int(b), int(c), int(d), str(k))
        for a, t, b, c, d, k in breaks.itertuples(index=False)
    ]
    return {key: int(value) for key, value in totals.items()}, rows


def holdings_book(name, change=None):
    """A book written from the firm's clean holdings, optionally altered by `change(rows)`."""
    with open("holdings.csv", encoding="utf-8", newline="") as handle:
        rows = [[r["account_id"], r["ticker"], int(r["quantity"])] for r in csv.DictReader(handle)]
    if change:
        rows = change(rows)
    with open(name, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["account_id", "ticker", "quantity"])
        writer.writerows(rows)
    return name


def reference_breaks(custodian_rows, book_path):
    """The check's own reconciliation, in pandas."""
    cust = pd.DataFrame(custodian_rows, columns=["account_id", "ticker", "custodian_quantity"])
    book = pd.read_csv(book_path).rename(columns={"quantity": "book_quantity"})
    merged = book.merge(cust, on=["account_id", "ticker"], how="outer", indicator=True)
    merged = merged.fillna({"book_quantity": 0, "custodian_quantity": 0})
    merged["difference"] = merged.custodian_quantity - merged.book_quantity
    merged["kind"] = merged["_merge"].map({"left_only": "missing at custodian", "right_only": "missing from book", "both": "quantity"})
    merged = merged[merged.difference != 0].sort_values(["account_id", "ticker"])
    return [
        (r.account_id, r.ticker, int(r.book_quantity), int(r.custodian_quantity), int(r.difference), r.kind)
        for r in merged.itertuples()
    ]


def clean_custodian_rows():
    """The custodian's positions as the firm's clean holdings record them (the statement agrees with them)."""
    with open("holdings.csv", encoding="utf-8", newline="") as handle:
        return [(r["account_id"], r["ticker"], int(r["quantity"])) for r in csv.DictReader(handle)]


def expect_breaks(rows, want, what):
    if rows == want:
        return
    if len(rows) != len(want):
        missing = [w for w in want if w not in rows]
        extra = [r for r in rows if r not in want]
        detail = f" It misses {short(missing[0])}." if missing else ""
        detail += f" It reports {short(extra[0])}, which is not a break." if extra else ""
        raise CheckFailed(f"{what} has {len(rows)} breaks; there are {len(want)}.{detail}")
    wrong, right = next((r, w) for r, w in zip(rows, want) if r != w)
    if sorted(rows) == sorted(want):
        raise CheckFailed(f"{what} has the right breaks in the wrong order: sort by account, then ticker.")
    raise CheckFailed(f"{what} has {short(wrong)} where {short(right)} was expected.")


@check(
    "Control totals: 607 positions and 19,002,059 shares at the custodian, as its TOTAL line states; 18,999,859 in the book",
    concept="sql.reconciliation",
    feedback=CLEANING + " The TOTAL line is the custodian's own control total over its positions, "
    "duplicates not counted: your cleaned total must equal it before anything else is worth comparing.",
)
def control_totals(s):
    totals, _ = run(s, CUSTODIAN, BOOK, fresh("check_totals.db"))
    expect.equal(
        totals,
        {"custodian_positions": 607, "custodian_quantity": 19002059, "stated_quantity": 19002059,
         "book_positions": 607, "book_quantity": 18999859},
        what="the totals returned by reconcile on the month-end files",
    )


@check(
    "Six breaks, all in ACC0034, each with both quantities, the difference and its kind",
    concept="sql.reconciliation",
    feedback="A break is a position whose quantity differs between the sources, including one that only "
    "one side holds (its quantity on the other side is 0). Compare in both directions: a `FULL OUTER JOIN` "
    "on account and ticker, or two anti-joins and an inner join. The difference is custodian minus book. "
    "Sort by account, then ticker.",
)
def real_breaks(s):
    _, rows = run(s, CUSTODIAN, BOOK, fresh("check_breaks.db"))
    expect_breaks(rows, REAL_BREAKS, "reconcile on the month-end files")


@check(
    "The breaks explain the whole difference between the two totals",
    category="numerical",
    concept="sql.reconciliation",
    feedback="Reconciliation closes when the position-level breaks add up to the difference between the "
    "control totals. Here 19,002,059 less 18,999,859 is 2,200, and the six differences must sum to it; "
    "if they do not, a position has been counted twice or dropped on one side.",
)
def breaks_explain_totals(s):
    totals, rows = run(s, CUSTODIAN, BOOK, fresh("check_explain.db"))
    explained = sum(row[4] for row in rows)
    expect.equal(
        explained,
        totals["custodian_quantity"] - totals["book_quantity"],
        what="the sum of the differences (it should equal custodian_quantity minus book_quantity from your totals)",
    )


@check(
    "A book that agrees with the custodian gives no breaks: the cleaning does not invent any",
    concept="sql.quality_checks",
    feedback=CLEANING,
)
def no_false_breaks(s):
    book = holdings_book("check_agreeing_book.csv")
    totals, rows = run(s, CUSTODIAN, book, fresh("check_agree.db"))
    expect_breaks(rows, [], "reconcile against a book that agrees with the custodian")
    expect.equal(totals["custodian_quantity"], totals["book_quantity"], what="the two quantity totals")


@check(
    "Both sources are staged in the database, and a second run replaces them instead of adding to them",
    category="edge",
    concept="sql.idempotent_batches",
    feedback="Stage the cleaned custodian positions in `custodian_positions` and the book in "
    "`book_positions` (account_id, ticker, quantity), replacing whatever an earlier run left: a "
    "reconciliation run twice must give the same answer, and appended staging would double one side.",
)
def staged(s):
    db = fresh("check_staged.db")
    run(s, CUSTODIAN, BOOK, db)
    totals, rows = run(s, CUSTODIAN, BOOK, db, what="a second reconcile into the same database")
    expect_breaks(rows, REAL_BREAKS, "a second reconcile into the same database")
    conn = sqlite3.connect(db, timeout=0.5)
    try:
        for table, count, quantity in [("custodian_positions", 607, 19002059), ("book_positions", 607, 18999859)]:
            try:
                found = conn.execute(f"SELECT COUNT(*), SUM(quantity) FROM {table}").fetchone()
            except sqlite3.OperationalError as error:
                raise CheckFailed(f"The database has no table `{table}` ({error}).") from None
            expect.equal(tuple(found), (count, quantity), what=f"SELECT COUNT(*), SUM(quantity) FROM {table} after two runs")
    finally:
        conn.close()


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.reconciliation",
    feedback="A hidden case reconciles the same custodian statement against other books: one with a "
    "position the custodian does not hold, one missing a position the custodian does hold, and quantity "
    "differences in both directions, spread over several accounts. Every break must appear exactly once, "
    "whichever side it is on, and nothing that agrees may appear.",
)
def other_books(s):
    def damage(rows):
        removed = next(row for row in rows if row[0] == "ACC0012")
        rows = [row for row in rows if row is not removed]
        rows.append(["ACC0050", "HLX", 10000])
        for row in rows:
            if row[0] == "ACC0002" and row[1] == "KSC":
                row[2] += 1000
            if row[0] == "ACC0071":
                row[2] -= 1
        return sorted(rows)

    book = holdings_book("check_hidden_book.csv", damage)
    _, rows = run(s, CUSTODIAN, book, fresh("check_hidden_book.db"), what="reconcile(...)")
    expect_breaks(rows, reference_breaks(clean_custodian_rows(), book), "The reconciliation")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.reconciliation",
    feedback="A hidden case damages the custodian's statement itself: a position is missing, another "
    "line is sent twice, a ticker arrives in lower case with spaces, and the TOTAL line no longer matches "
    "the lines. `stated_quantity` is whatever the TOTAL line says and `custodian_quantity` what the "
    "positions add up to; when they differ the statement is incomplete or wrong, and the totals must "
    "show it rather than hide it.",
)
def damaged_statement(s):
    lines = Path(CUSTODIAN).read_text(encoding="utf-8").splitlines()
    dropped = lines[100]
    lines.remove(dropped)
    lines.insert(200, lines[200])
    fields = next(csv.reader([lines[300]]))
    fields[1] = "  " + fields[1].strip().lower() + " "
    lines[300] = ",".join(f'"{f}"' if "," in f else f for f in fields)
    lines[-1] = lines[-1].replace('"19,002,059"', '"19,002,000"')
    Path("check_damaged_statement.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    book = holdings_book("check_damaged_book.csv")
    totals, rows = run(s, "check_damaged_statement.csv", book, fresh("check_damaged.db"), what="reconcile(...)")
    account, ticker = dropped.split(",")[:2]
    quantity = int(next(csv.reader([dropped]))[4].replace(",", ""))
    expect.equal(totals["stated_quantity"], 19002000, what="stated_quantity")
    expect.equal(totals["custodian_quantity"], 19002059 - quantity, what="custodian_quantity")
    expect.equal(totals["custodian_positions"], 606, what="custodian_positions")
    expect_breaks(rows, [(account, ticker, quantity, 0, -quantity, "missing at custodian")], "The reconciliation")
