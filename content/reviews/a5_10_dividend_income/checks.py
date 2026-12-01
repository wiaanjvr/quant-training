import csv
import shutil
import sqlite3

from qcheck import CheckFailed, check, expect, short

JUNE = [
    ("ACC0010", "QWL", 143065.44, 143056.44),
    ("ACC0012", "HRL", 0.0, 18204.5),
    ("ACC0048", "CDG", 666971.0, 0.0),
]


def normalise(found, what):
    try:
        return [(str(a), str(t), round(float(b), 2), round(float(p), 2)) for a, t, b, p in found]
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should return a list of (account_id, ticker, booked, paid) tuples, but it returned {short(found)}.") from None


def statement(name, month, change=None):
    """The custodian's statement for a month as the firm booked it, optionally altered."""
    conn = sqlite3.connect("firm.db")
    rows = conn.execute(
        "SELECT account_id, ticker, date, amount, currency FROM transactions "
        "WHERE type = 'DIVIDEND' AND strftime('%Y-%m', date) = ? ORDER BY date, account_id",
        (month,),
    ).fetchall()
    conn.close()
    rows = [list(r) for r in rows]
    if change:
        rows = change(rows)
    with open(name, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["account_id", "ticker", "paid_on", "amount", "currency"])
        writer.writerows([a, t, d, f"{x:.2f}", c] for a, t, d, x, c in rows)
    return name, rows


@check(
    "June: the three breaks, each with what we booked and what was paid",
    concept="sql.reconciliation",
    feedback="Total each side by account and ticker, then compare both ways: a `FULL OUTER JOIN` keeps a "
    "dividend we booked that was never paid and one paid that we never booked, with the missing side "
    "as 0.0. Amounts agree when they differ by less than half a cent.",
)
def june(s):
    what = 'dividend_breaks("firm.db", "custodian_dividends_2026-06.csv", "2026-06")'
    found = normalise(s.call("dividend_breaks", "firm.db", "custodian_dividends_2026-06.csv", "2026-06"), what)
    expect.equal(found, JUNE, what=what)


@check(
    "A statement that agrees with the books gives no breaks, even where floats differ in the last digit",
    concept="sql.reconciliation",
    feedback="A reconciliation that reports agreement as a break is noise. Compare amounts within half a "
    "cent, not with `=` or `<>`: two systems that add the same payments in a different order can differ "
    "in the sixteenth digit.",
)
def agrees(s):
    shutil.copyfile("firm.db", "check_agree.db")
    conn = sqlite3.connect("check_agree.db")
    conn.execute("UPDATE transactions SET amount = amount + 0.000000001 WHERE type = 'DIVIDEND' AND date LIKE '2026-05%'")
    conn.commit()
    conn.close()
    path, _ = statement("check_may.csv", "2026-05")
    found = normalise(s.call("dividend_breaks", "check_agree.db", path, "2026-05"), "dividend_breaks(...)")
    expect.equal(found, [], what='dividend_breaks for May against an agreeing statement')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.reconciliation",
    feedback="A hidden case reconciles another month against a statement the check has altered: a payment "
    "missing, one listed twice on two lines, one never booked, and an amount a cent out. Total each side "
    "by account and ticker before comparing (a payment on two lines is two payments), and take the "
    "firm's side for the month asked for only.",
)
def other_month(s):
    def damage(rows):
        rows = rows[1:]
        rows.append(list(rows[5]))
        rows.append(["ACC0003", "QWL", "2026-04-20", 5000.0, "GBP"])
        rows[10][3] += 0.01
        return rows

    path, rows = statement("check_april.csv", "2026-04", damage)
    found = normalise(s.call("dividend_breaks", "firm.db", path, "2026-04"), "dividend_breaks(...)")
    conn = sqlite3.connect("firm.db")
    booked = {}
    for a, t, x in conn.execute("SELECT account_id, ticker, amount FROM transactions WHERE type = 'DIVIDEND' AND date LIKE '2026-04%'"):
        booked[(a, t)] = booked.get((a, t), 0.0) + x
    conn.close()
    paid = {}
    for a, t, _, x, _ in rows:
        paid[(a, t)] = paid.get((a, t), 0.0) + x
    want = sorted(
        (a, t, round(booked.get((a, t), 0.0), 2), round(paid.get((a, t), 0.0), 2))
        for a, t in set(booked) | set(paid)
        if abs(booked.get((a, t), 0.0) - paid.get((a, t), 0.0)) >= 0.005
    )
    expect.equal(found, want, what="the breaks")
