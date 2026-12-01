import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# The two tables, as the reports read them. Do not change the definitions.
SCHEMA = """
CREATE TABLE IF NOT EXISTS positions (
    as_of        TEXT    NOT NULL,
    account_id   TEXT    NOT NULL,
    ticker       TEXT    NOT NULL,
    quantity     INTEGER NOT NULL,
    market_value REAL    NOT NULL,
    currency     TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS load_log (
    batch_id    TEXT    PRIMARY KEY,
    source_file TEXT    NOT NULL,
    rows_loaded INTEGER NOT NULL,
    loaded_at   TEXT    NOT NULL
);
"""


def read_export(csv_path):
    """Read one day's export. Returns (as_of, rows), each row a tuple ready to insert.

    Raises ValueError naming the line if a quantity or market value cannot be converted, or if the
    file does not hold exactly one as_of date.
    """
    name = Path(csv_path).name
    rows = []
    dates = set()
    with open(csv_path, encoding="utf-8", newline="") as handle:
        for line, row in enumerate(csv.DictReader(handle), start=2):  # the header is line 1
            try:
                quantity = int(row["quantity"])
                market_value = float(row["market_value"])
            except ValueError as error:
                raise ValueError(f"{name}, line {line}: {error}") from error
            dates.add(row["as_of"])
            rows.append((row["as_of"], row["account_id"], row["ticker"], quantity, market_value, row["currency"]))
    if len(dates) != 1:
        raise ValueError(f"{name} should hold one as_of date, but holds {len(dates)}")
    return dates.pop(), rows


def load_positions(db_path, csv_path):
    """Load one day's custodian export into `positions`, replacing any earlier load of that day.

    Returns the number of rows loaded. Raises ValueError, changing nothing, if a row is damaged.
    The rows and the load_log entry are committed together or not at all.
    """
    as_of, rows = read_export(csv_path)  # extract and convert before the database is touched
    loaded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)  # executescript commits first, so it stays outside the transaction
        with conn:  # one transaction: committed when the block ends, rolled back if it raises
            conn.execute("DELETE FROM positions WHERE as_of = ?", (as_of,))
            conn.executemany(
                "INSERT INTO positions (as_of, account_id, ticker, quantity, market_value, currency) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )
            conn.execute(
                """
                INSERT INTO load_log (batch_id, source_file, rows_loaded, loaded_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (batch_id) DO UPDATE SET
                    source_file = excluded.source_file,
                    rows_loaded = excluded.rows_loaded,
                    loaded_at   = excluded.loaded_at
                """,
                (as_of, Path(csv_path).name, len(rows), loaded_at),
            )
    finally:
        conn.close()
    return len(rows)


# Scratch area: the morning, run twice, as Dev would.
if __name__ == "__main__":
    for path in ["exports/positions_2026-10-27.csv", "exports/positions_2026-10-28.csv", "exports/positions_2026-10-27.csv"]:
        print(path, "->", load_positions("scratch.db", path), "rows")
    try:
        load_positions("scratch.db", "exports/positions_2026-10-29.csv")
    except ValueError as error:
        print("Refused:", error)
    load_positions("scratch.db", "resent/positions_2026-10-29.csv")
    conn = sqlite3.connect("scratch.db")
    for row in conn.execute("SELECT as_of, COUNT(*), SUM(quantity) FROM positions GROUP BY as_of"):
        print(row)
    print(conn.execute("SELECT * FROM load_log ORDER BY batch_id").fetchall())
    conn.close()
