"""A fresh copy of the trade loader's ledger, for trying the loader as often as you like."""

import shutil
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fresh_ledger(path="ledger.db"):
    """Copy firm.db to `path` and add the loader's tables: cash_balances, positions and trade_log.

    The ledger stands as it did after the close on Friday 30 October 2026. Returns `path`.
    """
    shutil.copyfile(HERE / "firm.db", path)
    script = (HERE / "ledger_setup.sql").read_text(encoding="utf-8")
    connection = sqlite3.connect(path)
    try:
        connection.executescript(script)
    finally:
        connection.close()
    return path
