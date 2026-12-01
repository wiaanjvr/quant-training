import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

VALUED = "2026-10-30"
COLUMNS = ["first_flow", "days", "flows", "closing_value", "mwr", "reported"]
_CACHE = {}


def ledger(parse=False):
    """transactions.csv and holdings.csv as the checks read them, fresh copies every time."""
    if parse not in _CACHE:
        _CACHE[parse] = (
            pd.read_csv("transactions.csv", parse_dates=["date"] if parse else None),
            pd.read_csv("holdings.csv"),
        )
    transactions, holdings = _CACHE[parse]
    return transactions.copy(), holdings.copy()


def reference_rate(dates, amounts, low=-0.9999, high=1e6):
    """Independent route: bisection on the NPV, with times from datetime arithmetic."""
    stamps = [pd.Timestamp(d) for d in dates]
    times = np.array([(d - stamps[0]).days / 365 for d in stamps])
    values = np.array(amounts, dtype=float)

    def value_at(rate):
        return float((values * np.exp(-times * np.log1p(rate))).sum())

    lo, hi, f_lo = low, high, value_at(low)
    if f_lo * value_at(high) > 0:
        return float("nan")
    for _ in range(300):
        mid = (lo + hi) / 2
        f_mid = value_at(mid)
        if (f_mid > 0) == (f_lo > 0):
            lo, f_lo = mid, f_mid
        else:
            hi = mid
    return (lo + hi) / 2


def reference_table(transactions, holdings, valuation_date):
    """Independent route to the table: groupby for the closing values, bisection for the rates."""
    transactions = transactions.copy()
    transactions["date"] = pd.to_datetime(transactions["date"])
    end = pd.Timestamp(valuation_date)
    cash = transactions.groupby("account_id")["amount"].sum()
    held = holdings.groupby("account_id")["market_value"].sum()
    closing = cash.add(held, fill_value=0.0)
    flows = transactions[transactions["type"].isin(["DEPOSIT", "WITHDRAWAL"])]
    rows = {}
    for account_id, group in flows.groupby("account_id"):
        dates = list(group["date"]) + [end]
        amounts = list(-group["amount"]) + [closing[account_id]]
        first = group["date"].min()
        rows[account_id] = {
            "first_flow": first,
            "days": (end - first).days,
            "flows": len(group),
            "closing_value": float(closing[account_id]),
            "mwr": reference_rate(dates, amounts),
        }
    table = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    table.index.name = "account_id"
    period = (1 + table["mwr"]) ** (table["days"] / 365) - 1
    table["reported"] = np.where(table["days"] >= 365, table["mwr"], period)
    return table


def real_reference():
    """The reference table for the firm's ledger, computed once per run."""
    if "real" not in _CACHE:
        transactions, holdings = ledger()
        _CACHE["real"] = reference_table(transactions, holdings, VALUED)
    return _CACHE["real"]


def awkward_ledgers():
    """Hand-built ledgers, valued on 2025-12-31: same-day flows, a truncated history, an all-cash account
    with a withdrawal on the valuation date, and an account with no external flows at all."""
    rows = [
        ("S1", "ACC9001", "2025-01-02", "DEPOSIT", None, None, None, 500_000.0),
        ("S2", "ACC9001", "2025-01-03", "BUY", "ALD", 10_000, 48.0, -480_000.0),
        ("S3", "ACC9001", "2025-06-02", "DEPOSIT", None, None, None, 100_000.0),
        ("S4", "ACC9001", "2025-06-02", "WITHDRAWAL", None, None, None, -40_000.0),
        ("S5", "ACC9002", "2025-03-03", "WITHDRAWAL", None, None, None, -20_000.0),
        ("S6", "ACC9002", "2025-05-02", "DIVIDEND", "BWS", 50_000, 0.06, 3_000.0),
        ("S7", "ACC9002", "2025-09-01", "WITHDRAWAL", None, None, None, -20_000.0),
        ("S8", "ACC9003", "2025-01-02", "DEPOSIT", None, None, None, 200_000.0),
        ("S9", "ACC9003", "2025-01-03", "BUY", "CFA", 20_000, 7.5, -150_000.0),
        ("S10", "ACC9003", "2025-09-01", "SELL", "CFA", 20_000, 8.25, 165_000.0),
        ("S11", "ACC9003", "2025-12-31", "WITHDRAWAL", None, None, None, -25_000.0),
        ("S12", "ACC9004", "2025-05-02", "DIVIDEND", "BWS", 10_000, 0.06, 600.0),
    ]
    columns = ["transaction_id", "account_id", "date", "type", "ticker", "quantity", "price", "amount"]
    transactions = pd.DataFrame(rows, columns=columns)
    transactions["currency"] = "GBP"
    holdings = pd.DataFrame(
        [("ACC9001", "ALD", 10_000, 48.0, 548_000.0), ("ACC9002", "BWS", 50_000, 15.0, 900_000.0),
         ("ACC9004", "BWS", 10_000, 15.0, 180_000.0)],
        columns=["account_id", "ticker", "quantity", "average_cost", "market_value"],
    )
    return transactions, holdings


