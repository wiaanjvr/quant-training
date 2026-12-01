import os
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

import vhdbt

MODELS = [
    "stg_accounts", "stg_clients", "dim_client", "stg_fx_latest", "stg_holdings",
    "fct_positions", "stg_securities", "dim_security", "exposure_report",
]

# A small desk project: a feeds b and c, b and c feed d, e stands alone.
DESK = {
    "a.sql": "select id, amount from {{ source('desk', 'trades') }}\n",
    "b.sql": "{{ config(materialized='table') }}\nselect id, amount * 2 as doubled from {{ ref('a') }}\n",
    "c.sql": "select id from {{ ref('a') }} where amount > 0\n",
    "d.sql": "{{ config(materialized='table') }}\nselect b.id, b.doubled from {{ ref('b') }} as b join {{ ref('c') }} as c on c.id = b.id\n",
    "e.sql": "select count(*) as n from {{ source('desk', 'trades') }}\n",
}
DESK_SCHEMA = {"models": [
    {"name": "a", "columns": [{"name": "id", "tests": ["unique", "not_null"]}]},
    {"name": "c", "columns": [{"name": "id", "tests": ["not_null"]}]},
    {"name": "d", "columns": [{"name": "id", "tests": ["unique"]}]},
]}


def call(s, label, name, *args):
    """Call the player's function, reporting it by a short label instead of the whole project or schema."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def desk(changes=None, schema=True, trades=((1, 10.0), (2, -5.0), (3, 7.0))):
    """Write the desk project into a fresh folder with its own database; return (folder, connection)."""
    folder = Path(os.path.relpath(tempfile.mkdtemp(dir=".")))
    models = folder / "models"
    models.mkdir()
    for name, sql in {**DESK, **(changes or {})}.items():
        (models / name).write_text(sql, encoding="utf-8")
    if schema:
        (models / "schema.json").write_text(json.dumps(DESK_SCHEMA), encoding="utf-8")
    conn = sqlite3.connect(folder / "desk.db")
    conn.execute("create table trades (id integer, amount real)")
    conn.executemany("insert into trades values (?, ?)", trades)
    conn.commit()
    return str(models), conn


def firm(update=None):
    """A copy of firm.db with nothing built in it, optionally with a change to the source data."""
    folder = Path(os.path.relpath(tempfile.mkdtemp(dir=".")))
    shutil.copyfile("firm.db", folder / "firm.db")
    conn = sqlite3.connect(folder / "firm.db")
    for kind, name in conn.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall():
        if name in MODELS:
            conn.execute(f"DROP {kind.upper()} {name}")
    if update:
        conn.execute(update)
    conn.commit()
    return conn


def built(s, folder, conn, select=None, label=None):
    label = label or f"build({folder!r}, conn{'' if select is None else f', select={select!r}'})"
    try:
        result = s.call("build", folder, conn, select)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    expect.true(isinstance(result, list), f"`{label}` should return a list of dicts, not {short(result)}.")
    rows = []
    for item in result:
        expect.true(isinstance(item, dict) and {"model", "status", "failures"} <= set(item),
                    f"Each result of `{label}` should be a dict with model, status and failures; one is {short(item)}.")
        rows.append((item["model"], item["status"], item["failures"]))
    return rows


def expect_build(got, want, label):
    if [r[0] for r in got] != [w[0] for w in want]:
        raise CheckFailed(f"`{label}` built {[r[0] for r in got]}; it should build {[w[0] for w in want]}, in run order.")
    for g, w in zip(got, want):
        if g != w:
            raise CheckFailed(f"In `{label}`, {g[0]} has status {g[1]!r} with {g[2]!r} failures; it should be {w[1]!r} with {w[2]}.")


@check("lineage: everything upstream and downstream, however indirect", concept="sql.dbt_models",
       feedback="Upstream follows the refs, and keeps following them from every model reached; downstream does the same "
       "with the refs turned round (which models ref this one).")
def lineage_real(s):
    project = vhdbt.read_project("models")
    got = call(s, "lineage(project, 'exposure_report')", "lineage", project, "exposure_report")
    expect.true(isinstance(got, dict) and set(got) >= {"upstream", "downstream"}, f"`lineage(project, 'exposure_report')` should return a dict with upstream and downstream; it gave {short(got)}.")
    want_up = sorted(set(MODELS) - {"exposure_report"})
    expect.true(list(got["upstream"]) == want_up and list(got["downstream"]) == [],
                f"`lineage(project, 'exposure_report')` gives {short(got)}; upstream should be all eight other models and downstream empty.")
    got = call(s, "lineage(project, 'stg_fx_latest')", "lineage", project, "stg_fx_latest")
    expect.true(list(got["upstream"]) == [] and list(got["downstream"]) == ["exposure_report", "fct_positions"],
                f"`lineage(project, 'stg_fx_latest')` gives {short(got)}; downstream should be ['exposure_report', 'fct_positions'].")
    expect.raises(KeyError, s.fn("lineage"), project, "stg_prices", what="lineage(project, 'stg_prices')")


@check("build: the exposure project builds and passes every test", concept="sql.dbt_tests")
def build_clean(s):
    conn = firm()
    try:
        got = built(s, "models", conn, label="build('models', conn)")
        rows = conn.execute("SELECT COUNT(*) FROM exposure_report").fetchone()[0]
    finally:
        conn.close()
    expect_build(got, [(m, "success", 0) for m in MODELS], "build('models', conn)")
    expect.true(rows > 0, "After the build, `exposure_report` should have rows.")


@check("build: a failed test stops the report, and only the report", concept="sql.dbt_tests",
       feedback="A model whose tests return rows stays built with status fail, and every model built from it, however "
       "far down, is skipped. Models that do not depend on it still build.")
def build_with_failure(s):
    conn = firm("DELETE FROM fx_rates WHERE currency = 'GBP' AND date = '2026-10-30'")
    try:
        sterling = conn.execute("SELECT COUNT(*) FROM holdings JOIN accounts USING (account_id) WHERE accounts.currency = 'GBP'").fetchone()[0]
        got = built(s, "models", conn, label="build('models', conn) with no sterling rate on the last day")
    finally:
        conn.close()
    want = [(m, "success", 0) for m in MODELS]
    want[MODELS.index("fct_positions")] = ("fct_positions", "fail", sterling)
    want[MODELS.index("exposure_report")] = ("exposure_report", "skipped", 0)
    expect_build(got, want, "build('models', conn) with no sterling rate on the last day")


@check("build: stg_fx_latest+ rebuilds what a change to the rates can reach", concept="sql.dbt_models",
       feedback="`name+` is the model and everything downstream of it, built in run order. Models upstream or beside it "
       "are not touched; their existing tables are used as they are.")
def select_downstream(s):
    conn = firm()
    try:
        built(s, "models", conn, label="build('models', conn)")
        got = built(s, "models", conn, "stg_fx_latest+")
    finally:
        conn.close()
    expect_build(got, [("stg_fx_latest", "success", 0), ("fct_positions", "success", 0), ("exposure_report", "success", 0)], "build('models', conn, select='stg_fx_latest+')")


@check("Hidden check", hidden=True, category="edge", concept="sql.dbt_models",
       feedback="When SQLite refuses a model, or a test of it cannot run (a view is only checked when it is queried), its "
       "status is error and everything built from it is skipped; independent models still build.")
def errors(s):
    folder, conn = desk({"b.sql": "{{ config(materialized='table') }}\nselect id, amont * 2 as doubled from {{ ref('a') }}\n"})
    try:
        got = built(s, folder, conn, label="build on a project with a broken table")
    finally:
        conn.close()
    expect_build(got, [("a", "success", 0), ("b", "error", 0), ("c", "success", 0), ("d", "skipped", 0), ("e", "success", 0)], "build on a project with a broken table")
    folder, conn = desk({"c.sql": "select idd as id from {{ ref('a') }}\n"})
    try:
        got = built(s, folder, conn, label="build on a project with a broken view")
    finally:
        conn.close()
    expect_build(got, [("a", "success", 0), ("b", "success", 0), ("c", "error", 0), ("d", "skipped", 0), ("e", "success", 0)], "build on a project with a broken view")


@check("Hidden check", hidden=True, concept="sql.dbt_tests",
       feedback="A failure early in the graph skips everything downstream of it, two or more models away, while models "
       "that do not depend on it build. A skipped model is left exactly as it was: not rebuilt, not dropped.")
def failure_spreads(s):
    folder, conn = desk()
    try:
        built(s, folder, conn, label="build on a clean project")
        before = conn.execute("SELECT COUNT(*) FROM d").fetchone()[0]
        conn.execute("insert into trades values (3, 2.0)")
        conn.commit()
        got = built(s, folder, conn, label="build with a duplicated trade id")
        after = conn.execute("SELECT COUNT(*) FROM d").fetchone()[0]
    finally:
        conn.close()
    expect_build(got, [("a", "fail", 1), ("b", "skipped", 0), ("c", "skipped", 0), ("d", "skipped", 0), ("e", "success", 0)], "build with a duplicated trade id")
    expect.true(after == before, "A skipped table should be left as it was by the last build.")


@check("Hidden check", hidden=True, concept="sql.dbt_models",
       feedback="`+name` is the model and everything upstream of it; `name` alone is just that model. Each is built in "
       "run order, and only the selected models appear in the result.")
def selectors(s):
    folder, conn = desk()
    try:
        built(s, folder, conn, label="build on a clean project")
        up = built(s, folder, conn, "+d")
        one = built(s, folder, conn, "c")
        down = built(s, folder, conn, "a+")
    finally:
        conn.close()
    expect_build(up, [("a", "success", 0), ("b", "success", 0), ("c", "success", 0), ("d", "success", 0)], "build(..., select='+d')")
    expect_build(one, [("c", "success", 0)], "build(..., select='c')")
    expect_build(down, [("a", "success", 0), ("b", "success", 0), ("c", "success", 0), ("d", "success", 0)], "build(..., select='a+')")


@check("build: a project without a schema file has no tests", category="edge", concept="sql.dbt_tests")
def no_schema(s):
    folder, conn = desk(schema=False, trades=((1, 1.0), (1, 2.0)))
    try:
        got = built(s, folder, conn, label="build on a project with no schema.json")
    finally:
        conn.close()
    expect_build(got, [(m, "success", 0) for m in "abcde"], "build on a project with no schema.json")


@check("build: selecting a model that does not exist raises ValueError", category="edge", concept="sql.dbt_models")
def unknown_select(s):
    folder, conn = desk()
    try:
        error = expect.raises(ValueError, s.fn("build"), folder, conn, "f+", what="build(folder, conn, select='f+')")
    finally:
        conn.close()
    expect.true("f" in str(error), "The ValueError should name the model that was asked for.")
