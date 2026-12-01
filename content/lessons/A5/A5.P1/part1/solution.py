# The financial data ingestion pipeline, part 1: land each day's deliveries in staging.

import json
import math
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd

SCHEMA = "research_schema.sql"
FILES = {
    "securities.csv": ["security_id", "ticker", "name", "currency"],
    "prices.csv": ["price_date", "ticker", "close"],
    "positions.csv": ["account_id", "ticker", "quantity"],
}
STAGING = {"securities.csv": "stg_securities", "prices.csv": "stg_prices", "positions.csv": "stg_positions"}


def connect(db_path):
    """A connection to the research database, with every table of the schema created if missing."""
    conn = sqlite3.connect(db_path)
    conn.executescript(Path(SCHEMA).read_text(encoding="utf-8"))  # commits; run before any transaction
    return conn


# ---- Part 1: land ---------------------------------------------------------------------


def tidy(text):
    """A code as the firm writes it: no surrounding spaces, upper case."""
    return text.strip().upper()


def whole_number(text, where):
    """A quantity such as '12,000' or '-500' as an int; ValueError naming the line otherwise."""
    cleaned = text.replace(",", "").strip()
    sign, digits = (cleaned[0], cleaned[1:]) if cleaned[:1] in "+-" else ("", cleaned)
    if not digits.isdigit():
        raise ValueError(f"{where}: quantity {text!r} is not a whole number")
    return int(sign + digits)


def number(text, where, name):
    """A finite float; ValueError naming the line otherwise."""
    try:
        value = float(text.strip())
    except ValueError:
        value = math.nan
    if not math.isfinite(value):  # float() accepts 'nan' and 'inf'; neither is a close
        raise ValueError(f"{where}: {name} {text!r} is not a number")
    return value


def iso_date(text, where):
    """A YYYY-MM-DD date that exists in the calendar, as text."""
    text = text.strip()
    try:
        valid = date.fromisoformat(text).isoformat() == text  # also refuses 20261027 and 2026-W44-2
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(f"{where}: price_date {text!r} is not a YYYY-MM-DD date")
    return text


def read_file(folder, name, expected_rows):
    """Read one of the day's files as text. Returns (line number, row) pairs; raises ValueError if the
    file is missing, lacks a column, or holds a different number of rows from the manifest."""
    path = Path(folder) / name
    if not path.exists():
        raise ValueError(f"{path.parent.name}/{name} is missing")
    try:
        # Everything as text, nothing guessed: an empty cell stays "", and a blank line stays a line.
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, skip_blank_lines=False).fillna("")
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ValueError(f"{path.parent.name}/{name} cannot be read: {error}") from None
    frame.columns = [column.strip() for column in frame.columns]
    missing = [column for column in FILES[name] if column not in frame.columns]
    if missing:
        raise ValueError(f"{path.parent.name}/{name} has no column {', '.join(missing)}")
    if len(frame) != expected_rows:
        raise ValueError(
            f"{path.parent.name}/{name} holds {len(frame)} rows but the manifest promises {expected_rows}"
        )
    return list(enumerate(frame[FILES[name]].to_dict("records"), start=2))  # the header is line 1


def required(text, where, name):
    if not text.strip():
        raise ValueError(f"{where}: {name} is empty")
    return text


def stage_rows(folder, manifest):
    """Every row of the day's three files, tidied and typed: {file name: [tuple, ...]}."""
    day = Path(folder).name
    staged = {}
    for name in FILES:
        rows = []
        for line, row in read_file(folder, name, manifest["files"][name]):
            where = f"{day}/{name} line {line}"
            if name == "securities.csv":
                values = (
                    required(row["security_id"], where, "security_id").strip(),
                    tidy(required(row["ticker"], where, "ticker")),
                    required(row["name"], where, "name").strip(),
                    tidy(required(row["currency"], where, "currency")),
                )
            elif name == "prices.csv":
                values = (
                    iso_date(row["price_date"], where),
                    tidy(required(row["ticker"], where, "ticker")),
                    number(row["close"], where, "close"),
                )
            else:
                values = (
                    tidy(required(row["account_id"], where, "account_id")),
                    tidy(required(row["ticker"], where, "ticker")),
                    whole_number(row["quantity"], where),
                )
            rows.append((line, *values))
        staged[name] = rows
    return staged


