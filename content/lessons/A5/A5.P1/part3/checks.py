import json
import shutil
import sqlite3
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

WEEK = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
MEASURES = ["market_value.EUR", "market_value.GBP", "market_value.USD", "market_value.ZAR", "positions.quantity", "positions.rows"]
REPORT_KEYS = ["blocked", "error", "landed", "last_published", "lineage_gaps", "published", "reconciliation", "status", "waiting"]
STALE_BREAK = -75646.20  # 540,330 Pennant shares on the 27th, valued at 44.40 where the custodian used 44.54
POWER_CUT = "disk I/O error (simulated by the check)"
SCHEMA_HINT = (
    "The checks read the tables exactly as `research_schema.sql` defines them. Run that file on every "
    "connection and write into its tables and columns."
)


# ---- helpers ---------------------------------------------------------------------------------


def make_inbox(name, days=WEEK, resend=False):
    folder = Path(name)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    for day in days:
        source = Path("redelivery") / day if (resend and day == "2026-10-29") else Path("inbox") / day
        shutil.copytree(source, folder / day)
    return name


def apply_resend(inbox):
    shutil.rmtree(Path(inbox) / "2026-10-29")
    shutil.copytree(Path("redelivery") / "2026-10-29", Path(inbox) / "2026-10-29")


def fresh_db(name, schema=False):
    Path(name).unlink(missing_ok=True)
    if schema:
        conn = sqlite3.connect(name)
        conn.executescript(Path("research_schema.sql").read_text(encoding="utf-8"))
        conn.close()
    return name


def query(db, sql, params=()):
    conn = sqlite3.connect(db)
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.Error as error:
        raise CheckFailed(f"Reading the database failed: {error}. {SCHEMA_HINT}") from None
    finally:
        conn.close()


def execute(db, sql):
    conn = sqlite3.connect(db, isolation_level=None)
    try:
        conn.execute(sql)
    finally:
        conn.close()


def morning(s, db, inbox, report_path):
    """run_pipeline, with the shape of its report checked."""
    report = s.call("run_pipeline", db, inbox, report_path)
    what = f"run_pipeline({db!r}, {inbox!r}, {report_path!r})"
    expect.is_type(report, dict, what=what)
    expect.equal(sorted(report), REPORT_KEYS, what=f"the keys of the report from {what}")
    return report


def report_file(path):
    expect.true(Path(path).exists(), f"run_pipeline did not write its report to `{path}`.")
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CheckFailed(f"The report at `{path}` is not valid JSON ({error.msg}).") from None


def as_json(value):
    try:
        return json.loads(json.dumps(value))
    except TypeError as error:
        raise CheckFailed(f"The report cannot be written as JSON: {error}. Use plain numbers, text, lists and dicts.") from None


def measures_of(result, what):
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), MEASURES, what=f"the measures in {what}")
    for name, measure in result.items():
        expect.true(
            isinstance(measure, dict) and sorted(measure) == ["agrees", "control", "difference", "published"],
            f"{what}[{name!r}] should be a dict with the keys control, published, difference and agrees; it is {short(measure)}.",
        )
        expect.true(isinstance(measure["agrees"], bool), f"{what}[{name!r}]['agrees'] should be True or False, not {short(measure['agrees'])}.")
    return result


def custodian(inbox, day):
    return json.loads((Path(inbox) / day / "manifest.json").read_text(encoding="utf-8"))


# ---- a reconcile written for the checks, and the three Tobias has seen go wrong --------------