def call(s, name, *args, what):
    """Call the player's function, describing the call as the player would type it."""
    try:
        return s.call(name, *args)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def table_of(s, transactions, holdings, valuation_date, what):
    table = call(s, "mwr_table", transactions, holdings, valuation_date, what=what)
    if not isinstance(table, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {type(table).__name__}.")
    if list(table.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be exactly {COLUMNS}, in that order; they are {list(table.columns)}.")
    return table


def number(value, what):
    try:
        return float(value)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should be a number, but it is {value!r}.") from None


@check(
    "account_mwr: the Iyer Family Trust since it opened",
    concept="fin.money_weighted_return",
    feedback="The family's flows are the DEPOSIT and WITHDRAWAL rows with their signs reversed, followed by "
    "the closing value, cash plus holdings, on the valuation date. Dividends, trades and fees move money "
    "inside the account; they are not the family's flows.",
)
def iyer(s):
    transactions, holdings = ledger()
    expected = float(real_reference().loc["ACC0033", "mwr"])
    what = 'account_mwr(transactions, holdings, "ACC0033", "2026-10-30")'
    got = call(s, "account_mwr", transactions, holdings, "ACC0033", VALUED, what=what)
    expect.close(number(got, what), expected, tol=1e-8, what=what)


@check(
    "account_mwr: deposits are money the family paid in",
    concept="fin.money_weighted_return",
    feedback="The ledger signs amounts from the account's side, so a deposit is positive there. For the "
    "family a deposit is money paid in: negative. If you get a nonsensical rate or an error for an account "
    "with only deposits, the signs have not been reversed.",
)
def haddad(s):
    transactions, holdings = ledger(parse=True)
    expected = float(real_reference().loc["ACC0068", "mwr"])
    what = 'account_mwr(transactions, holdings, "ACC0068", "2026-10-30")'
    got = call(s, "account_mwr", transactions, holdings, "ACC0068", VALUED, what=what)
    expect.close(number(got, what), expected, tol=1e-8, what=what)


@check(
    "mwr_table: one row per account, the six columns, every figure right",
    concept="fin.money_weighted_return",
    feedback="Index by account_id in ascending order. `closing_value` is the sum of every amount plus the "
    "market value of the holdings; `days` runs from the first external flow to the valuation date.",
)
def table(s):
    transactions, holdings = ledger()
    what = 'mwr_table(transactions, holdings, "2026-10-30")'
    got = table_of(s, transactions, holdings, VALUED, what)
    expected = real_reference()
    expect.true(
        list(got.index) == list(expected.index),
        f"`{what}` should have one row for each of the {len(expected)} accounts, indexed by account_id in "
        f"ascending order; its index starts {list(got.index)[:4]} and has {len(got)} labels.",
    )
    for column in ["days", "flows"]:
        wrong = [a for a in expected.index if int(got.loc[a, column]) != int(expected.loc[a, column])]
        expect.true(not wrong, f"`{column}` is wrong for {wrong[0] if wrong else ''}: it is {got.loc[wrong[0], column] if wrong else ''}, it should be {expected.loc[wrong[0], column] if wrong else ''}.")
    first = pd.to_datetime(got["first_flow"])
    wrong = [a for a in expected.index if first.loc[a] != expected.loc[a, "first_flow"]]
    expect.true(not wrong, f"`first_flow` is wrong for {wrong[0] if wrong else ''}.")
    for column, tol in [("closing_value", 1e-4), ("mwr", 1e-8)]:
        for account_id in expected.index:
            expect.close(
                number(got.loc[account_id, column], f"{what}.loc[\"{account_id}\", \"{column}\"]"),
                float(expected.loc[account_id, column]), tol=tol, what=f'{what}.loc["{account_id}", "{column}"]',
            )


@check(
    "reported: a holding shorter than a year is not annualised",
    concept="fin.compounding",
    feedback="For an account held under 365 days, the client figure is the return over the days actually "
    "held: (1 + mwr) ** (days / 365) - 1. Accounts held a year or more report the annual rate itself.",
)
def reported(s):
    transactions, holdings = ledger()
    got = table_of(s, transactions, holdings, VALUED, 'mwr_table(transactions, holdings, "2026-10-30")')
    expected = real_reference()
    for account_id in ["ACC0071", "ACC0072", "ACC0068", "ACC0033"]:
        expect.close(
            number(got.loc[account_id, "reported"], "reported"), float(expected.loc[account_id, "reported"]),
            tol=1e-8, what=f'mwr_table(...).loc["{account_id}", "reported"]',
        )


@check(
    "Neither function changes the tables it is given",
    category="quality",
    concept="fin.money_weighted_return",
    feedback="Convert dates and add columns on a copy. The ledger belongs to the caller, and the next "
    "function to read it should find it as it was.",
)
def no_mutation(s):
    transactions, holdings = ledger()
    s.expect_no_mutation("account_mwr", transactions, holdings, "ACC0033", VALUED)
    s.expect_no_mutation("mwr_table", transactions, holdings, VALUED)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A hidden case is an account with a single deposit and nothing else but its closing value. "
    "Its money-weighted return has a closed form, (closing / deposit) ** (365 / days) - 1, and your "
    "function must agree with it.",
)
def single_flow(s):
    transactions, holdings = ledger()
    closing = transactions.loc[transactions["account_id"] == "ACC0029", "amount"].sum() + holdings.loc[holdings["account_id"] == "ACC0029", "market_value"].sum()
    days = (pd.Timestamp(VALUED) - pd.Timestamp("2023-11-06")).days
    expected = (closing / 8_000_000) ** (365 / days) - 1
    got = s.call("account_mwr", transactions, holdings, "ACC0029", VALUED)
    expect.close(number(got, "the single-deposit account"), expected, tol=1e-9, what="account_mwr for the single-deposit account")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A hidden ledger has a deposit and a withdrawal on the same day. Both are flows, at the same "
    "time; code that keys flows by date, or drops duplicate dates, loses one of them.",
)
def same_day(s):
    transactions, holdings = awkward_ledgers()
    expected = reference_table(transactions, holdings, "2025-12-31").loc["ACC9001", "mwr"]
    got = s.call("account_mwr", transactions, holdings, "ACC9001", "2025-12-31")
    expect.close(number(got, "the same-day account"), expected, tol=1e-8, what="account_mwr for the account with two flows on one day")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.scipy_optimize",
    feedback="A hidden ledger was cut off before the account's opening deposit, so the family's flows all point "
    "the same way and no rate balances them; another has no deposits or withdrawals at all. `account_mwr` "
    "must raise ValueError for both, and `mwr_table` must show NaN for the first, leave out the second, "
    "and carry on with the other accounts.",
)
def no_solution(s):
    transactions, holdings = awkward_ledgers()
    f = s.fn("account_mwr")
    expect.raises(ValueError, f, transactions.copy(), holdings.copy(), "ACC9002", "2025-12-31", what="account_mwr for the cut-off ledger")
    expect.raises(ValueError, f, transactions.copy(), holdings.copy(), "ACC9004", "2025-12-31", what="account_mwr for the account with no flows")
    got = s.call("mwr_table", transactions, holdings, "2025-12-31")
    expect.true(isinstance(got, pd.DataFrame), "mwr_table should return a DataFrame")
    expect.true(
        list(got.index) == ["ACC9001", "ACC9002", "ACC9003"],
        f"mwr_table on the hand-built ledgers should have one row for each account with a flow; it has {len(got)} rows.",
    )
    expect.true(bool(np.isnan(float(got.loc["ACC9002", "mwr"]))), "The account with no solution should show NaN in `mwr`.")
    expect.true(bool(np.isnan(float(got.loc["ACC9002", "reported"]))), "The account with no solution should show NaN in `reported`.")
    expect.true(not np.isnan(float(got.loc["ACC9001", "mwr"])), "The other accounts should still have their rates.")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.money_weighted_return",
    feedback="A hidden account holds no securities and has a withdrawal on the valuation date itself. Its "
    "closing value is its cash alone, and the withdrawal and the closing value are both received on that "
    "date.",
)
def all_cash(s):
    transactions, holdings = awkward_ledgers()
    expected = (215_000 / 200_000) ** (365 / 363) - 1
    got = s.call("account_mwr", transactions, holdings, "ACC9003", "2025-12-31")
    expect.close(number(got, "the all-cash account"), expected, tol=1e-8, what="account_mwr for the all-cash account")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.scipy_optimize",
    feedback="A hidden account was held for ten days and gained 30%. Annualised, that is an enormous rate, "
    "but it lies inside the range the specification gives (up to 1,000,000 as a decimal), so `account_mwr` "
    "must find it, and `reported` must show the 30% the family actually earned.",
)
def short_holding(s):
    transactions = pd.DataFrame(
        [("Q1", "ACC9010", "2026-10-20", "DEPOSIT", None, None, None, 100_000.0),
         ("Q2", "ACC9010", "2026-10-20", "BUY", "HXR", 1_000, 100.0, -100_000.0)],
        columns=["transaction_id", "account_id", "date", "type", "ticker", "quantity", "price", "amount"],
    )
    transactions["currency"] = "USD"
    holdings = pd.DataFrame([("ACC9010", "HXR", 1_000, 100.0, 130_000.0)],
                            columns=["account_id", "ticker", "quantity", "average_cost", "market_value"])
    expected = 1.3 ** (365 / 10) - 1
    got = s.call("account_mwr", transactions, holdings, "ACC9010", VALUED)
    expect.close(number(got, "the ten-day account"), expected, rel=1e-9, what="account_mwr for the ten-day account")
    table = s.call("mwr_table", transactions, holdings, VALUED)
    expect.close(number(table.loc["ACC9010", "reported"], "reported"), 0.30, tol=1e-9, what="reported for the ten-day account")
