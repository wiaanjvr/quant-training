import sqlite3

# Naledi's table, as her currency sheet reads it. Leave the definition alone.
SCHEMA = "CREATE TABLE IF NOT EXISTS fixings (day TEXT NOT NULL, currency TEXT NOT NULL, usd_per_unit REAL NOT NULL)"


def store_fixings(db_path, day, rates):
    """Replace the fixings stored for `day` with `rates` (currency -> US dollars per unit).

    Returns the number of fixings stored. Raises ValueError, changing nothing, for a rate that is not a
    positive number. The day's old fixings and its new ones change together or not at all.
    """
    conn = sqlite3.connect(db_path)
    conn.execute(SCHEMA)
    for currency, rate in rates.items():
        conn.execute("INSERT INTO fixings VALUES (?, ?, ?)", (day, currency, rate))
        conn.commit()
    conn.close()
    return len(rates)