def make_reconcile(fault=None):
    def reconcile(db_path, business_date):
        conn = sqlite3.connect(db_path)
        try:
            found = conn.execute(
                "SELECT manifest FROM load_log WHERE business_date = ? AND status = 'published'", (business_date,)
            ).fetchone()
            if found is None:
                raise ValueError(f"{business_date} is not published")
            manifest = json.loads(found[0])
            count, quantity = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(quantity), 0) FROM positions WHERE as_of = ?", (business_date,)
            ).fetchone()
            on_date = "AND m.valid_from <= p.as_of AND (m.valid_to IS NULL OR p.as_of < m.valid_to)"
            known = "AND c.known_from <= p.as_of AND (c.known_to IS NULL OR p.as_of < c.known_to)"
            if fault == "fan_out":
                on_date = ""
            if fault == "current_prices":
                known = "AND c.known_to IS NULL"
            values = dict(conn.execute(
                f"""SELECT m.currency, SUM(p.quantity * c.close) FROM positions AS p
                    JOIN security_master AS m ON m.security_id = p.security_id {on_date}
                    JOIN prices AS c ON c.security_id = p.security_id AND c.price_date = p.as_of {known}
                    WHERE p.as_of = ? GROUP BY m.currency""",
                (business_date,),
            ).fetchall())
            pairs = {
                "positions.rows": (manifest["files"]["positions.csv"], count),
                "positions.quantity": (manifest["controls"]["positions.quantity"], quantity),
            }
            for name, control in manifest["controls"].items():
                if name.startswith("market_value."):
                    pairs[name] = (control, values.get(name.split(".", 1)[1], 0.0))
            result = {}
            for name, (control, published) in pairs.items():
                difference = published - control
                agrees = abs(difference) <= 0.01 if name.startswith("market_value.") else difference == 0
                if fault == "rows_only" and name != "positions.rows":
                    agrees = True
                result[name] = {"control": control, "published": published, "difference": difference, "agrees": bool(agrees)}
            with conn:
                conn.execute("DELETE FROM reconciliation WHERE business_date = ?", (business_date,))
                conn.executemany(
                    "INSERT INTO reconciliation VALUES (?, ?, ?, ?, ?, ?)",
                    [(business_date, n, r["control"], r["published"], r["difference"], int(r["agrees"])) for n, r in result.items()],
                )
            return result
        finally:
            conn.close()

    return reconcile


FAULTS = {
    "fan_out": "joins each position to every version of its security, not the version valid on the date",
    "current_prices": "values positions at the closes known today, not those known on the date",
    "rows_only": "compares only the number of positions and calls everything else agreed",
}


def sound_tests(s):
    tests = s.tests()
    expect.true(len(tests) >= 2, f"Tobias asked for at least two test functions; I found {len(tests)}: {short(sorted(tests))}.")
    outcomes = s.run_tests({"reconcile": make_reconcile()})
    return [name for name, passed, _message in outcomes if passed], outcomes


def expect_caught(s, *faults):
    sound, _outcomes = sound_tests(s)
    expect.true(sound, "None of your tests passes against a correct `reconcile`, so none of them can tell a correct one from a faulty one.")
    for fault in faults:
        failing = {name for name, passed, _m in s.run_tests({"reconcile": make_reconcile(fault)}) if not passed}
        if not failing & set(sound):
            raise CheckFailed(f"Your tests all pass against a `reconcile` that {FAULTS[fault]}. No test notices.")


# ---- checks ----------------------------------------------------------------------------------


@check(
    "The first morning's report: three days published and reconciled, the 29th blocked, the 30th waiting",
    concept="sql.pipeline_stages",
    feedback="The report describes this run and the state it left behind. `landed` and `published` list "
    "this run's batches; `blocked` maps the 29th's first delivery to ['unique_position']; `waiting` holds "
    "the 30th; `last_published` is the 28th; and `status` is `blocked`, which outranks the 27th's break. "
    "The file at report_path holds the same report as JSON.",
)
def first_morning(s):
    db, inbox = fresh_db("chk_first.db"), make_inbox("chk_first")
    path = "chk_reports/first.json"
    shutil.rmtree("chk_reports", ignore_errors=True)
    report = morning(s, db, inbox, path)
    expected = {
        "landed": [f"{day}/1" for day in WEEK],
        "published": ["2026-10-26/1", "2026-10-27/1", "2026-10-28/1"],
        "blocked": {"2026-10-29/1": ["unique_position"]},
        "waiting": ["2026-10-30/1"],
        "last_published": "2026-10-28",
        "lineage_gaps": 0,
        "error": None,
        "status": "blocked",
    }
    for key, value in expected.items():
        expect.equal(report[key], value, what=f'report["{key}"]')
    expect.equal(sorted(report["reconciliation"]), WEEK[:3], what='the dates in report["reconciliation"]')
    expect.true(report_file(path) == as_json(report), f"The report written to `{path}` is not the report `run_pipeline` returned.")


