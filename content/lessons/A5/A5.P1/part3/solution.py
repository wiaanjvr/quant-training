# The financial data ingestion pipeline, part 3: reconcile, trace and report.

import json
import math
import shutil
import sqlite3
from datetime import date, timedelta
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


# ---- Part 2: check and publish ---------------------------------------------------------

QUALITY_CHECKS = {
    "unique_position": """
        SELECT account_id, ticker FROM stg_positions WHERE batch_id = :batch
        GROUP BY account_id, ticker HAVING COUNT(*) > 1""",
    "unique_price": """
        SELECT price_date, ticker FROM stg_prices WHERE batch_id = :batch
        GROUP BY price_date, ticker HAVING COUNT(*) > 1""",
    "relationships_ticker": """
        SELECT source_line, ticker FROM stg_positions WHERE batch_id = :batch
          AND ticker NOT IN (SELECT ticker FROM stg_securities WHERE batch_id = :batch)
        UNION ALL
        SELECT source_line, ticker FROM stg_prices WHERE batch_id = :batch
          AND ticker NOT IN (SELECT ticker FROM stg_securities WHERE batch_id = :batch)""",
    "positive_quantity": "SELECT source_line FROM stg_positions WHERE batch_id = :batch AND quantity <= 0",
    "positive_close": "SELECT source_line FROM stg_prices WHERE batch_id = :batch AND close <= 0",
    "priced_holding": """
        SELECT DISTINCT p.ticker FROM stg_positions AS p
        WHERE p.batch_id = :batch AND NOT EXISTS (
            SELECT 1 FROM stg_prices AS c
            WHERE c.batch_id = :batch AND c.ticker = p.ticker AND c.price_date = :day)""",
}


def next_business_day(day):
    following = date.fromisoformat(day) + timedelta(days=1)
    while following.weekday() >= 5:
        following += timedelta(days=1)
    return following.isoformat()


def next_batch(conn):
    """(batch_id, business_date, status) of the delivery that counts for the next date to publish, or None."""
    last = conn.execute("SELECT MAX(business_date) FROM load_log WHERE status = 'published'").fetchone()[0]
    if last is None:
        day = conn.execute("SELECT MIN(business_date) FROM load_log").fetchone()[0]
        if day is None:
            return None
    else:
        day = next_business_day(last)
    return conn.execute(
        """SELECT batch_id, business_date, status FROM load_log
           WHERE business_date = ? AND status <> 'failed' ORDER BY delivery DESC LIMIT 1""",
        (day,),
    ).fetchone()


def check_batch(conn, batch_id, day):
    """Run every quality check on one staged batch, record the results, and return the names that failed."""
    results = []
    for name, query in QUALITY_CHECKS.items():
        failures = len(conn.execute(query, {"batch": batch_id, "day": day}).fetchall())
        results.append((batch_id, name, failures, "fail" if failures else "pass"))
    conn.execute("DELETE FROM quality_report WHERE batch_id = ?", (batch_id,))
    conn.executemany("INSERT INTO quality_report VALUES (?, ?, ?, ?)", results)
    return [name for _batch, name, failures, _status in results if failures]


def publish_securities(conn, batch_id, day):
    rows = conn.execute(
        "SELECT source_line, security_id, ticker, name, currency FROM stg_securities WHERE batch_id = ?",
        (batch_id,),
    ).fetchall()
    for line, security_id, ticker, name, currency in rows:
        current = conn.execute(
            "SELECT ticker, name, currency FROM security_master WHERE security_id = ? AND valid_to IS NULL",
            (security_id,),
        ).fetchone()
        if current == (ticker, name, currency):
            continue  # nothing new: no new version
        if current is not None:
            conn.execute(
                "UPDATE security_master SET valid_to = ? WHERE security_id = ? AND valid_to IS NULL",
                (day, security_id),
            )
        conn.execute(
            "INSERT INTO security_master VALUES (?, ?, ?, ?, ?, NULL, ?, ?)",
            (security_id, ticker, name, currency, day, batch_id, line),
        )


