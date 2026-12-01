import re
import sqlite3
from pathlib import Path

import pytest

REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")
SOURCE = re.compile(r"\{\{\s*source\(\s*'(\w+)'\s*,\s*'(\w+)'\s*\)\s*\}\}")
CONFIG = re.compile(r"\{\{\s*config\(\s*materialized\s*=\s*'(\w+)'\s*\)\s*\}\}")


def read_project(folder):
    """Every model in `folder`: name -> its SQL, materialisation, refs and sources."""
    project = {}
    for path in sorted(Path(folder).glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        config = CONFIG.search(sql)
        project[path.stem] = {
            "sql": sql,
            "materialized": config.group(1) if config else "view",
            "refs": sorted(set(REF.findall(sql))),
            "sources": sorted(set(SOURCE.findall(sql))),
        }
    return project


def run_order(project):
    """Model names in an order that builds each model after the models it refs.

    Kahn's algorithm: repeatedly take the alphabetically first model whose refs are all built.
    Raises ValueError for a ref to a model that does not exist, and for a cycle.
    """
    for name, model in project.items():
        for ref in model["refs"]:
            if ref not in project:
                raise ValueError(f"model {name} refs {ref}, which is not a model in the project")
    done, order = set(), []
    while len(order) < len(project):
        ready = sorted(n for n in project if n not in done and set(project[n]["refs"]) <= done)
        if not ready:
            stuck = sorted(set(project) - done)
            raise ValueError(f"cycle: these models depend on each other: {', '.join(stuck)}")
        order.append(ready[0])
        done.add(ready[0])
    return order


def compile_model(project, name):
    """The model's SQL as SQLite will run it: refs and sources become table names, config disappears."""
    sql = CONFIG.sub("", project[name]["sql"])
    sql = SOURCE.sub(lambda match: match.group(2), sql)
    sql = REF.sub(lambda match: match.group(1), sql)
    return sql.strip()


def run_project(project, conn):
    """Build every model, in run order, as a view or a table. Safe to run again."""
    built = []
    for name in run_order(project):
        existing = conn.execute("SELECT type FROM sqlite_master WHERE name = ?", (name,)).fetchone()
        if existing is not None:
            conn.execute(f"DROP {existing[0].upper()} {name}")
        kind = project[name]["materialized"]
        conn.execute(f"CREATE {kind.upper()} {name} AS {compile_model(project, name)}")
        built.append((name, kind))
    conn.commit()
    return built


def model(*refs):
    """A minimal model for the tests below."""
    return {"sql": "select 1", "materialized": "view", "refs": list(refs), "sources": []}


def test_run_order_respects_dependencies():
    project = {"a_report": model("b_fact"), "b_fact": model("c_staging"), "c_staging": model()}
    assert run_order(project) == ["c_staging", "b_fact", "a_report"]


def test_run_order_refuses_a_cycle():
    project = {"a": model("b"), "b": model("a"), "c": model()}
    with pytest.raises(ValueError):
        run_order(project)


if __name__ == "__main__":
    project = read_project("models")
    print(run_order(project))
    with sqlite3.connect("firm.db") as conn:
        for name, kind in run_project(project, conn):
            print(f"built {name} as a {kind}")
        print(conn.execute("SELECT COUNT(*), SUM(value_usd) FROM exposure_report").fetchone())
    conn.close()
