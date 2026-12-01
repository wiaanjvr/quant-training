import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = Path("pipeline_schema.sql").read_text(encoding="utf-8")
COLUMNS = ["account_id", "ticker", "quantity", "market_value", "currency"]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def exports(inbox):
    """The day files in the inbox, oldest first: (batch_id, path)."""
    found = []
    for path in Path(inbox).glob("positions_*.csv"):
        day = path.stem.removeprefix("positions_")
        try:
            datetime.strptime(day, "%Y-%m-%d")
        except ValueError:
            continue  # not a day file
        found.append((day, path))
    return sorted(found)


def read_file(path):
    """Every line after the header as (line_no, fields), and the trailer's fields or None."""
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        lines = [(reader.line_num, fields) for fields in reader if fields]
    body = lines[1:]  # lines[0] is the header
    trailer = None
    if body and body[-1][1][0] == "TRAILER":
        trailer = body.pop()[1]
    return body, trailer


def upsert_log(conn, batch_id, source_file, status, **counts):
    conn.execute(
        """
        INSERT INTO load_log (batch_id, source_file, status, rows_landed, rows_published, rows_rejected,
                              message, updated_at)
        VALUES (:batch_id, :source_file, :status, :rows_landed, :rows_published, :rows_rejected, :message, :now)
        ON CONFLICT (batch_id) DO UPDATE SET
            source_file    = excluded.source_file,
            status         = excluded.status,
            rows_landed    = coalesce(excluded.rows_landed, load_log.rows_landed),
            rows_published = excluded.rows_published,
            rows_rejected  = excluded.rows_rejected,
            message        = excluded.message,
            updated_at     = excluded.updated_at
        """,
        {
            "batch_id": batch_id,
            "source_file": source_file,
            "status": status,
            "rows_landed": counts.get("rows_landed"),
            "rows_published": counts.get("rows_published"),
            "rows_rejected": counts.get("rows_rejected"),
            "message": counts.get("message"),
            "now": now(),
        },
    )


def land(conn, batch_id, path, body):
    """Stage 1: the file's lines, as text, replacing any earlier landing of the batch."""
    rows = [(batch_id, line_no, *(fields + [None] * 5)[:5]) for line_no, fields in body]
    with conn:
        conn.execute("DELETE FROM raw_positions WHERE batch_id = ?", (batch_id,))
        conn.executemany("INSERT INTO raw_positions VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        upsert_log(conn, batch_id, path.name, "landed", rows_landed=len(rows))


def check_trailer(conn, batch_id, trailer):
    """Stage 2a: the whole file against the custodian's own control totals. Raises ValueError."""
    if trailer is None or len(trailer) != 3:
        raise ValueError("no trailer: the file is incomplete")
    landed, total = conn.execute(
        "SELECT COUNT(*), coalesce(SUM(CAST(quantity AS INTEGER)), 0) FROM raw_positions WHERE batch_id = ?",
        (batch_id,),
    ).fetchone()
    if str(landed) != trailer[1].strip():
        raise ValueError(f"the trailer promises {trailer[1]} rows, the file holds {landed}")
    if str(total) != trailer[2].strip():
        raise ValueError(f"the trailer's total quantity is {trailer[2]}, the rows add up to {total}")


def publish(conn, batch_id, source_file):
    """Stages 2b and 3: reject what fails the reference data, publish the rest. One transaction."""
    with conn:
        conn.execute("DELETE FROM rejects WHERE batch_id = ?", (batch_id,))
        conn.execute(
            """
            INSERT INTO rejects (batch_id, line_no, reason)
            SELECT r.batch_id, r.line_no,
                   CASE WHEN a.account_id IS NULL THEN 'unknown account' ELSE 'unknown ticker' END
            FROM raw_positions AS r
            LEFT JOIN accounts AS a ON a.account_id = r.account_id
            LEFT JOIN securities AS s ON s.ticker = r.ticker
            WHERE r.batch_id = ? AND (a.account_id IS NULL OR s.ticker IS NULL)
            """,
            (batch_id,),
        )
        conn.execute("DELETE FROM positions WHERE as_of = ?", (batch_id,))
        published = conn.execute(
            """
            INSERT INTO positions (as_of, account_id, ticker, quantity, market_value, currency)
            SELECT r.batch_id, r.account_id, r.ticker,
                   CAST(r.quantity AS INTEGER), CAST(r.market_value AS REAL), r.currency
            FROM raw_positions AS r
            WHERE r.batch_id = ?
              AND NOT EXISTS (SELECT 1 FROM rejects AS j WHERE j.batch_id = r.batch_id AND j.line_no = r.line_no)
            """,
            (batch_id,),
        ).rowcount
        rejected = conn.execute("SELECT COUNT(*) FROM rejects WHERE batch_id = ?", (batch_id,)).fetchone()[0]
        upsert_log(
            conn, batch_id, source_file, "published",
            rows_landed=published + rejected, rows_published=published, rows_rejected=rejected,
        )


def run_pipeline(db_path, inbox):
    """Process the inbox's day files that are not yet published, oldest first.

    Returns [(batch_id, status), ...] for the batches processed in this run. Stops after the first
    failure, which is recorded in load_log; earlier batches stay published.
    """
    conn = sqlite3.connect(db_path)
    done = []
    try:
        conn.executescript(SCHEMA)
        published = {row[0] for row in conn.execute("SELECT batch_id FROM load_log WHERE status = 'published'")}
        for batch_id, path in exports(inbox):
            if batch_id in published:
                continue
            try:
                body, trailer = read_file(path)
                land(conn, batch_id, path, body)
                check_trailer(conn, batch_id, trailer)
                publish(conn, batch_id, path.name)
            except (ValueError, sqlite3.Error) as error:
                conn.rollback()
                with conn:
                    upsert_log(conn, batch_id, path.name, "failed", message=str(error))
                done.append((batch_id, "failed"))
                break
            done.append((batch_id, "published"))
    finally:
        conn.close()
    return done


if __name__ == "__main__":
    import shutil

    shutil.copyfile("firm.db", "morning.db")  # leave firm.db itself untouched
    shutil.copytree("inbox", "morning_inbox", dirs_exist_ok=True)
    print("first run: ", run_pipeline("morning.db", "morning_inbox"))
    shutil.copyfile("resent/positions_2026-10-28.csv", "morning_inbox/positions_2026-10-28.csv")
    print("second run:", run_pipeline("morning.db", "morning_inbox"))
    print("third run: ", run_pipeline("morning.db", "morning_inbox"))
    conn = sqlite3.connect("morning.db")
    for row in conn.execute("SELECT batch_id, status, rows_landed, rows_published, rows_rejected, message FROM load_log"):
        print(row)
    conn.close()