def publish_prices(conn, batch_id, day):
    rows = conn.execute(
        """SELECT p.source_line, s.security_id, p.price_date, p.close
           FROM stg_prices AS p JOIN stg_securities AS s ON s.batch_id = p.batch_id AND s.ticker = p.ticker
           WHERE p.batch_id = ?""",
        (batch_id,),
    ).fetchall()
    for line, security_id, price_date, close in rows:
        current = conn.execute(
            "SELECT close FROM prices WHERE security_id = ? AND price_date = ? AND known_to IS NULL",
            (security_id, price_date),
        ).fetchone()
        if current is not None and current[0] == close:
            continue  # the same close again is not a new version
        if current is not None:  # a restatement: close the version the firm knew until today
            conn.execute(
                "UPDATE prices SET known_to = ? WHERE security_id = ? AND price_date = ? AND known_to IS NULL",
                (day, security_id, price_date),
            )
        conn.execute(
            "INSERT INTO prices VALUES (?, ?, ?, ?, NULL, ?, ?)", (security_id, price_date, close, day, batch_id, line)
        )


def publish_positions(conn, batch_id, day):
    conn.execute(
        """INSERT INTO positions (as_of, account_id, security_id, quantity, batch_id, source_line)
           SELECT :day, p.account_id, s.security_id, p.quantity, p.batch_id, p.source_line
           FROM stg_positions AS p JOIN stg_securities AS s ON s.batch_id = p.batch_id AND s.ticker = p.ticker
           WHERE p.batch_id = :batch
           ON CONFLICT (as_of, account_id, security_id) DO UPDATE SET
               quantity = excluded.quantity, batch_id = excluded.batch_id, source_line = excluded.source_line""",
        {"day": day, "batch": batch_id},
    )


def publish(db_path):
    """Check and publish staged batches, one business day at a time, oldest first.

    Returns the batch ids published by this run. Stops at the first date whose delivery is missing,
    blocked by a quality check, or not yet staged. A crash rolls back the batch and is raised again.
    """
    conn = connect(db_path)
    published_now = []
    try:
        while True:
            batch = next_batch(conn)
            if batch is None or batch[2] != "staged":
                break
            batch_id, day, _status = batch
            with conn:  # the checks' results, the publication and the new status: all or nothing
                failed = check_batch(conn, batch_id, day)
                if failed:
                    conn.execute(
                        "UPDATE load_log SET status = 'blocked', message = ? WHERE batch_id = ?",
                        ("failed " + ", ".join(failed), batch_id),
                    )
                else:
                    publish_securities(conn, batch_id, day)  # first: prices and positions resolve through it
                    publish_prices(conn, batch_id, day)
                    publish_positions(conn, batch_id, day)
                    conn.execute("UPDATE load_log SET status = 'published' WHERE batch_id = ?", (batch_id,))
            if failed:
                break  # a blocked date is never stepped over
            published_now.append(batch_id)
    finally:
        conn.close()
    return published_now


# ---- Part 3: reconcile, trace and report ------------------------------------------------

MONEY_TOLERANCE = 0.01


