import json
import sqlite3

import vhdbt


def quote(value):
    """A SQL literal: text in single quotes with any quote inside doubled; numbers as they are."""
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return repr(value)


def test_sql(model, column, test):
    """The SELECT that returns the rows breaking one generic test. No rows means the test passes."""
    name, options = (test, {}) if isinstance(test, str) else next(iter(test.items()))
    if name == "unique":
        return (
            f"select {column} as value, count(*) as n from {model} "
            f"where {column} is not null group by {column} having count(*) > 1"
        )
    if name == "not_null":
        return f"select * from {model} where {column} is null"
    if name == "accepted_values":
        allowed = ", ".join(quote(v) for v in options["values"])
        return (
            f"select {column} as value, count(*) as n from {model} "
            f"where {column} is not null and {column} not in ({allowed}) group by {column}"
        )
    if name == "relationships":
        parent, field = options["to"], options["field"]
        # An anti-join: NOT IN would return nothing at all if the parent column held a NULL.
        return (
            f"select child.{column} from {model} as child "
            f"left join {parent} as parent on child.{column} = parent.{field} "
            f"where child.{column} is not null and parent.{field} is null"
        )
    raise ValueError(f"unknown test {name!r}")


def run_tests(schema, conn):
    """Run every test the schema declares; one result per test, in the schema's order."""
    results = []
    for model in schema["models"]:
        for column in model.get("columns", []):
            for test in column.get("tests", []):
                sql = test_sql(model["name"], column["name"], test)
                failures = len(conn.execute(sql).fetchall())
                results.append({
                    "model": model["name"],
                    "column": column["name"],
                    "test": test if isinstance(test, str) else next(iter(test)),
                    "failures": failures,
                })
    return results


if __name__ == "__main__":
    with open("models/schema.json", encoding="utf-8") as handle:
        schema = json.load(handle)
    conn = sqlite3.connect("firm.db")
    vhdbt.run_project(vhdbt.read_project("models"), conn)
    for result in run_tests(schema, conn):
        mark = "PASS" if result["failures"] == 0 else f"FAIL {result['failures']}"
        print(f"{mark:<9} {result['test']:<16} {result['model']}.{result['column']}")
    conn.close()
