import os
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

import vhdbt

# Synthetic tables for the four tests, with the NULLs that each must leave alone.
SYNTHETIC = """
create table book (id integer, ticker text, segment text, adviser text, client_id integer);
insert into book values
    (1, 'ALD', 'HNW', 'Priya Nair', 1),
    (2, 'ALD', 'UHNW', 'Sean O''Hara', 2),
    (3, 'BWS', 'hnw', 'Priya Nair', NULL),
    (4, NULL, NULL, 'Thomas Ellery', 4),
    (5, NULL, 'HNW', NULL, 5),
    (6, 'CSM', 'retail', 'Sean O''Hara', 5),
    (7, 'CSM', 'hnw', 'Priya Nair', 2),
    (8, 'CSM', 'UHNW', 'Priya Nair', 9);
create table client (client_id integer, name text);
insert into client values (1, 'Okafor'), (2, 'Lindqvist'), (5, 'Ashworth'), (NULL, 'unknown');
"""


def call(s, label, name, *args):
    """Call the player's function, reporting it by a short label instead of the whole project or schema."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{label}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def synthetic():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SYNTHETIC)
    return conn


def failing(s, conn, model, column, test):
    label = f"test_sql({model!r}, {column!r}, {test!r})"
    sql = s.call("test_sql", model, column, test)
    expect.true(isinstance(sql, str), f"`{label}` should return the text of a SELECT, not {short(sql)}.")
    try:
        return conn.execute(sql).fetchall()
    except sqlite3.Error as exc:
        raise CheckFailed(f"The query from `{label}` does not run: {exc}. It was: {sql}") from None


def expect_values(rows, want, label):
    got = sorted((row[0] for row in rows), key=repr)
    if len(rows) != len(want) or got != sorted(want, key=repr):
        raise CheckFailed(f"`{label}` returns {len(rows)} failing rows, with first column {short(got)}; it should return {len(want)}: {short(sorted(want, key=repr))}.")


# Written independently of the reference solution: counts straight from SQL.
REFERENCE = {
    "unique": "select count(*) from (select {c} from {m} where {c} is not null group by {c} having count(*) > 1)",
    "not_null": "select count(*) from {m} where {c} is null",
    "accepted_values": "select count(distinct {c}) from {m} where {c} is not null and {c} not in ({v})",
    "relationships": "select count(*) from {m} as x where x.{c} is not null and not exists (select 1 from {t} as y where y.{f} = x.{c})",
}


def project_results():
    """Build the Apply project in a fresh copy of firm.db and count every declared test's failures."""
    folder = Path(os.path.relpath(tempfile.mkdtemp(dir=".")))
    shutil.copyfile("firm.db", folder / "firm.db")
    conn = sqlite3.connect(folder / "firm.db")
    vhdbt.run_project(vhdbt.read_project("models"), conn)
    schema = json.loads(Path("models/schema.json").read_text(encoding="utf-8"))
    expected = []
    for model in schema["models"]:
        for column in model["columns"]:
            for test in column["tests"]:
                name, options = (test, {}) if isinstance(test, str) else next(iter(test.items()))
                sql = REFERENCE[name].format(
                    m=model["name"], c=column["name"],
                    v=", ".join("'" + v.replace("'", "''") + "'" for v in options.get("values", [])),
                    t=options.get("to"), f=options.get("field"),
                )
                expected.append({"model": model["name"], "column": column["name"], "test": name, "failures": conn.execute(sql).fetchone()[0]})
    return schema, conn, expected


@check("unique: one row per repeated value, NULLs ignored", concept="sql.dbt_tests",
       feedback="Group by the column and keep the groups with more than one row. Two NULLs are not a duplicate: "
       "leave them to not_null with `where column is not null`.")
def unique(s):
    conn = synthetic()
    expect_values(failing(s, conn, "book", "ticker", "unique"), ["ALD", "CSM"], "test_sql('book', 'ticker', 'unique')")
    expect_values(failing(s, conn, "book", "id", "unique"), [], "test_sql('book', 'id', 'unique')")


@check("not_null: one row per NULL", concept="sql.dbt_tests")
def not_null(s):
    conn = synthetic()
    rows = failing(s, conn, "book", "ticker", "not_null")
    expect.true(len(rows) == 2, f"`test_sql('book', 'ticker', 'not_null')` returns {len(rows)} rows; two rows have no ticker.")
    expect.true(len(failing(s, conn, "book", "id", "not_null")) == 0, "`test_sql('book', 'id', 'not_null')` should return no rows.")


