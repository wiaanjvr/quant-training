import json
import sqlite3
from pathlib import Path

import vhdbt


def lineage(project, name):
    """Every model `name` is built from, and every model built from it, directly or not."""
    if name not in project:
        raise KeyError(name)
    children = {model: [] for model in project}
    for model, spec in project.items():
        for ref in spec["refs"]:
            children[ref].append(model)

    def reach(start, step):
        seen, todo = set(), list(step(start))
        while todo:
            current = todo.pop()
            if current not in seen:
                seen.add(current)
                todo.extend(step(current))
        return sorted(seen)

    return {
        "upstream": reach(name, lambda m: project[m]["refs"]),
        "downstream": reach(name, lambda m: children[m]),
    }


def selected(project, select):
    """The models a selector names: all, one, one and its descendants (name+), or one and its ancestors (+name)."""
    if select is None:
        return set(project)
    name = select.strip("+")
    if name not in project:
        raise ValueError(f"no model called {name} to select")
    chosen = {name}
    family = lineage(project, name)
    if select.endswith("+"):
        chosen |= set(family["downstream"])
    if select.startswith("+"):
        chosen |= set(family["upstream"])
    return chosen


def tests_by_model(folder):
    """The schema file's tests, as model -> [(column, test), ...]; no file means no tests."""
    path = Path(folder) / "schema.json"
    if not path.exists():
        return {}
    schema = json.loads(path.read_text(encoding="utf-8"))
    return {
        model["name"]: [(column["name"], test) for column in model.get("columns", []) for test in column.get("tests", [])]
        for model in schema.get("models", [])
    }


def build(folder, conn, select=None):
    """Build the selected models in run order, test each, and skip everything downstream of a failure.

    Statuses: success, fail (built, but a test failed), error (SQLite refused it), skipped (something it
    depends on did not succeed in this build). A skipped model is not touched: its last version remains.
    """
    project = vhdbt.read_project(folder)
    tests = tests_by_model(folder)
    chosen = selected(project, select)
    status = {}
    results = []
    for name in vhdbt.run_order(project):
        if name not in chosen:
            continue
        upstream = lineage(project, name)["upstream"]
        if any(status.get(model) in ("error", "fail", "skipped") for model in upstream):
            status[name] = "skipped"
            results.append({"model": name, "status": "skipped", "failures": 0})
            continue
        try:
            vhdbt.build_model(project, name, conn)
            # A view is only checked by SQLite when it is queried, so a test can be the first to find its error.
            failures = sum(
                len(conn.execute(vhdbt.test_sql(name, column, test)).fetchall()) for column, test in tests.get(name, [])
            )
        except sqlite3.Error:
            status[name] = "error"
            results.append({"model": name, "status": "error", "failures": 0})
            continue
        status[name] = "fail" if failures else "success"
        results.append({"model": name, "status": status[name], "failures": failures})
    conn.commit()
    return results


if __name__ == "__main__":
    conn = sqlite3.connect("firm.db")
    for row in build("models", conn):
        print(row)
    print(lineage(vhdbt.read_project("models"), "stg_fx_latest"))
    for row in build("models", conn, select="stg_fx_latest+"):
        print(row)
    conn.close()