@check(
    "The 26th and the 28th agree with the custodian on every measure, after the ticker change too",
    concept="sql.reconciliation",
    feedback="On a clean day every measure agrees. If a USD market value is too high, a position is "
    "being valued twice: once the 28th is published, Lindisfarne has two versions in the security "
    "master, and a join that does not ask which version was valid on the date counts its positions "
    "twice, on every date reconciled from then on. Prices need the same test, so that a close counts "
    "once, as it was known that day.",
)
def clean_days(s):
    db, inbox = fresh_db("chk_clean.db"), make_inbox("chk_clean")
    report = morning(s, db, inbox, "chk_reports/clean.json")
    for day in ["2026-10-26", "2026-10-28"]:
        result = measures_of(as_json(report["reconciliation"][day]), f'report["reconciliation"]["{day}"]')
        controls = custodian(inbox, day)
        for name, measure in result.items():
            control = controls["files"]["positions.csv"] if name == "positions.rows" else controls["controls"][name]
            expect.close(measure["control"], control, tol=1e-6, what=f'the control of {name} on {day}')
            expect.true(measure["agrees"], f"On {day}, {name} should agree with the custodian, but the difference is "
                        f"{measure['difference']!r} (published {measure['published']!r}, control {measure['control']!r}).")
    expect.close(report["reconciliation"]["2026-10-28"]["market_value.USD"]["published"], 276933710.30, tol=0.01,
                 what="the published USD market value on the 28th")
    rows = query(db, "SELECT measure, agrees FROM reconciliation WHERE business_date = '2026-10-28' ORDER BY measure")
    expect.equal(rows, [(name, 1) for name in MEASURES], what="the rows of `reconciliation` for the 28th")


@check(
    "The 27th's stale close shows as a USD break of 75,646.20, and only there",
    concept="sql.reconciliation",
    feedback="The 27th's delivery repeated Monday's close for Pennant (44.40 instead of 44.54). It passes "
    "every quality check; the custodian's own valuation is the only control that can see it. On the 27th "
    "the USD market value should be 540,330 shares x 0.14 below the custodian's, every other measure "
    "should agree, and the `reconciliation` table should say so.",
)
def stale_close(s):
    db, inbox = fresh_db("chk_stale.db"), make_inbox("chk_stale")
    report = morning(s, db, inbox, "chk_reports/stale.json")
    result = measures_of(as_json(report["reconciliation"]["2026-10-27"]), 'report["reconciliation"]["2026-10-27"]')
    usd = result["market_value.USD"]
    expect.close(usd["difference"], STALE_BREAK, tol=0.01, what='the difference of market_value.USD on the 27th')
    expect.true(usd["agrees"] is False, "On the 27th market_value.USD should not agree.")
    others = [name for name in MEASURES if name != "market_value.USD" and not result[name]["agrees"]]
    expect.equal(others, [], what="the other measures that disagree on the 27th")
    expect.equal(query(db, "SELECT agrees FROM reconciliation WHERE business_date = '2026-10-27' AND measure = 'market_value.USD'"),
                 [(0,)], what="`agrees` for the 27th's USD market value in `reconciliation`")