def reconcile(db_path, business_date):
    """Compare the published tables for `business_date` with the custodian's control totals.

    Prices are taken as the firm knew them on that date. Writes one row per measure to `reconciliation`
    and returns {measure: {"control", "published", "difference", "agrees"}}.
    """
    conn = connect(db_path)
    try:
        found = conn.execute(
            "SELECT manifest FROM load_log WHERE business_date = ? AND status = 'published'", (business_date,)
        ).fetchone()
        if found is None:
            raise ValueError(f"{business_date} has not been published")
        manifest = json.loads(found[0])
        rows, quantity = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(quantity), 0) FROM positions WHERE as_of = ?", (business_date,)
        ).fetchone()
        values = dict(
            conn.execute(
                """SELECT m.currency, SUM(p.quantity * c.close)
                   FROM positions AS p
                   JOIN security_master AS m
                     ON m.security_id = p.security_id
                    AND m.valid_from <= p.as_of AND (m.valid_to IS NULL OR p.as_of < m.valid_to)
                   JOIN prices AS c
                     ON c.security_id = p.security_id AND c.price_date = p.as_of
                    AND c.known_from <= p.as_of AND (c.known_to IS NULL OR p.as_of < c.known_to)
                   WHERE p.as_of = ?
                   GROUP BY m.currency""",
                (business_date,),
            ).fetchall()
        )
        measures = {
            "positions.rows": (manifest["files"]["positions.csv"], rows),
            "positions.quantity": (manifest["controls"]["positions.quantity"], quantity),
        }
        for measure, control in manifest["controls"].items():
            if measure.startswith("market_value."):
                measures[measure] = (control, values.get(measure.split(".", 1)[1], 0.0))
        result = {}
        for measure, (control, published) in measures.items():
            difference = published - control
            if measure.startswith("market_value."):
                agrees = abs(difference) <= MONEY_TOLERANCE
            else:
                agrees = difference == 0
            result[measure] = {"control": control, "published": published, "difference": difference, "agrees": agrees}
        with conn:
            conn.executemany(
                """INSERT INTO reconciliation VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT (business_date, measure) DO UPDATE SET control = excluded.control,
                       published = excluded.published, difference = excluded.difference, agrees = excluded.agrees""",
                [
                    (business_date, m, r["control"], r["published"], r["difference"], int(r["agrees"]))
                    for m, r in result.items()
                ],
            )
    finally:
        conn.close()
    return result


def lineage_gaps(db_path):
    """The number of published rows whose lineage does not lead to a staged line of a published batch."""
    conn = connect(db_path)
    try:
        total = 0
        for table, staging in [("security_master", "stg_securities"), ("prices", "stg_prices"), ("positions", "stg_positions")]:
            total += conn.execute(
                f"""SELECT COUNT(*) FROM {table} AS t
                    WHERE NOT EXISTS (
                        SELECT 1 FROM {staging} AS s JOIN load_log AS l ON l.batch_id = s.batch_id
                        WHERE s.batch_id = t.batch_id AND s.source_line = t.source_line
                          AND l.status = 'published')"""
            ).fetchone()[0]
        return total
    finally:
        conn.close()


def unreconciled_dates(db_path):
    conn = connect(db_path)
    try:
        return [
            row[0]
            for row in conn.execute(
                """SELECT business_date FROM load_log AS l WHERE status = 'published'
                   AND NOT EXISTS (SELECT 1 FROM reconciliation AS r WHERE r.business_date = l.business_date)
                   ORDER BY business_date"""
            )
        ]
    finally:
        conn.close()


def state(db_path):
    """What is blocked, what is waiting, and the latest published date, after the run."""
    conn = connect(db_path)
    try:
        published_dates = "SELECT business_date FROM load_log WHERE status = 'published'"
        blocked = {}
        for batch_id, in conn.execute(
            f"SELECT batch_id FROM load_log WHERE status = 'blocked' AND business_date NOT IN ({published_dates}) "
            "ORDER BY batch_id"
        ).fetchall():
            blocked[batch_id] = [
                row[0]
                for row in conn.execute(
                    "SELECT check_name FROM quality_report WHERE batch_id = ? AND status = 'fail' ORDER BY check_name",
                    (batch_id,),
                )
            ]
        waiting = [
            row[0]
            for row in conn.execute(
                f"SELECT batch_id FROM load_log WHERE status = 'staged' AND business_date NOT IN ({published_dates}) "
                "ORDER BY batch_id"
            )
        ]
        last = conn.execute(f"SELECT MAX(business_date) FROM ({published_dates})").fetchone()[0]
        return blocked, waiting, last
    finally:
        conn.close()


