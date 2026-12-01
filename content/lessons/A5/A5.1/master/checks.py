import re

from qcheck import CheckFailed, check

COLUMNS = ["ticker", "name", "sector", "currency"]
AS_OF = "2026-10-30"

# Written independently of the solution: a correlated NOT EXISTS, with the open end of a restriction
# replaced by a date far in the future.
REFERENCE = """
SELECT s.ticker AS ticker, s.name AS name, s.sector AS sector, s.currency AS currency
FROM securities AS s
WHERE NOT EXISTS (
    SELECT 1
    FROM restricted_list AS r
    WHERE r.ticker = s.ticker
      AND r.added <= '2026-10-30'
      AND COALESCE(r.lifted, '9999-12-31') > '2026-10-30'
)
ORDER BY s.currency, s.ticker
"""

# Worked out by hand from the eleven entries (in force on the day: ELB, PNF, KSC, MDO and one withheld
# name) and listed from securities.csv with pandas.
BY_HAND = [
    ('ASE', 'Ashcombe Engineering', 'Industrials', 'EUR'),
    ('CPM', 'Copperfield Metals', 'Materials', 'EUR'),
    ('CRA', 'Corran Apparel', 'Consumer Discretionary', 'EUR'),
    ('CSM', 'Calder Semiconductors', 'Technology', 'EUR'),
    ('FNM', 'Fenwick Medical', 'Healthcare', 'EUR'),
    ('HLD', 'Halcyon Data', 'Technology', 'EUR'),
    ('HRL', 'Harlow Leisure', 'Consumer Discretionary', 'EUR'),
    ('HXR', 'Helix Renewables', 'Energy', 'EUR'),
    ('RVD', 'Ravenscar Dairy', 'Consumer Staples', 'EUR'),
    ('SBT', 'Sable Therapeutics', 'Healthcare', 'EUR'),
    ('SLH', 'Silverton Household', 'Consumer Staples', 'EUR'),
    ('SLP', 'Solent Power', 'Energy', 'EUR'),
    ('BRE', 'Borealis Energy', 'Energy', 'GBP'),
    ('BWS', 'Brightwater Software', 'Technology', 'GBP'),
    ('CFA', 'Crestfall Aerospace', 'Industrials', 'GBP'),
    ('FLM', 'Fairlight Machinery', 'Industrials', 'GBP'),
    ('GRB', 'Garrowby Bank', 'Financials', 'GBP'),
    ('GWC', 'Greywell Chemicals', 'Materials', 'GBP'),
    ('HBR', 'Harbour REIT', 'Real Estate', 'GBP'),
    ('LWO', 'Lowther Offices', 'Real Estate', 'GBP'),
    ('QWL', 'Queensway Land', 'Real Estate', 'GBP'),
    ('STC', 'Stanmore Construction', 'Industrials', 'GBP'),
    ('TRS', 'Tarn Steel', 'Materials', 'GBP'),
    ('ABE', 'Abbey Estates', 'Real Estate', 'USD'),
    ('ALD', 'Aldermoor Systems', 'Technology', 'USD'),
    ('ARDM', 'Arden Motors', 'Consumer Discretionary', 'USD'),
    ('BMH', 'Beaumont Hotels', 'Consumer Discretionary', 'USD'),
    ('BSA', 'Basalt Aggregates', 'Materials', 'USD'),
    ('CGP', 'Castlegate Property', 'Real Estate', 'USD'),
    ('EMW', 'Eastmere Water', 'Utilities', 'USD'),
    ('FEL', 'Fenland Electric', 'Utilities', 'USD'),
    ('IRA', 'Ironbridge Assurance', 'Financials', 'USD'),
    ('JNF', 'Juniper Foods', 'Consumer Staples', 'USD'),
    ('KMP', 'Kimber Paper', 'Materials', 'USD'),
    ('LDR', 'Lindisfarne Retail', 'Consumer Discretionary', 'USD'),
    ('LKD', 'Larkfield Diagnostics', 'Healthcare', 'USD'),
    ('MMU', 'Marlow Mutual', 'Financials', 'USD'),
    ('NGB', 'Northgate Brewing', 'Consumer Staples', 'USD'),
    ('OKG', 'Oakhaven Grocers', 'Consumer Staples', 'USD'),
    ('QLN', 'Quillon Networks', 'Technology', 'USD'),
    ('THB', 'Thornbury Bank', 'Financials', 'USD'),
    ('TMH', 'Tamar Homeware', 'Consumer Discretionary', 'USD'),
    ('VRC', 'Verity Cloud', 'Technology', 'USD'),
    ('WRH', 'Wren Health', 'Healthcare', 'USD'),
    ('AMM', 'Amberley Mining', 'Materials', 'ZAR'),
    ('AVP', 'Avalon Petroleum', 'Energy', 'ZAR'),
    ('BKL', 'Blackwater Logistics', 'Industrials', 'ZAR'),
    ('CDG', 'Cinder Gas', 'Energy', 'ZAR'),
    ('DNP', 'Dunmore Pharma', 'Healthcare', 'ZAR'),
    ('DVR', 'Dovedale Rail', 'Industrials', 'ZAR'),
    ('HVU', 'Highveld Utilities', 'Utilities', 'ZAR'),
    ('KGN', 'Kelso Gas Networks', 'Utilities', 'ZAR'),
    ('MSG', 'Mersey Grid', 'Utilities', 'ZAR'),
    ('SRR', 'Strand Residential', 'Real Estate', 'ZAR'),
    ('WRW', 'Windrush Water', 'Utilities', 'ZAR'),
    ('YRP', 'Yarrow Provisions', 'Consumer Staples', 'ZAR'),
]

