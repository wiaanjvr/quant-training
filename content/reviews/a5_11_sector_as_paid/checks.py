from qcheck import CheckFailed, check

COLUMNS = ["sector", "dividends_usd"]

# From the source tables, with the classification applied by date rather than through the star's keys.
REFERENCE = """
SELECT CASE WHEN t.ticker = 'LWO' AND t.date <= '2024-12-31' THEN 'Industrials' ELSE s.sector END AS sector,
       SUM(t.amount * IFNULL(fx.usd_per_unit, 1.0)) AS dividends_usd
FROM transactions AS t
JOIN securities AS s USING (ticker)
LEFT JOIN fx_rates AS fx ON fx.date = t.date AND fx.currency = t.currency
WHERE t.type = 'DIVIDEND' AND t.date LIKE '2024-%'
GROUP BY 1
ORDER BY 1
"""

# Computed with pandas from transactions.csv, fx_rates.csv and securities.csv.
BY_HAND = [
    ("Consumer Discretionary", 1048419.1585),
    ("Consumer Staples", 1051143.2619),
    ("Energy", 485267.2178),
    ("Financials", 2200836.5941),
    ("Healthcare", 235986.1274),
    ("Industrials", 1140075.4053),
    ("Materials", 954007.5165),
    ("Real Estate", 1482528.4706),
    ("Technology", 12300.6329),
    ("Utilities", 766737.709),
]
LWO_2024 = 272193.1337


def by_sector(s):
    if s.result is None or [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed("Return the columns `sector` and `dividends_usd`, in that order.")
    return dict(s.result.rows)


@check("Each dividend counted once, under the sector it had when paid", concept="sql.star_schema",
       feedback="Join the fact to the dimension on `security_key`. The fact was loaded pointing at the row that was "
       "true on the dividend's date; a join on `ticker` matches both of Lowther's rows.")
def as_paid(s):
    got = by_sector(s)
    industrials, real_estate = got.get("Industrials", 0) or 0, got.get("Real Estate", 0) or 0
    if abs(industrials - 1140075.4053) < 0.01 and abs(real_estate - (1482528.4706 + LWO_2024)) < 0.01:
        raise CheckFailed("Lowther Offices' 2024 dividends are counted under both Industrials and Real Estate: the join matched both of its dimension rows.")
    if abs(industrials - (1140075.4053 - LWO_2024)) < 0.01:
        raise CheckFailed("Lowther Offices' 2024 dividends are under Real Estate, its classification today; in 2024 it was Industrials.")
    s.expect_result(REFERENCE, ordered=True, tol=0.01)


@check("The ten sectors match the figures checked with pandas", concept="sql.star_schema")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True, tol=0.01)


@check("Only 2024 is counted", category="edge", concept="sql.star_schema")
def only_2024(s):
    got = by_sector(s)
    total = sum(v for v in got.values() if isinstance(v, (int, float)))
    want = sum(v for _, v in BY_HAND)
    if abs(total - want) > 0.01:
        raise CheckFailed(f"Your sectors add up to {total:,.2f}; all dividends dated in 2024 add up to {want:,.2f} in US dollars.")
