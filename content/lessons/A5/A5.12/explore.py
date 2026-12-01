# Explore: change the code, run, read the output. Nothing here is graded.
import re
import sqlite3
from pathlib import Path

REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")
SOURCE = re.compile(r"\{\{\s*source\(\s*'\w+'\s*,\s*'(\w+)'\s*\)\s*\}\}")
CONFIG = re.compile(r"\{\{\s*config\(.*?\)\s*\}\}")

# The nine scripts behind the exposure report, one model per file.
models = {path.stem: path.read_text(encoding="utf-8") for path in sorted(Path("models").glob("*.sql"))}
deps = {name: set(REF.findall(sql)) for name, sql in models.items()}
for name, needs in deps.items():
    print(f"{name:<16} reads {sorted(needs) if needs else 'sources only'}")


def compile_sql(sql):
    """Replace the {{ ... }} markers with plain table names."""
    sql = CONFIG.sub("", sql)
    sql = SOURCE.sub(lambda m: m.group(1), sql)
    return REF.sub(lambda m: m.group(1), sql)


# Dev's order, from memory.
dev_order = [
    "stg_clients", "stg_accounts", "stg_securities", "stg_holdings", "stg_fx_latest",
    "dim_client", "dim_security", "fct_positions", "exposure_report",
]

conn = sqlite3.connect("firm.db")
for name in dev_order:
    conn.execute(f"DROP TABLE IF EXISTS {name}")
    conn.execute(f"CREATE TABLE {name} AS {compile_sql(models[name])}")
print("exposure_report rows and total USD:", conn.execute("SELECT COUNT(*), ROUND(SUM(value_usd), 2) FROM exposure_report").fetchone())
conn.close()
