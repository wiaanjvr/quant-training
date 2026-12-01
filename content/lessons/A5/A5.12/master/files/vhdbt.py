"""vhdbt: the model runner and the test compiler from the last two tickets, packaged by Dev.

    import vhdbt
    project = vhdbt.read_project("models")
    vhdbt.run_order(project)                       # names in dependency order
    vhdbt.build_model(project, name, conn)         # drop and create one model as its view or table
    vhdbt.test_sql(model, column, test)            # the SELECT returning a test's failing rows
"""

import re
from pathlib import Path

REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")
SOURCE = re.compile(r"\{\{\s*source\(\s*'(\w+)'\s*,\s*'(\w+)'\s*\)\s*\}\}")
CONFIG = re.compile(r"\{\{\s*config\(\s*materialized\s*=\s*'(\w+)'\s*\)\s*\}\}")


def read_project(folder):
    """Every model in `folder`: name -> {"sql", "materialized", "refs", "sources"}."""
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
    """Model names, each after the models it refs; the alphabetically first ready model goes next."""
    for name, model in project.items():
        for ref in model["refs"]:
            if ref not in project:
                raise ValueError(f"model {name} refs {ref}, which is not a model in the project")
    done, order = set(), []
    while len(order) < len(project):
        ready = sorted(n for n in project if n not in done and set(project[n]["refs"]) <= done)
        if not ready:
            raise ValueError(f"cycle: these models depend on each other: {', '.join(sorted(set(project) - done))}")
        order.append(ready[0])
        done.add(ready[0])
    return order


def compile_model(project, name):
    """The model's SQL with refs and sources replaced by table names and the config marker removed."""
    sql = CONFIG.sub("", project[name]["sql"])
    sql = SOURCE.sub(lambda match: match.group(2), sql)
    return REF.sub(lambda match: match.group(1), sql).strip()


def build_model(project, name, conn):
    """Drop whatever has the model's name, then create it as its view or table."""
    existing = conn.execute("SELECT type FROM sqlite_master WHERE name = ?", (name,)).fetchone()
    if existing is not None:
        conn.execute(f"DROP {existing[0].upper()} {name}")
    kind = project[name]["materialized"]
    conn.execute(f"CREATE {kind.upper()} {name} AS {compile_model(project, name)}")


def run_project(project, conn):
    """Build every model in run order; return [(name, materialized), ...]."""
    built = []
    for name in run_order(project):
        build_model(project, name, conn)
        built.append((name, project[name]["materialized"]))
    conn.commit()
    return built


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
