"""vhdbt: the model runner from the last ticket, packaged by Dev so that everyone builds the same way.

    import vhdbt
    project = vhdbt.read_project("models")
    vhdbt.run_project(project, conn)     # builds every model in dependency order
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
