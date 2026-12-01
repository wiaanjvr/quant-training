import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

MODELS = {
    "stg_accounts", "stg_clients", "stg_fx_latest", "stg_holdings", "stg_securities",
    "dim_client", "dim_security", "fct_positions", "exposure_report",
}
TABLES = {"dim_client", "dim_security", "fct_positions", "exposure_report"}
ORDER = [
    "stg_accounts", "stg_clients", "dim_client", "stg_fx_latest", "stg_holdings",
    "fct_positions", "stg_securities", "dim_security", "exposure_report",
]

# Written from the source tables, independently of the models.
EXPOSURE = """
WITH rate AS (
    SELECT currency, usd_per_unit FROM fx_rates WHERE date = '2026-10-30'
    UNION ALL SELECT 'USD', 1.0
),
value AS (
    SELECT a.client_id, s.sector, SUM(h.market_value * r.usd_per_unit) AS value_usd
    FROM holdings AS h
    JOIN accounts AS a ON a.account_id = h.account_id
    JOIN securities AS s ON s.ticker = h.ticker
    JOIN rate AS r ON r.currency = a.currency
    GROUP BY a.client_id, s.sector
)
SELECT v.client_id, c.name, v.sector, v.value_usd,
       v.value_usd / (SELECT SUM(w.value_usd) FROM value AS w WHERE w.client_id = v.client_id)
FROM value AS v JOIN clients AS c ON c.client_id = v.client_id
ORDER BY v.client_id, v.sector
"""


def fake(*refs, kind="view"):
    return {"sql": "select 1 as x", "materialized": kind, "refs": list(refs), "sources": []}


