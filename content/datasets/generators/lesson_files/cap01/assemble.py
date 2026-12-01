"""Assemble checks.py, solution.py and starter.py for every part from the scratch sources."""
import ast, re
from pathlib import Path
HERE = Path(__file__).parent
LESSON = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/CAP/CAP01")
CHECK_HEADER = '''import inspect
import math
import os
import re
import shutil
import sqlite3
import time
import tomllib
from datetime import date, timedelta

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short

'''
TITLES = {1: "Part 1: the point-in-time layer", 2: "Part 2: one currency and the thirteen metrics",
          3: "Part 3: the criteria file and the screen", 4: "Part 4: explanations, tests and the analysts' guide"}
TASKS = {
    1: "# Part 1: the point-in-time layer.\n# Write add_pit_layer(conn), known_filings(conn, as_of) and point_in_time(conn, as_of) as the brief specifies.\n",
    2: "# Part 2: one currency.\n# Write snapshot(conn, as_of, currency=\"USD\") as the brief specifies.\n",
    3: "# Part 3: the screen.\n# Write load_criteria(path) and screen(conn, criteria_path) as the brief specifies.\n",
    4: "# Part 4: tests and guide.\n# Write explain(conn, criteria_path, ticker), your test_ functions and GUIDE as the brief specifies.\n",
}

def split(path):
    """(imports, body without module docstring and imports)"""
    text = (HERE / path).read_text().split('\n\nif __name__')[0]
    tree = ast.parse(text)
    lines = text.splitlines()
    drop = set()
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(ast.get_source_segment(text, node))
            drop.update(range(node.lineno - 1, node.end_lineno))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and node is tree.body[0]:
            drop.update(range(node.lineno - 1, node.end_lineno))
    body = "\n".join(l for i, l in enumerate(lines) if i not in drop).strip() + "\n"
    return imports, body

def checks_body(path):
    text = (HERE / path).read_text()
    out = [l for l in text.splitlines() if not re.match(r"^(import |from \S+ import )", l)]
    return "\n".join(out).strip() + "\n"

ref = checks_body("ref_engine.py"); helpers = checks_body("helpers.py")
for part in [1, 2, 3, 4]:
    if (HERE / f"checks_part{part}.py").exists():
        header = CHECK_HEADER.replace("import pandas as pd\n", "import pandas as pd\nimport pytest\n") if part == 4 else CHECK_HEADER
        (LESSON / f"part{part}" / "checks.py").write_text(header + ref + "\n\n" + helpers + "\n\n" + checks_body(f"checks_part{part}.py"))

def order_imports(imports):
    stdlib = {"math", "sqlite3", "tomllib", "re", "datetime", "pathlib"}
    local = {"research_fixture"}
    def module_of(line):
        return line.split()[1].split(".")[0]
    unique = sorted(set(imports), key=lambda l: (l.startswith("from"), module_of(l)))
    groups = [[l for l in unique if module_of(l) in stdlib],
              [l for l in unique if module_of(l) not in stdlib | local],
              [l for l in unique if module_of(l) in local]]
    return "\n\n".join("\n".join(g) for g in groups if g) + "\n"


def module(upto, extra_comment=None):
    imports, sections = [], []
    for k in range(1, upto + 1):
        path = HERE / f"sol_part{k}.py"
        if not path.exists():
            return None
        im, body = split(path.name)
        imports += im
        sections.append(f"# {'=' * 100}\n# {TITLES[k]}\n# {'=' * 100}\n\n{body}")
    doc = '"""Equity screening engine (CAP01): the reference solution to ' + ("part 1" if upto == 1 else f"parts 1 to {upto}") + '."""\n\n'
    return doc + order_imports(imports) + "\n\n" + "\n\n".join(sections)

for part in [1, 2, 3, 4]:
    folder = LESSON / f"part{part}"
    folder.mkdir(parents=True, exist_ok=True)
    solution = module(part)
    if solution:
        (folder / "solution.py").write_text(solution)
    if part == 1:
        (folder / "starter.py").write_text(TASKS[1])
    else:
        earlier = module(part - 1)
        if earlier:
            earlier = earlier.replace('"""Equity screening engine (CAP01): the reference solution to', '"""Equity screening engine (CAP01). Below: the reference solution to', 1)
            (folder / "starter.py").write_text(earlier.rstrip() + "\n\n\n" + TASKS[part])
print("assembled")