@check(
    "After the resend the morning is `ok`, and the 27th's reconciliation does not change with hindsight",
    concept="sql.point_in_time",
    feedback="The second morning lands the resend, publishes the 29th and 30th, reconciles only those two, "
    "and reports `ok`; a third finds nothing to do. Reconciling the 27th again afterwards must give the "
    "same break as on the 27th: the correction published on the 29th is not what the firm knew on the "
    "27th. Its rows in `reconciliation` are replaced, not added to.",
)
def second_morning(s):
    db, inbox = fresh_db("chk_second.db"), make_inbox("chk_second")
    morning(s, db, inbox, "chk_reports/second_1.json")
    apply_resend(inbox)
    report = morning(s, db, inbox, "chk_reports/second_2.json")
    expected = {"landed": ["2026-10-29/2"], "published": ["2026-10-29/2", "2026-10-30/1"], "blocked": {}, "waiting": [],
                "last_published": "2026-10-30", "lineage_gaps": 0, "error": None, "status": "ok"}
    for key, value in expected.items():
        expect.equal(report[key], value, what=f'report["{key}"] after the resend')
    expect.equal(sorted(report["reconciliation"]), ["2026-10-29", "2026-10-30"], what='the dates reconciled after the resend')
    third = morning(s, db, inbox, "chk_reports/second_3.json")
    expect.equal((third["landed"], third["published"], third["reconciliation"], third["status"]), ([], [], {}, "ok"),
                 what="(landed, published, reconciliation, status) of a third run")
    again = measures_of(as_json(s.call("reconcile", db, "2026-10-27")), "reconcile(db, '2026-10-27')")
    expect.close(again["market_value.USD"]["difference"], STALE_BREAK, tol=0.01,
                 what="the 27th's USD difference, reconciled again after the correction was published")
    expect.equal(query(db, "SELECT COUNT(*) FROM reconciliation WHERE business_date = '2026-10-27'"), [(6,)],
                 what="the number of rows for the 27th in `reconciliation`")


@check(
    "Every published row leads back to the staged line that created it",
    concept="sql.dbt_models",
    feedback="Lineage is the published row's address: its batch and the line of that batch's file. "
    "Following it must arrive at a staged line with the same values, the ticker turned into the same "
    "security_id through that batch's securities. A version keeps the address of the line that created "
    "it, so Pennant's two closes for the 27th point at two different batches. Nothing points at the "
    "blocked delivery, and `lineage_gaps` is 0.",
)
def lineage(s):
    db, inbox = fresh_db("chk_lineage.db"), make_inbox("chk_lineage")
    morning(s, db, inbox, "chk_reports/lineage_1.json")
    apply_resend(inbox)
    morning(s, db, inbox, "chk_reports/lineage_2.json")
    mismatches = {
        "security_master": """SELECT COUNT(*) FROM security_master AS t LEFT JOIN stg_securities AS g
            ON g.batch_id = t.batch_id AND g.source_line = t.source_line
            WHERE g.batch_id IS NULL OR g.security_id <> t.security_id OR g.ticker <> t.ticker
               OR g.name <> t.name OR g.currency <> t.currency""",
        "prices": """SELECT COUNT(*) FROM prices AS t LEFT JOIN stg_prices AS g
            ON g.batch_id = t.batch_id AND g.source_line = t.source_line
            LEFT JOIN stg_securities AS k ON k.batch_id = g.batch_id AND k.ticker = g.ticker
            WHERE g.batch_id IS NULL OR k.security_id IS NOT t.security_id OR g.price_date <> t.price_date
               OR g.close <> t.close""",
        "positions": """SELECT COUNT(*) FROM positions AS t LEFT JOIN stg_positions AS g
            ON g.batch_id = t.batch_id AND g.source_line = t.source_line
            LEFT JOIN stg_securities AS k ON k.batch_id = g.batch_id AND k.ticker = g.ticker
            LEFT JOIN load_log AS l ON l.batch_id = t.batch_id
            WHERE g.batch_id IS NULL OR k.security_id IS NOT t.security_id OR g.account_id <> t.account_id
               OR g.quantity <> t.quantity OR l.business_date IS NOT t.as_of""",
    }
    for table, sql in mismatches.items():
        expect.equal(query(db, sql)[0][0], 0, what=f"rows of {table} whose lineage does not lead to a staged line with the same values")
    expect.equal(
        query(db, "SELECT close, batch_id, source_line FROM prices WHERE security_id = 'SEC0051' AND price_date = '2026-10-27' ORDER BY known_from"),
        [(44.4, "2026-10-27/1", 46), (44.54, "2026-10-29/2", 62)],
        what="(close, batch_id, source_line) of Pennant's two closes for the 27th",
    )
    expect.equal(query(db, "SELECT batch_id, source_line FROM security_master WHERE ticker = 'LFG'"), [("2026-10-28/1", 38)],
                 what="the lineage of Lindisfarne's LFG version")
    pointing = sum(query(db, f"SELECT COUNT(*) FROM {t} WHERE batch_id = '2026-10-29/1'")[0][0] for t in ("security_master", "prices", "positions"))
    expect.equal(pointing, 0, what="published rows whose lineage points at the blocked delivery")
    expect.equal(s.call("lineage_gaps", db), 0, what=f"lineage_gaps({db!r})")