def call(s, label, name, *args):
    """Call the player's function, reporting it by a short label instead of the whole project."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def project_of(s):
    project = s.call("read_project", "models")
    expect.true(isinstance(project, dict), f"`read_project(\"models\")` should return a dict, not {short(project)}.")
    if set(project) != MODELS:
        raise CheckFailed(f"`read_project(\"models\")` found {sorted(project)}; the folder holds the nine models {sorted(MODELS)}.")
    return project


def fresh_database():
    """A copy of firm.db with nothing built in it, in a new folder."""
    folder = Path(os.path.relpath(tempfile.mkdtemp(dir=".")))
    shutil.copyfile("firm.db", folder / "firm.db")
    conn = sqlite3.connect(folder / "firm.db")
    for kind, name in conn.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall():
        if name in MODELS:
            conn.execute(f"DROP {kind.upper()} {name}")
    conn.commit()
    return conn


def order_of(s, project, what="run_order(project)"):
    order = call(s, what, "run_order", project)
    expect.true(isinstance(order, list), f"`{what}` should return a list of model names, not {short(order)}.")
    return order


@check("read_project reads every model, its materialisation, refs and sources", concept="sql.dbt_models",
       feedback="Each file's name without `.sql` is the model's name. The config marker gives the materialisation, "
       "and a model without one is a view. `REF.findall` and `SOURCE.findall` list the dependencies; sort them and "
       "remove repeats.")
def reads_project(s):
    project = project_of(s)
    for name in sorted(MODELS):
        model = project[name]
        expect.true(isinstance(model, dict) and {"sql", "materialized", "refs", "sources"} <= set(model),
                    f"`project[{name!r}]` should be a dict with the keys sql, materialized, refs and sources.")
        want = "table" if name in TABLES else "view"
        expect.true(model["materialized"] == want, f"`project[{name!r}][\"materialized\"]` is {model['materialized']!r}; it should be {want!r}.")
    expect.true(list(project["fct_positions"]["refs"]) == ["stg_accounts", "stg_fx_latest", "stg_holdings"],
                f"`project[\"fct_positions\"][\"refs\"]` is {project['fct_positions']['refs']!r}.")
    expect.true(list(project["exposure_report"]["refs"]) == ["dim_client", "dim_security", "fct_positions"],
                f"`project[\"exposure_report\"][\"refs\"]` is {project['exposure_report']['refs']!r}.")
    sources = [tuple(x) for x in project["stg_fx_latest"]["sources"]]
    expect.true(sources == [("firm", "fx_rates")], f"`project[\"stg_fx_latest\"][\"sources\"]` is {sources!r}; it should be [('firm', 'fx_rates')].")
    expect.true(list(project["stg_clients"]["refs"]) == [], "A staging model refs no other model.")


@check("run_order builds every model after the models it refs", concept="sql.dbt_models",
       feedback="A model is ready when every model in its refs is already in the order. Repeatedly add a ready model "
       "until all are placed.")
def respects_dependencies(s):
    project = project_of(s)
    order = order_of(s, project)
    expect.true(sorted(order) == sorted(MODELS), f"`run_order(project)` should name each of the nine models once; it gave {order}.")
    position = {name: i for i, name in enumerate(order)}
    for name in order:
        for ref in project[name]["refs"]:
            if position[ref] > position[name]:
                raise CheckFailed(f"`run_order(project)` builds {name} before {ref}, which {name} reads.")


@check("run_order takes the alphabetically first ready model each time", concept="sql.dbt_models",
       feedback="When several models are ready, choose the first in alphabetical order, then look again: a model "
       "that has just become ready may come before the others.")
def tie_break(s):
    order = order_of(s, project_of(s))
    expect.true(order == ORDER, f"`run_order(project)` gives {order}; with the alphabetical rule it is {ORDER}.")


@check("run_order refuses a ref to a model that does not exist", category="edge", concept="sql.dbt_models",
       feedback="Before ordering, look at every ref: one that names no model in the project is a typo or a deleted "
       "file, and the build must stop with a message naming it.")
def unknown_ref(s):
    project = {"report": fake("positons"), "positions": fake()}
    error = expect.raises(ValueError, s.fn("run_order"), project, what="run_order(project with a ref to 'positons')")
    expect.true("positons" in str(error), f"The ValueError should name the missing model `positons`; it says: {error}")


@check("run_order refuses a cycle and names the models in it", category="edge", concept="sql.dbt_models",
       feedback="If models remain but none is ready, they depend on each other. Raise a ValueError naming the models "
       "that could not be ordered, instead of looping for ever or failing with an IndexError.")
def cycle(s):
    project = {"a_report": fake("b_fact"), "b_fact": fake("c_staging"), "c_staging": fake("a_report"), "d_other": fake()}
    error = expect.raises(ValueError, s.fn("run_order"), project, what="run_order(project with a cycle)")
    for name in ("a_report", "b_fact", "c_staging"):
        expect.true(name in str(error), f"The ValueError should name every model in the cycle; it does not name {name}: {error}")


@check("compile_model gives SQL that SQLite can run", concept="sql.dbt_models",
       feedback="Replace each `{{ ref('x') }}` with `x` and each `{{ source('firm', 't') }}` with `t`, and remove the "
       "config marker. `pattern.sub` takes a function of the match: `match.group(1)` is the first captured name.")
def compiles(s):
    project = project_of(s)
    for name in ("stg_fx_latest", "fct_positions", "exposure_report"):
        sql = call(s, f"compile_model(project, {name!r})", "compile_model", project, name)
        expect.true(isinstance(sql, str), f"`compile_model(project, {name!r})` should return text.")
        expect.true("{{" not in sql and "}}" not in sql, f"`compile_model(project, {name!r})` still contains a {{{{ }}}} marker.")
    sql = call(s, "compile_model(project, 'stg_fx_latest')", "compile_model", project, "stg_fx_latest")
    conn = fresh_database()
    try:
        rows = conn.execute(sql).fetchall()
    except sqlite3.Error as exc:
        raise CheckFailed(f"The compiled `stg_fx_latest` does not run: {exc}") from None
    finally:
        conn.close()
    expect.true(sorted(r[0] for r in rows) == ["EUR", "GBP", "USD", "ZAR"], f"The compiled `stg_fx_latest` returns {short(rows)}; it should give a rate for each of the four currencies.")


@check("run_project builds each model as its view or table, in run order", concept="sql.dbt_models",
       feedback="For each model in run order, `CREATE VIEW name AS ...` or `CREATE TABLE name AS ...` with the compiled "
       "SQL, and return the (name, materialized) pairs in the order built.")
def builds(s):
    project = project_of(s)
    conn = fresh_database()
    try:
        built = call(s, "run_project(project, conn)", "run_project", project, conn)
        kinds = dict(conn.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view')").fetchall())
    finally:
        conn.close()
    want = [(name, "table" if name in TABLES else "view") for name in ORDER]
    expect.true([tuple(x) for x in built or []] == want, f"`run_project(project, conn)` returned {short(built)}; it should return {short(want)}.")
    for name in MODELS:
        expected = "table" if name in TABLES else "view"
        expect.true(kinds.get(name) == expected, f"After `run_project`, `{name}` is a {kinds.get(name, 'missing object')}; it should be a {expected}.")


@check("The exposure report agrees with an independent calculation", category="numerical", concept="sql.dbt_models")
def report_values(s):
    project = project_of(s)
    conn = fresh_database()
    try:
        call(s, "run_project(project, conn)", "run_project", project, conn)
        got = conn.execute("SELECT client_id, client_name, sector, value_usd, weight FROM exposure_report ORDER BY client_id, sector").fetchall()
        want = conn.execute(EXPOSURE).fetchall()
    finally:
        conn.close()
    expect.true(len(got) == len(want), f"`exposure_report` has {len(got)} rows; it should have {len(want)}.")
    for a, b in zip(got, want):
        if a[:3] != b[:3] or abs(a[3] - b[3]) > 0.01 or abs(a[4] - b[4]) > 1e-9:
            raise CheckFailed(f"The row {short(a)} should be {short(b)}.")


@check("run_project can run again, even after a model changes from view to table", category="edge", concept="sql.dbt_models",
       feedback="Before creating a model, remove whatever already has its name. SQLite refuses `DROP TABLE` on a view "
       "and `DROP VIEW` on a table: `SELECT type FROM sqlite_master WHERE name = ?` says which it is.")
def rerun(s):
    project = project_of(s)
    conn = fresh_database()
    try:
        call(s, "run_project(project, conn)", "run_project", project, conn)
        call(s, "run_project(project, conn)", "run_project", project, conn)
        project["stg_clients"]["materialized"] = "table"
        project["dim_client"]["materialized"] = "view"
        call(s, "run_project(project, conn)", "run_project", project, conn)
        kinds = dict(conn.execute("SELECT name, type FROM sqlite_master").fetchall())
        rows = conn.execute("SELECT COUNT(*) FROM exposure_report").fetchone()[0]
    finally:
        conn.close()
    expect.true(kinds.get("stg_clients") == "table" and kinds.get("dim_client") == "view",
                "After switching materialisations and running again, `stg_clients` should be a table and `dim_client` a view.")
    expect.true(rows > 0, "After three runs, `exposure_report` should still have its rows.")


@check("Your unit tests catch a sorter that ignores dependencies and one that misses cycles", concept="se.unit_tests",
       feedback="A test is worth having when it fails on wrong code. Give `run_order` a small project whose "
       "alphabetical order is wrong and assert the exact order; and assert that a project with a cycle raises "
       "ValueError (`with pytest.raises(ValueError):`).")
def unit_tests(s):
    s.expect_tests_pass()
    s.expect_tests_catch("run_order", lambda project: sorted(project), "returns the models in alphabetical order, ignoring their refs")

    def no_cycle_check(project):
        done, order = set(), []
        while len(order) < len(project):
            ready = sorted(n for n in project if n not in done and set(project[n]["refs"]) <= done)
            if not ready:
                return order + sorted(set(project) - done)
            order.append(ready[0])
            done.add(ready[0])
        return order

    s.expect_tests_catch("run_order", no_cycle_check, "returns an order for a project with a cycle instead of raising")