@check("accepted_values: one row per distinct value outside the list, NULLs ignored", concept="sql.dbt_tests",
       feedback="One row per distinct bad value: group by the column. A NULL is not reported, because "
       "`NULL NOT IN (...)` is not true; that is not_null's job.")
def accepted(s):
    conn = synthetic()
    test = {"accepted_values": {"values": ["HNW", "UHNW"]}}
    expect_values(failing(s, conn, "book", "segment", test), ["hnw", "retail"], f"test_sql('book', 'segment', {test!r})")


@check("accepted_values: a value with an apostrophe is quoted correctly", category="edge", concept="sql.dbt_tests",
       feedback="Inside a SQL string a single quote is written twice: O'Hara is 'O''Hara'. Build the list with "
       "every value quoted that way.")
def apostrophe(s):
    conn = synthetic()
    test = {"accepted_values": {"values": ["Priya Nair", "Sean O'Hara"]}}
    expect_values(failing(s, conn, "book", "adviser", test), ["Thomas Ellery"], f"test_sql('book', 'adviser', {test!r})")


@check("relationships: one row per orphan, NULLs ignored", concept="sql.dbt_tests",
       feedback="An anti-join: left join the parent on the value and keep the child rows that found nothing, "
       "leaving out children whose value is NULL.")
def relationships(s):
    conn = synthetic()
    conn.execute("delete from client where client_id is null")
    test = {"relationships": {"to": "client", "field": "client_id"}}
    expect_values(failing(s, conn, "book", "client_id", test), [4, 9], f"test_sql('book', 'client_id', {test!r})")


@check("relationships: a NULL in the parent does not hide the orphans", category="edge", concept="sql.dbt_tests",
       feedback="`value NOT IN (SELECT field FROM parent)` is never true when the parent's field holds a NULL, so the "
       "test passes whatever the data. An anti-join (`LEFT JOIN` ... `IS NULL`, or `NOT EXISTS`) does not have "
       "that weakness.")
def parent_null(s):
    conn = synthetic()
    test = {"relationships": {"to": "client", "field": "client_id"}}
    expect_values(failing(s, conn, "book", "client_id", test), [4, 9], f"test_sql('book', 'client_id', {test!r}) with a NULL client_id in client")


@check("run_tests: one result per declared test, in the schema's order", concept="sql.dbt_tests")
def shape(s):
    schema, conn, expected = project_results()
    try:
        got = call(s, "run_tests(schema, conn)", "run_tests", schema, conn)
    finally:
        conn.close()
    expect.true(isinstance(got, list), f"`run_tests(schema, conn)` should return a list, not {short(got)}.")
    expect.true(len(got) == len(expected), f"`run_tests(schema, conn)` returned {len(got)} results; the schema declares {len(expected)} tests.")
    for index, (a, b) in enumerate(zip(got, expected)):
        expect.true(isinstance(a, dict) and set(a) == {"model", "column", "test", "failures"},
                    f"Result {index} should be a dict with the keys model, column, test and failures; it is {short(a)}.")
        expect.true(isinstance(a["test"], str), f"Result {index} has `test` = {short(a['test'])}; it should be the test's name, `{b['test']}`, not its whole declaration.")
        where = (a["model"], a["column"], a["test"])
        expect.true(where == (b["model"], b["column"], b["test"]), f"Result {index} is for {where}; in the schema's order it should be {(b['model'], b['column'], b['test'])}.")


@check("run_tests counts every test's failing rows on the built project", concept="sql.quality_checks",
       feedback="A test's failures are the rows its query returns; a test that passes reports 0.")
def counts(s):
    schema, conn, expected = project_results()
    try:
        got = call(s, "run_tests(schema, conn)", "run_tests", schema, conn)
    finally:
        conn.close()
    expect.true(isinstance(got, list) and len(got) == len(expected), "This check needs one result per declared test; another check explains.")
    for a, b in zip(got, expected):
        if not isinstance(a, dict) or a.get("failures") != b["failures"]:
            raise CheckFailed(
                f"The {b['test']} test on {b['model']}.{b['column']} reports {short(a.get('failures') if isinstance(a, dict) else a)} "
                f"failing rows; its query should return {b['failures']}."
            )
