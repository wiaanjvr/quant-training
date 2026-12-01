import sqlite3, datetime, random
DB = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/firm.db"
L = "/Users/wiaanjvr/Documents/quant-training/content/lessons/A5/A5.6"

def q(v):
    if v is None: return "NULL"
    if isinstance(v, str): return "'" + v.replace("'", "''") + "'"
    return repr(v)

def last_weekday(year, month):
    d = datetime.date(year + (month == 12), month % 12 + 1, 1) - datetime.timedelta(days=1)
    while d.weekday() >= 5: d -= datetime.timedelta(days=1)
    return d.isoformat()

# ---------------------------------------------------------------- implement: the research sheet
F = ("Freya Lindqvist", "freya.lindqvist@valeharrow.example")
K_OLD = ("Kwame Asante", "k.asante@valeharrow.example")
K_NEW = ("Kwame Asante", "kwame.asante@valeharrow.example")
sheet = [
    (" kmp", "Kimber Paper", "Basic Materials", "USD", *F, 2023, 2467.13, 328.34),
    ("KMP ", "Kimber Paper", "Basic Materials", "USD", *F, 2024, 2472.85, 303.31),
    ("KMP", "Kimber Paper", "Materials", "USD", *F, 2025, 2495.71, 276.6),
    ("GRB", "Garrowby Bank", "Financials", "GBP", *K_OLD, 2023, 26730.6, 4776.6),
    ("GRB", "Garrowby Bank", "Financials", "GBP", *K_OLD, 2024, 27872.43, 5041.6),
    ("GRB", "Garrowby Bank", "Financials", "GBP", *K_NEW, 2025, 29004.78, 5379.13),
    ("SLH", "Silverton Household Products", "Consumer Staples", "EUR", *K_OLD, 2023, 8796.54, 532.27),
    ("SLH", "Silverton Household Products", "Consumer Staples", "EUR", *K_OLD, 2023, 8796.54, 532.27),
    ("SLH", "Silverton Household Products", "Consumer Staples", "EUR", *K_NEW, 2024, 8957.69, 522.98),
    ("SLH", "Silverton Household", "Consumer Staples", "EUR", *K_NEW, 2025, 9302.26, 588.6),
    ("cdg", "Cinder Gas", "Energy", "ZAR", *K_OLD, 2023, 2468.61, 149.04),
    ("CDG", "Cinder Gas", "Energy", "ZAR", *K_NEW, 2024, 2325.23, 129.82),
    ("CDG", "Cinder Gas", "Energy", "ZAR", *K_NEW, 2025, 2321.48, 113.21),
    ("ELB", "Elmstead Biosciences", "Healthcare", "USD", *F, 2023, 828.91, -422.63),
    ("ELB", "Elmstead Biosciences", "Healthcare", "USD", *F, 2024, 995.53, -387.28),
    ("ELB", "Elmstead Biosciences", "Healthcare", "USD", *F, 2025, 1172.23, -421.45),
    ("WRW", "Windrush Water", "Utilities", "ZAR", *F, None, None, None),
]
with open(f"{L}/implement/setup.sql", "w") as h:
    h.write("""-- Tobias's research sheet, imported as it was kept: one row per company per fiscal year, with the
-- company's details, and its analyst's, repeated on every row.
CREATE TABLE research_sheet (
    ticker        TEXT,
    company       TEXT,
    sector        TEXT,
    currency      TEXT,
    analyst       TEXT,
    analyst_email TEXT,
    fiscal_year   INTEGER,
    revenue_m     REAL,
    net_income_m  REAL
);

INSERT INTO research_sheet VALUES
""")
    h.write(",\n".join("    (" + ", ".join(q(v) for v in row) + ")" for row in sheet) + ";\n")

# ---------------------------------------------------------------- apply: the legacy price table
con = sqlite3.connect(DB)
rng = random.Random(56)
marlowe_dates = [last_weekday(y, m) for y in range(2022, 2027) for m in range(1, 13)
                 if "2022-06" <= f"{y}-{m:02d}" <= "2026-10"]
assert len(marlowe_dates) == 53
level, marlowe = 18.40, []
for d in marlowe_dates:
    level *= 1 + rng.gauss(0.006, 0.055)
    marlowe.append(round(level, 2))
merrow_dates = [d for d in marlowe_dates if d >= "2026-03-31"]
level, merrow = 3.10, []
for d in merrow_dates:
    level *= 1 + rng.gauss(0.01, 0.08)
    merrow.append(round(level, 2))
legacy = []
for d, c in zip(marlowe_dates, marlowe):
    legacy.append(("MRL" if d < "2025-06-02" else "MWI", d, c))
for d, c in zip(merrow_dates, merrow):
    legacy.append(("MRL", d, c))
month_ends = [r[0] for r in con.execute("SELECT MAX(date) FROM prices GROUP BY strftime('%Y-%m', date) ORDER BY 1")]
for t in ("ALD", "KMP"):
    for d in month_ends:
        c = con.execute("SELECT close FROM prices WHERE ticker=? AND date=?", (t, d)).fetchone()[0]
        legacy.append((t, d, "n/a" if (t, d) == ("ALD", "2024-07-31") else c))
legacy.sort(key=lambda r: (r[1], r[0]))
with open(f"{L}/apply/setup.sql", "w") as h:
    h.write("""-- The research database as it stood before the security master: everything keyed by ticker.

-- Today's list of covered securities, keyed by today's ticker.
CREATE TABLE legacy_securities (
    ticker   TEXT,
    name     TEXT,
    sector   TEXT,
    currency TEXT
);
INSERT INTO legacy_securities VALUES
    ('ALD', 'Aldermoor Systems', 'Technology', 'USD'),
    ('KMP', 'Kimber Paper', 'Materials', 'USD'),
    ('MRL', 'Merrow Resources', 'Materials', 'GBP'),
    ('MWI', 'Marlowe Instruments', 'Industrials', 'GBP');

-- The vendor's ticker history. last_day is the last day the company traded under that ticker;
-- NULL means it still does.
CREATE TABLE vendor_ticker_history (
    company   TEXT,
    ticker    TEXT,
    first_day TEXT,
    last_day  TEXT
);
INSERT INTO vendor_ticker_history VALUES
    ('Aldermoor Systems', 'ALD', '2009-05-14', NULL),
    ('Kimber Paper', 'KMP', '1998-02-23', NULL),
    ('Marlowe Instruments', 'MRL', '2011-04-04', '2025-05-30'),
    ('Marlowe Instruments', 'MWI', '2025-06-02', NULL),
    ('Merrow Resources', 'MRL', '2026-03-02', NULL);

-- Month-end closes as the vendor delivered them, keyed by the ticker in use on the day.
CREATE TABLE legacy_prices (
    ticker TEXT,
    date   TEXT,
    close  REAL
);
INSERT INTO legacy_prices VALUES
""")
    h.write(",\n".join("    (" + ", ".join(q(v) for v in row) + ")" for row in legacy) + ";\n")
print("legacy rows", len(legacy))
print("MARLOWE =", list(zip(marlowe_dates, ["MRL" if d < "2025-06-02" else "MWI" for d in marlowe_dates], marlowe)))
print("MERROW =", list(zip(merrow_dates, merrow)))
print(con.execute("select listed from securities where ticker in ('ALD','KMP')").fetchall())
