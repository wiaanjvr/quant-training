from qcheck import CheckFailed, check

COLUMNS = ["account_id", "ticker", "name", "currency", "market_value", "usd_per_unit", "market_value_usd"]
ACCOUNTS = {"ACC0026": "EUR", "ACC0027": "GBP", "ACC0053": "USD"}
RATES = {"EUR": 1.067683, "GBP": 1.230671, "USD": 1.0}  # fx_rates on 2026-10-30; USD is one by definition

# Written independently of the solution: it starts from accounts, and looks the rate up with a scalar
# subquery inside CASE instead of an outer join.
REFERENCE = """
SELECT h.account_id AS account_id, h.ticker AS ticker, s.name AS name, s.currency AS currency,
       h.market_value AS market_value,
       CASE WHEN a.currency = 'USD' THEN 1.0
            ELSE (SELECT r.usd_per_unit FROM fx_rates AS r WHERE r.currency = a.currency AND r.date = '2026-10-30')
       END AS usd_per_unit,
       h.market_value * CASE WHEN a.currency = 'USD' THEN 1.0
            ELSE (SELECT r.usd_per_unit FROM fx_rates AS r WHERE r.currency = a.currency AND r.date = '2026-10-30')
       END AS market_value_usd
FROM accounts AS a
JOIN holdings AS h ON h.account_id = a.account_id
JOIN securities AS s ON s.ticker = h.ticker
WHERE a.client_id = 'C012'
ORDER BY market_value_usd DESC
"""

# Computed with pandas from holdings.csv, accounts.csv, securities.csv and fx_rates.csv
# (merge with validate="many_to_one", rates mapped by currency with USD at 1.0).
BY_HAND = [
    ('ACC0053', 'ELB', 'Elmstead Biosciences', 'USD', 4977582.0, 1.0, 4977582.0),
    ('ACC0053', 'FEL', 'Fenland Electric', 'USD', 3230535.0, 1.0, 3230535.0),
    ('ACC0053', 'VRC', 'Verity Cloud', 'USD', 3142967.0, 1.0, 3142967.0),
    ('ACC0053', 'PNF', 'Pennant Financial', 'USD', 2631349.0, 1.0, 2631349.0),
    ('ACC0053', 'WRH', 'Wren Health', 'USD', 2134505.0, 1.0, 2134505.0),
    ('ACC0053', 'IRA', 'Ironbridge Assurance', 'USD', 1929697.0, 1.0, 1929697.0),
    ('ACC0053', 'OKG', 'Oakhaven Grocers', 'USD', 1820428.0, 1.0, 1820428.0),
    ('ACC0027', 'QWL', 'Queensway Land', 'GBP', 1446190.0, 1.230671, 1779784.09349),
    ('ACC0027', 'HBR', 'Harbour REIT', 'GBP', 1344690.0, 1.230671, 1654870.9869900001),
    ('ACC0053', 'KSC', 'Kestrel Capital', 'USD', 1583040.0, 1.0, 1583040.0),
    ('ACC0053', 'KMP', 'Kimber Paper', 'USD', 1549635.0, 1.0, 1549635.0),
    ('ACC0027', 'STC', 'Stanmore Construction', 'GBP', 1110132.0, 1.230671, 1366207.258572),
    ('ACC0027', 'BRE', 'Borealis Energy', 'GBP', 988701.0, 1.230671, 1216765.648371),
    ('ACC0053', 'NGB', 'Northgate Brewing', 'USD', 1172473.0, 1.0, 1172473.0),
    ('ACC0027', 'GRB', 'Garrowby Bank', 'GBP', 853200.0, 1.230671, 1050008.4972),
    ('ACC0027', 'MDO', 'Meridian Oil', 'GBP', 776127.0, 1.230671, 955156.9912170001),
    ('ACC0026', 'HLD', 'Halcyon Data', 'EUR', 876660.0, 1.067683, 935994.9787799999),
    ('ACC0027', 'CFA', 'Crestfall Aerospace', 'GBP', 675396.0, 1.230671, 831190.270716),
    ('ACC0026', 'ASE', 'Ashcombe Engineering', 'EUR', 710334.0, 1.067683, 758411.536122),
    ('ACC0026', 'CRA', 'Corran Apparel', 'EUR', 639616.0, 1.067683, 682907.1297279999),
    ('ACC0026', 'SLH', 'Silverton Household', 'EUR', 625736.0, 1.067683, 668087.689688),
    ('ACC0026', 'SBT', 'Sable Therapeutics', 'EUR', 597285.0, 1.067683, 637711.040655),
    ('ACC0026', 'CSM', 'Calder Semiconductors', 'EUR', 531235.0, 1.067683, 567190.578505),
    ('ACC0027', 'GWC', 'Greywell Chemicals', 'GBP', 459225.0, 1.230671, 565154.889975),
    ('ACC0026', 'CPM', 'Copperfield Metals', 'EUR', 216239.8, 1.067683, 230875.55838339997),
]
POSITIONS = {(row[0], row[1]) for row in BY_HAND}


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT that values the positions.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(
            f"This check needs the brief's columns first. Yours are ({', '.join(s.result.columns)}); the brief asks "
            f"for ({', '.join(COLUMNS)}). Name computed columns with `AS`."
        )
    return s.result.rows