def read_manifest(folder):
    """The day's manifest as (text, dict). ValueError if it does not describe this day."""
    text = (Path(folder) / "manifest.json").read_text(encoding="utf-8")
    try:
        manifest = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"{Path(folder).name}/manifest.json is not valid JSON: {error}") from None
    if not isinstance(manifest, dict):
        raise ValueError(f"{Path(folder).name}/manifest.json is not a JSON object")
    if manifest.get("business_date") != Path(folder).name:
        raise ValueError(f"{Path(folder).name}/manifest.json is for {manifest.get('business_date')}")
    delivery = manifest.get("delivery")
    if not isinstance(delivery, int) or isinstance(delivery, bool) or delivery < 1:
        raise ValueError(f"{Path(folder).name}/manifest.json has no delivery number")
    if not isinstance(manifest.get("files"), dict) or sorted(manifest["files"]) != sorted(FILES):
        raise ValueError(f"{Path(folder).name}/manifest.json does not list the three files")
    return text, manifest


def log_batch(conn, batch_id, business_date, delivery, status, rows, manifest_text, message):
    conn.execute(
        """INSERT INTO load_log (batch_id, business_date, delivery, status, rows_staged, manifest, message)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT (batch_id) DO UPDATE SET status = excluded.status, rows_staged = excluded.rows_staged,
               manifest = excluded.manifest, message = excluded.message""",
        (batch_id, business_date, delivery, status, rows, manifest_text, message),
    )


def land(db_path, inbox):
    """Stage every complete delivery in `inbox` that has not been staged yet, oldest first.

    Returns the batch ids staged by this run. A day folder without manifest.json is still arriving and is
    left for a later run. If a batch cannot be staged, nothing of it is kept, load_log records it as
    'failed' with the reason, and the error is raised again: the run stops there.
    """
    conn = connect(db_path)
    staged_now = []
    try:
        done = {row[0] for row in conn.execute("SELECT batch_id FROM load_log WHERE status <> 'failed'")}
        for folder in sorted(path for path in Path(inbox).iterdir() if path.is_dir()):
            if not (folder / "manifest.json").exists():
                continue  # the sender writes the manifest last: this day is still arriving
            day = folder.name
            batch_id, delivery, manifest_text = f"{day}/0", 0, None  # until the manifest has been read
            try:
                manifest_text, manifest = read_manifest(folder)
                delivery = manifest["delivery"]
                batch_id = f"{day}/{delivery}"
                if batch_id in done:
                    continue
                rows = stage_rows(folder, manifest)  # every check on the files, before any write
                with conn:  # the batch's rows and its log entry: all or nothing
                    for name, table in STAGING.items():
                        conn.execute(f"DELETE FROM {table} WHERE batch_id = ?", (batch_id,))
                        marks = ", ".join("?" * (len(FILES[name]) + 2))
                        conn.executemany(
                            f"INSERT INTO {table} VALUES ({marks})", [(batch_id, *row) for row in rows[name]]
                        )
                    total = sum(len(rows[name]) for name in FILES)
                    log_batch(conn, batch_id, day, delivery, "staged", total, manifest_text, None)
            except Exception as error:
                conn.rollback()  # `with conn` has already rolled back a failed write; this covers the rest
                with conn:
                    log_batch(conn, batch_id, day, delivery, "failed", 0, manifest_text, str(error))
                raise
            staged_now.append(batch_id)
    finally:
        conn.close()
    return staged_now


if __name__ == "__main__":
    first = land("research.db", "inbox")
    print("Staged:", first)
    print("Staged by a second run:", land("research.db", "inbox"))
    conn = sqlite3.connect("research.db")
    for row in conn.execute("SELECT batch_id, status, rows_staged FROM load_log ORDER BY batch_id"):
        print(row)
    conn.close()
