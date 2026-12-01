import math
import sqlite3

SCHEMA = "CREATE TABLE IF NOT EXISTS fixings (day TEXT NOT NULL, currency TEXT NOT NULL, usd_per_unit REAL NOT NULL)"


def store_fixings(db_path, day, rates):
    """Replace the fixings stored for `day` with `rates` (currency -> US dollars per unit).

    Returns the number of fixings stored. Raises ValueError, changing nothing, for a rate that is not a
    positive number. The day's old fixings and its new ones change together or not at all.
    """
    rows = []
    for currency, rate in rates.items():
        try:
            value = float(rate)
        except (TypeError, ValueError):
            raise ValueError(f"{currency}: {rate!r} is not a rate") from None
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{currency}: {rate!r} is not a positive rate")
        rows.append((day, currency, value))
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(SCHEMA)
        with conn:
            conn.execute("DELETE FROM fixings WHERE day = ?", (day,))
            conn.executemany("INSERT INTO fixings (day, currency, usd_per_unit) VALUES (?, ?, ?)", rows)
    finally:
        conn.close()
    return len(rows)