def keyed(s):
    """The player's rows by (account_id, ticker), once each position appears exactly once."""
    rows = shaped(s)
    keys = [(row[0], row[1]) for row in rows]
    if len(keys) != len(set(keys)) or not POSITIONS <= set(keys):
        raise CheckFailed("This check needs each of the family's positions exactly once first; another check explains.")
    return {(row[0], row[1]): row for row in rows}


@check("The columns are the ones in the brief, in its order", concept="sql.select")
def columns(s):
    shaped(s)


@check("Only the Okafor family's positions", concept="sql.relational_model")
def only_family(s):
    stray = sorted({row[0] for row in shaped(s)} - set(ACCOUNTS))
    if stray:
        raise CheckFailed(
            f"Your result includes account {stray[0]}, which does not belong to client C012. The family is a "
            "fact about accounts: join `accounts` and filter on `client_id`."
        )


@check("Every position appears, the dollar ones included", concept="sql.inner_outer_joins")
def all_positions(s):
    keys = {(row[0], row[1]) for row in shaped(s)}
    missing = POSITIONS - keys
    if missing and all(account == "ACC0053" for account, _ in missing):
        raise CheckFailed(
            f"The {len(missing)} positions in the dollar account ACC0053 are missing. `fx_rates` has no USD row. An "
            "inner join drops every row that finds no partner, and so does a condition on `fx_rates` placed in "
            "WHERE after a LEFT JOIN, because it is NULL for those rows. Use a LEFT JOIN whose ON clause holds "
            "every condition on `fx_rates`, and decide what the missing rate is."
        )
    if missing:
        account, ticker = sorted(missing)[0]
        raise CheckFailed(f"{len(missing)} of the family's positions are missing, for example {ticker} in {account}.")


@check("Each position appears exactly once", concept="sql.join_cardinality")
def once_each(s):
    keys = [(row[0], row[1]) for row in shaped(s)]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        account, ticker = repeated[0]
        raise CheckFailed(
            f"Your query returned {len(keys)} rows for 25 positions; {ticker} in {account} appears "
            f"{keys.count(repeated[0])} times. A rate is identified by its currency and its date: join on only "
            "one of them and each position meets every rate in that currency."
        )


@check("A dollar position has a rate of exactly 1.0", category="edge", concept="sql.null_semantics")
def dollar_rate(s):
    got = keyed(s)
    for (account, ticker), row in got.items():
        if account == "ACC0053" and row[5] != 1.0:
            raise CheckFailed(
                f"{ticker} in ACC0053 has `usd_per_unit` {row[5]!r}. After a LEFT JOIN the missing rate is NULL, "
                "and NULL times anything is NULL. A dollar is worth one dollar: COALESCE the rate to 1.0."
            )


@check("Euro and sterling positions use the rates of 30 October 2026", concept="sql.inner_outer_joins")
def rates_of_the_day(s):
    got = keyed(s)
    for (account, ticker), row in got.items():
        want = RATES[ACCOUNTS[account]]
        if account != "ACC0053" and (not isinstance(row[5], float) or abs(row[5] - want) > 1e-9):
            raise CheckFailed(
                f"{ticker} in {account} has `usd_per_unit` {row[5]!r}; the {ACCOUNTS[account]} rate on 30 October "
                f"2026 is {want}. Put the date in the join condition."
            )


@check("market_value_usd is the market value times the rate", category="numerical", concept="sql.select")
def converted(s):
    got = keyed(s)
    for (account, ticker), row in got.items():
        want = row[4] * RATES[ACCOUNTS[account]]
        if not isinstance(row[6], (int, float)) or abs(row[6] - want) > 1e-6:
            raise CheckFailed(f"For {ticker} in {account}, `market_value_usd` is {row[6]!r}; it should be {want!r}, unrounded.")


@check(
    "Each account's values still agree with the holdings book",
    category="numerical",
    concept="se.assertions",
)
def reconciles(s):
    rows = shaped(s)
    book = dict(s.query(
        "SELECT h.account_id, SUM(h.market_value) FROM holdings AS h JOIN accounts AS a ON a.account_id = h.account_id "
        "WHERE a.client_id = 'C012' GROUP BY h.account_id", fresh=True).rows)
    for account, total in book.items():
        joined = sum(row[4] for row in rows if row[0] == account and isinstance(row[4], (int, float)))
        if abs(joined - total) >= 0.005:
            raise CheckFailed(
                f"After your joins, {account}'s market values add up to {joined:,.2f} {ACCOUNTS[account]}; the holdings "
                f"book says {total:,.2f}. A join that loses or repeats rows changes the total, and the total is "
                "where it shows."
            )
    usd = sum(row[6] for row in rows if isinstance(row[6], (int, float)))
    if abs(usd - 38_072_528.15) > 0.01:
        raise CheckFailed(
            f"Your `market_value_usd` figures add up to {usd:,.2f} US dollars; the family's securities are worth "
            "38,072,528.15. Look for positions whose dollar value is missing or converted at the wrong rate."
        )


@check("Sorted by value in dollars, matching an independent query", concept="sql.inner_outer_joins")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The valuation matches the one computed separately in pandas", concept="sql.join_cardinality")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