# Versions of the list the player has not seen, applied inside a savepoint and rolled back afterwards.
VARIANT = [
    "DELETE FROM restricted_list WHERE ticker = 'ELB'",
    "INSERT INTO restricted_list (ticker, reason, added, lifted) VALUES "
    "('ALD', 'Inside information: merger talks', '2026-10-29', NULL), "
    "('AMM', 'The firm is advising on a disposal', '2026-09-01', '2026-10-31'), "
    "('BWS', 'Research initiation in preparation', '2026-10-31', NULL), "
    "('CFA', 'Inside information: contract award', '2026-01-05', '2026-10-29'), "
    "(NULL, 'Inside information: name withheld by compliance', '2026-10-02', NULL)",
]


def result_rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT that builds the list.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        raise CheckFailed(
            f"Your columns are ({', '.join(s.result.columns)}); Tobias asks for ({', '.join(COLUMNS)}), in that order."
        )
    return s.result.rows


def tickers(s):
    return {row[0] for row in result_rows(s)}


def listed(s):
    """The tickers on the player's list, for checks that only make sense once the list is not empty."""
    found = tickers(s)
    if not found:
        raise CheckFailed("This check needs a list that is not empty first; the check on an empty list explains why.")
    return found


def well_shaped(s):
    """For hidden checks: True when the result has the specified columns (a visible check reports otherwise)."""
    return s.result is not None and [c.lower() for c in s.result.columns] == COLUMNS


def last_select(s):
    for statement in reversed(s.statements):
        bare = re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S).strip()
        if bare.lower().startswith(("select", "with")):
            return bare.rstrip().rstrip(";")
    raise CheckFailed("I could not find a final SELECT statement to re-run.")


def run_variant(s, changes, queries):
    """Apply changes to restricted_list, run each query, and undo the changes whatever happens."""
    s.db.execute("SAVEPOINT variant")
    try:
        for change in changes:
            s.db.execute(change)
        return [[tuple(row) for row in s.db.execute(query).fetchall()] for query in queries]
    finally:
        s.db.execute("ROLLBACK TO variant")
        s.db.execute("RELEASE variant")


@check("The columns are ticker, name, sector and currency", concept="sql.select")
def columns(s):
    result_rows(s)


@check("The list is not empty", concept="sql.null_semantics")
def not_empty(s):
    if not result_rows(s):
        raise CheckFailed(
            "Your list is empty, but most securities carry no restriction at all. Something in your condition is "
            "never TRUE. Look at every value the restricted tickers can take, including the entries whose name "
            "compliance withheld, and at what NOT IN does with each of them."
        )


@check("A restriction lifted before the day no longer applies", concept="sql.select")
def lifted_ones_return(s):
    missing = sorted({"THB", "CSM"} - listed(s))
    if missing:
        raise CheckFailed(
            f"{', '.join(missing)} {'is' if len(missing) == 1 else 'are'} missing, but {'its' if len(missing) == 1 else 'their'} "
            "restriction was lifted before 30 October. Only entries in force on the day count."
        )


@check("A security restricted on the day is not on the list", concept="sql.select")
def placing_blocked(s):
    if "KSC" in tickers(s):
        raise CheckFailed(
            "KSC is on your list, but its restriction was added on 12 October and is not lifted until November."
        )


@check("Sorted by currency, then ticker", concept="sql.select")
def sort_order(s):
    rows = result_rows(s)
    keys = [(row[3], row[0]) for row in rows]
    if keys != sorted(keys):
        raise CheckFailed("Your rows are not in order of currency and then ticker. Ask for that order with ORDER BY.")


@check("The list matches an independent query", concept="sql.null_semantics")
def reference(s):
    result_rows(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The list matches the one worked out by hand", concept="sql.relational_model")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.null_semantics",
    feedback="A restriction that has never been lifted is still in force. Its `lifted` date is NULL, and a "
    "comparison with NULL is neither true nor false, so a condition on `lifted` alone treats the open "
    "restrictions as if they did not exist. The open ones are usually the ones that matter most.",
)
def open_restrictions(s):
    if not well_shaped(s):
        return
    leaked = {"ELB", "PNF"} & tickers(s)
    if leaked:
        raise CheckFailed("An open restriction was ignored.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="sql.select",
    feedback="Check the edges of the period: a restriction applies on the day it is added, and no longer "
    "applies on the day it is lifted. A restriction added after the day of the list does not apply yet.",
)
def boundaries(s):
    if not well_shaped(s):
        return
    found = tickers(s)
    if not found:
        return  # an empty list fails a visible check with its own explanation
    if "MDO" in found or "GRB" not in found or "BKL" not in found:
        raise CheckFailed("A boundary date was treated the wrong way.")


@check(
    "Hidden check",
    hidden=True,
    category="correctness",
    concept="sql.relational_model",
    feedback="Against another version of the restricted list, your query did not give the right approved list. "
    "It must work out the restrictions from `restricted_list` as it stands, by the rules alone: entries "
    "added, lifted or withdrawn, and further entries with no ticker, must all change the answer correctly.",
)
def other_versions(s):
    if not well_shaped(s):
        return
    mine, want = run_variant(s, VARIANT, [last_select(s), REFERENCE])
    if mine != want:
        raise CheckFailed("The answer on a changed list was wrong.")