@check(
    "Your tests pass against a correct reconcile",
    concept="se.unit_tests",
    feedback="I replace your `reconcile` with a correct one and run your tests. A test that fails on "
    "correct code asserts something that is not true: check the expected numbers against the brief, "
    "and give each test its own database and its own copy of the inbox, so that tests cannot disturb "
    "one another.",
)
def tests_sound(s):
    sound, outcomes = sound_tests(s)
    failed = [(name, message) for name, passed, message in outcomes if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(f"`{name}` fails against a correct `reconcile` ({message}).")


@check(
    "Your tests catch a reconcile that joins positions to every version of a security",
    concept="se.unit_tests",
    feedback="This reconcile is right until a security has two versions. From the 28th Lindisfarne has "
    "two, so its positions are counted twice in the USD market value. A test that publishes a day after "
    "the ticker change and asserts that every measure agrees will notice.",
)
def tests_catch_fan_out(s):
    expect_caught(s, "fan_out")


@check(
    "Your tests catch a reconcile that uses today's closes, and one that only counts rows",
    concept="se.unit_tests",
    feedback="Both of these agree on the 27th once Pennant's correction has been published, where a "
    "correct reconcile still reports the break that the firm saw that day. A test that publishes the "
    "whole week with the resend and asserts that the 27th's USD market value still disagrees, by about "
    "-75,646.20, catches both.",
)
def tests_catch_stale(s):
    expect_caught(s, "current_prices", "rows_only")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.idempotent_batches",
    feedback="A hidden morning fails part of the way through reconciling a day. The report must still be "
    "written, with status `failed` and the error, and the error raised. Because the run reconciles every "
    "published date that has no rows yet, a reconciliation that wrote some of its rows before failing "
    "would never be finished: its writes must be all or nothing. The next morning reconciles the dates "
    "that were missed, and only those.",
)
def failed_morning(s):
    db, inbox = fresh_db("chk_failed.db", schema=True), make_inbox("chk_failed")
    execute(db, "CREATE TRIGGER check_power_cut BEFORE INSERT ON reconciliation FOR EACH ROW "
            "WHEN NEW.business_date = '2026-10-27' AND NEW.measure = 'market_value.USD' "
            f"BEGIN SELECT RAISE(ABORT, '{POWER_CUT}'); END")
    path = "chk_reports/failed.json"
    Path(path).unlink(missing_ok=True)
    try:
        s.fn("run_pipeline")(db, inbox, path)
    except CheckFailed:
        raise
    except Exception:  # noqa: BLE001
        pass
    else:
        raise CheckFailed("run_pipeline should raise when a stage fails.")
    report = report_file(path)
    expect.equal(report.get("status"), "failed", what="the status of a failed run")
    expect.true(isinstance(report.get("error"), str) and report["error"], "A failed run's report should carry the error's text.")
    expect.true("2026-10-27" not in report.get("reconciliation", {}), "A reconciliation that failed is not in the report.")
    expect.equal(query(db, "SELECT COUNT(*) FROM reconciliation WHERE business_date = '2026-10-27'"), [(0,)],
                 what="rows left for the 27th by a reconciliation that failed")
    execute(db, "DROP TRIGGER check_power_cut")
    report = morning(s, db, inbox, "chk_reports/recovered.json")
    expect.equal(sorted(report["reconciliation"]), ["2026-10-27", "2026-10-28"], what="the dates reconciled by the next run")
    expect.equal(report["status"], "blocked", what="the status of the next run")
    expect.equal(query(db, "SELECT COUNT(*) FROM reconciliation"), [(18,)], what="the rows in `reconciliation`")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.reconciliation",
    feedback="Hidden cases damage the published tables after the fact: a position deleted, a close "
    "changed, and two rows whose lineage is broken. Each damaged measure must disagree by exactly the "
    "damage, every other measure must still agree, and `lineage_gaps` must count each row that no longer "
    "leads to a staged line of a published batch. Reconciling a date that was never published raises "
    "ValueError.",
)
def tampered(s):
    db, inbox = fresh_db("chk_tamper.db"), make_inbox("chk_tamper")
    morning(s, db, inbox, "chk_reports/tamper_1.json")
    apply_resend(inbox)
    morning(s, db, inbox, "chk_reports/tamper_2.json")
    quantity, close = query(db, """SELECT p.quantity, c.close FROM positions AS p
        JOIN prices AS c ON c.security_id = p.security_id AND c.price_date = p.as_of AND c.known_to IS NULL
        WHERE p.as_of = '2026-10-30' AND p.account_id = 'ACC0003' AND p.security_id = (
            SELECT security_id FROM security_master WHERE ticker = 'HBR')""")[0]
    conn = sqlite3.connect(db)
    with conn:
        conn.execute("DELETE FROM positions WHERE as_of = '2026-10-30' AND account_id = 'ACC0003' "
                     "AND security_id = (SELECT security_id FROM security_master WHERE ticker = 'HBR')")
        conn.execute("UPDATE prices SET close = close + 1 WHERE price_date = '2026-10-28' "
                     "AND security_id = (SELECT security_id FROM security_master WHERE ticker = 'ASE')")
        conn.execute("UPDATE positions SET source_line = 9999 WHERE as_of = '2026-10-26' AND account_id = 'ACC0001' "
                     "AND source_line = 2")
        conn.execute("UPDATE prices SET batch_id = '2026-10-29/1' WHERE price_date = '2026-10-30' AND security_id = 'SEC0002'")
    conn.close()
    friday = measures_of(as_json(s.call("reconcile", db, "2026-10-30")), "reconcile(db, '2026-10-30')")
    expect.close(friday["positions.rows"]["difference"], -1, tol=1e-9, what="the rows difference after a position is deleted")
    expect.close(friday["positions.quantity"]["difference"], -quantity, tol=1e-9, what="the quantity difference")
    expect.close(friday["market_value.GBP"]["difference"], -quantity * close, tol=0.01, what="the GBP market value difference")
    expect.equal([n for n in MEASURES if not friday[n]["agrees"]], ["market_value.GBP", "positions.quantity", "positions.rows"],
                 what="the measures that disagree on the 30th")
    ase = query(db, """SELECT SUM(p.quantity) FROM positions AS p JOIN security_master AS m ON m.security_id = p.security_id
        WHERE p.as_of = '2026-10-28' AND m.ticker = 'ASE'""")[0][0]
    wednesday = measures_of(as_json(s.call("reconcile", db, "2026-10-28")), "reconcile(db, '2026-10-28')")
    expect.close(wednesday["market_value.EUR"]["difference"], ase, tol=0.01, what="the EUR difference after a close is raised by 1")
    expect.equal([n for n in MEASURES if not wednesday[n]["agrees"]], ["market_value.EUR"], what="the measures that disagree on the 28th")
    expect.equal(s.call("lineage_gaps", db), 2, what="lineage_gaps after two rows lose their lineage")
    expect.raises(ValueError, s.fn("reconcile"), db, "2026-10-31", what="reconcile(db, '2026-10-31')")