def run_pipeline(db_path, inbox, report_path):
    """Land, publish, reconcile; then write the run report to `report_path` and return it.

    If any stage raises, the report is still written, with the error, and the error is raised again.
    """
    report = {"landed": [], "published": [], "reconciliation": {}, "error": None}
    try:
        report["landed"] = land(db_path, inbox)
        report["published"] = publish(db_path)
        for business_date in unreconciled_dates(db_path):
            report["reconciliation"][business_date] = reconcile(db_path, business_date)
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        blocked, waiting, last = state(db_path)
        report["blocked"] = blocked
        report["waiting"] = waiting
        report["last_published"] = last
        report["lineage_gaps"] = lineage_gaps(db_path)
        breaks = any(
            not measure["agrees"] for day in report["reconciliation"].values() for measure in day.values()
        )
        if report["error"]:
            report["status"] = "failed"
        elif blocked:
            report["status"] = "blocked"
        elif breaks:
            report["status"] = "break"
        elif waiting:
            report["status"] = "waiting"
        else:
            report["status"] = "ok"
        Path(report_path).parent.mkdir(parents=True, exist_ok=True)
        Path(report_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ---- Tests of the reconciliation ------------------------------------------------------------


def fresh_week(name, with_resend=True):
    """A copy of the week's deliveries and an empty database, both private to one test."""
    inbox = Path(f"{name}_inbox")
    shutil.rmtree(inbox, ignore_errors=True)
    shutil.copytree("inbox", inbox)
    db = f"{name}.db"
    Path(db).unlink(missing_ok=True)
    land(db, inbox)
    publish(db)
    if with_resend:
        shutil.rmtree(inbox / "2026-10-29")
        shutil.copytree("redelivery/2026-10-29", inbox / "2026-10-29")
        land(db, inbox)
        publish(db)
    return db


def test_a_clean_day_after_the_ticker_change_agrees():
    db = fresh_week("test_clean")
    for day in ["2026-10-28", "2026-10-30"]:
        result = reconcile(db, day)
        assert all(measure["agrees"] for measure in result.values()), (day, result)


def test_the_stale_close_stays_a_break_after_its_correction():
    db = fresh_week("test_stale")
    result = reconcile(db, "2026-10-27")
    usd = result["market_value.USD"]
    assert not usd["agrees"]
    assert abs(usd["difference"] - (-75646.20)) < 0.01
    assert all(m["agrees"] for name, m in result.items() if name != "market_value.USD")


def test_a_changed_quantity_is_a_break():
    db = fresh_week("test_quantity", with_resend=False)
    conn = sqlite3.connect(db)
    with conn:
        conn.execute("UPDATE positions SET quantity = quantity + 100 WHERE as_of = '2026-10-26' AND account_id = 'ACC0001'")
    conn.close()
    result = reconcile(db, "2026-10-26")
    assert not result["positions.quantity"]["agrees"]
    assert result["positions.quantity"]["difference"] > 0


if __name__ == "__main__":
    # A copy of the week as it stood on Friday morning: the deliveries themselves are evidence.
    shutil.rmtree("morning", ignore_errors=True)
    shutil.copytree("inbox", "morning")
    first = run_pipeline("research.db", "morning", "reports/first.json")
    print(first["status"], "| published:", first["published"], "| blocked:", first["blocked"])
    for day, measures in first["reconciliation"].items():
        breaks = {name: round(m["difference"], 2) for name, m in measures.items() if not m["agrees"]}
        print(" ", day, breaks or "reconciles")
    shutil.rmtree("morning/2026-10-29")
    shutil.copytree("redelivery/2026-10-29", "morning/2026-10-29")  # the custodian's resend
    second = run_pipeline("research.db", "morning", "reports/second.json")
    print(second["status"], "| published:", second["published"], "| last published:", second["last_published"])
