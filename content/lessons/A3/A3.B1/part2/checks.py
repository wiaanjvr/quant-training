import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

FEED = "prices_feed_with_gaps.csv"
AUDIT_COLUMNS = ["date", "ticker", "feed_close", "repaired_close", "cause"]
CAUSE_COUNTS = {"unadjusted split": 130, "missing row": 15, "missing close": 10, "stale": 5, "fat finger": 3}
POWERS = [10.0, 100.0, 1000.0, 0.1, 0.01, 0.001]
FIRST, LAST = "2025-11-17", "2026-10-30"

_cache = {}


# ---- independent reference implementations --------------------------------------------------------

def reference_repair(feed, actions):
    """Repair a long feed one ticker at a time with plain loops: (repaired, causes) as dicts by ticker."""
    feed = feed.assign(date=pd.to_datetime(feed["date"]))
    calendar = pd.bdate_range(feed["date"].min(), feed["date"].max())
    effective = pd.to_datetime(actions["effective_date"])
    repaired, causes = {}, {}
    for ticker, rows in feed.groupby("ticker"):
        by_date = dict(zip(rows["date"], rows["close"]))
        n = len(calendar)
        present = [day in by_date for day in calendar]
        delivered = [by_date.get(day, np.nan) for day in calendar]
        factor = [1.0] * n
        for t, when, ratio in zip(actions["ticker"], effective, actions["ratio"]):
            if t == ticker:
                factor = [f * ratio if day < when else f for f, day in zip(factor, calendar)]
        value = [d / f for d, f in zip(delivered, factor)]
        cause = [None] * n
        for i in range(n):
            if factor[i] != 1.0 and not np.isnan(delivered[i]):
                cause[i] = "unadjusted split"
        have = [i for i in range(n) if not np.isnan(delivered[i])]
        corrected = list(value)
        for j in range(1, len(have) - 1):
            i, before, after = have[j], have[j - 1], have[j + 1]
            for power in POWERS:
                if 0.5 <= value[i] / value[before] / power <= 2 and 0.5 <= value[i] / value[after] / power <= 2:
                    corrected[i] = value[i] / power
                    cause[i] = "fat finger"
        known = [not np.isnan(delivered[i]) for i in range(n)]
        start = 0
        while start < len(have):
            end = start
            while end + 1 < len(have) and delivered[have[end + 1]] == delivered[have[start]]:
                end += 1
            if end - start + 1 >= 4:
                for k in range(start + 1, end + 1):
                    known[have[k]] = False
                    cause[have[k]] = "stale"
            start = end + 1
        for i in range(n):
            if not present[i]:
                cause[i] = "missing row"
            elif np.isnan(delivered[i]):
                cause[i] = "missing close"
        result = []
        for i in range(n):
            if known[i]:
                result.append(corrected[i])
                continue
            left = next((k for k in range(i - 1, -1, -1) if known[k]), None)
            right = next((k for k in range(i + 1, n) if known[k]), None)
            if left is None:
                result.append(corrected[right])
            elif right is None:
                result.append(corrected[left])
            else:
                result.append(corrected[left] + (corrected[right] - corrected[left]) * (i - left) / (right - left))
        repaired[ticker] = pd.Series(result, index=calendar)
        causes[ticker] = pd.Series(cause, index=calendar, dtype=object)
    return pd.DataFrame(repaired), pd.DataFrame(causes)


def reference_values(transactions, prices, accounts):
    """Account values and flows by walking through each account's transactions in date order."""
    tx = transactions.assign(date=pd.to_datetime(transactions["date"])).sort_values("date", kind="stable")
    column = {ticker: j for j, ticker in enumerate(prices.columns)}
    grid = prices.to_numpy(dtype=float)
    values = np.zeros((len(prices.index), len(accounts)))
    flows = np.zeros((len(prices.index), len(accounts)))
    for a, account in enumerate(accounts):
        mine = list(tx[tx["account_id"] == account].itertuples(index=False))
        cash, held, k = 0.0, {}, 0
        for d, day in enumerate(prices.index):
            while k < len(mine) and mine[k].date <= day:
                row = mine[k]
                cash += row.amount
                if row.type == "BUY":
                    held[row.ticker] = held.get(row.ticker, 0.0) + row.quantity
                elif row.type == "SELL":
                    held[row.ticker] = held.get(row.ticker, 0.0) - row.quantity
                if row.type in ("DEPOSIT", "WITHDRAWAL") and row.date == day:
                    flows[d, a] += row.amount
                k += 1
            values[d, a] = cash + sum(q * grid[d, column[t]] for t, q in held.items() if q != 0)
    frame = dict(index=prices.index, columns=list(accounts))
    return pd.DataFrame(values, **frame), pd.DataFrame(flows, **frame)


def reference_daily(values, flows):
    v, f = values.to_numpy(dtype=float), flows.to_numpy(dtype=float)
    out = np.full((len(v) - 1, v.shape[1]), np.nan)
    for t in range(1, len(v)):
        for c in range(v.shape[1]):
            if v[t - 1, c] != 0:
                out[t - 1, c] = (v[t, c] - f[t, c]) / v[t - 1, c] - 1
    return pd.DataFrame(out, index=values.index[1:], columns=values.columns)


def reference_monthly(values, flows):
    daily = reference_daily(values, flows)
    months = daily.index.to_period("M")
    rows = {}
    for month in months.unique():
        part = daily[months == month]
        rows[month.to_timestamp(how="end").normalize()] = {
            c: (np.prod(1 + part[c].dropna()) - 1) if part[c].notna().any() else np.nan for c in daily.columns
        }
    return pd.DataFrame.from_dict(rows, orient="index")


# ---- data ----------------------------------------------------------------------------------------

def master_wide():
    if "master" not in _cache:
        prices = pd.read_csv("prices.csv", parse_dates=["date"])
        _cache["master"] = prices.pivot(index="date", columns="ticker", values="close").loc[FIRST:LAST]
    return _cache["master"].copy()


def real_inputs():
    return pd.read_csv(FEED), pd.read_csv("corporate_actions.csv")


def reference_real():
    if "reference" not in _cache:
        _cache["reference"] = reference_repair(*real_inputs())
    return _cache["reference"]


def real_values(accounts):
    key = ("values", tuple(accounts))
    if key not in _cache:
        _cache[key] = reference_values(pd.read_csv("transactions.csv"), master_wide(), accounts)
    values, flows = _cache[key]
    return values.copy(), flows.copy()


def label(value):
    return str(value.date()) if isinstance(value, pd.Timestamp) else repr(value)


def as_frame(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    return value


def pair(value, what):
    if not (isinstance(value, tuple) and len(value) == 2):
        raise CheckFailed(f"`{what}` should return two DataFrames, as `return first, second`; it returned {short(value)}.")
    return as_frame(value[0], f"{what}[0]"), as_frame(value[1], f"{what}[1]")


def same_frame(actual, expected, what, tol=1e-9, rel=1e-9):
    """Compare two frames by value, naming the first thing that differs."""
    actual = as_frame(actual, what)
    if actual.shape != expected.shape:
        raise CheckFailed(f"`{what}` has {actual.shape[0]} rows and {actual.shape[1]} columns; it should have "
                          f"{expected.shape[0]} rows and {expected.shape[1]} columns.")
    if list(actual.columns) != list(expected.columns):
        raise CheckFailed(f"The columns of `{what}` should be {short(list(expected.columns))}; they are {short(list(actual.columns))}.")
    if not actual.index.equals(expected.index):
        for position, (got, want) in enumerate(zip(actual.index, expected.index)):
            if got != want:
                raise CheckFailed(f"Row {position} of `{what}` is labelled {label(got)}; it should be labelled {label(want)}.")
    try:
        got = actual.to_numpy(dtype=float)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should hold numbers, but some of its values are not numeric.") from None
    want = expected.to_numpy(dtype=float)
    nan_differs = np.isnan(got) != np.isnan(want)
    if nan_differs.any():
        row, column = np.argwhere(nan_differs)[0]
        where = f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]}"
        if np.isnan(want[row, column]):
            raise CheckFailed(f"{where} should be missing (NaN), but it is {float(got[row, column])!r}.")
        raise CheckFailed(f"{where} should be {float(want[row, column])!r}, but it is missing (NaN).")
    wrong = ~np.isclose(got, want, rtol=rel, atol=tol, equal_nan=True)
    if wrong.any():
        row, column = np.argwhere(wrong)[0]
        raise CheckFailed(f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]} should be "
                          f"{float(want[row, column])!r}, but it is {float(got[row, column])!r}.")


def player_repair(s, feed=None, actions=None, what="repair_prices(feed, actions)"):
    real = feed is None
    if real and "repair" in _cache:
        return _cache["repair"]
    if real:
        feed, actions = real_inputs()
    repaired, audit = pair(s.call("repair_prices", feed, actions), what)
    if list(audit.columns) != AUDIT_COLUMNS:
        raise CheckFailed(f"The audit trail should have exactly the columns {AUDIT_COLUMNS}, in that order; it has {list(audit.columns)}.")
    if real:
        _cache["repair"] = (repaired, audit)
    return repaired, audit


def expected_audit(reference, causes, feed):
    feed = feed.assign(date=pd.to_datetime(feed["date"]))
    delivered = feed.pivot(index="date", columns="ticker", values="close").reindex(reference.index)
    rows = []
    for day in reference.index:
        for ticker in reference.columns:
            cause = causes.loc[day, ticker]
            if cause is not None:
                rows.append((day, ticker, delivered.loc[day, ticker], reference.loc[day, ticker], cause))
    return pd.DataFrame(rows, columns=AUDIT_COLUMNS)


def check_audit(audit, expected, what):
    if len(audit) != len(expected):
        found = audit["cause"].value_counts().to_dict() if "cause" in audit else {}
        raise CheckFailed(f"`{what}` has {len(audit)} rows, {found}; it should have {len(expected)}, "
                          f"{expected['cause'].value_counts().to_dict()}.")
    if not audit.index.equals(pd.RangeIndex(len(audit))):
        raise CheckFailed(f"`{what}` should have a fresh index, 0, 1, 2, ...")
    if not pd.api.types.is_datetime64_any_dtype(audit["date"]):
        raise CheckFailed(f"The `date` column of `{what}` should hold dates, not {audit['date'].dtype}.")
    for i, (got, want) in enumerate(zip(audit.itertuples(index=False), expected.itertuples(index=False))):
        where = f"row {i} of `{what}`"
        if (got.date, got.ticker) != (want.date, want.ticker):
            raise CheckFailed(f"{where} is {label(got.date)} {got.ticker}; it should be {label(want.date)} {want.ticker} "
                              "(every estimated or changed close, sorted by date and then ticker).")
        if got.cause != want.cause:
            raise CheckFailed(f"The cause on {where} ({label(got.date)} {got.ticker}) is {got.cause!r}; it should be {want.cause!r}.")
        if np.isnan(want.feed_close) != pd.isna(got.feed_close) or (
            not np.isnan(want.feed_close) and abs(got.feed_close - want.feed_close) > 1e-9
        ):
            raise CheckFailed(f"`feed_close` on {where} ({label(got.date)} {got.ticker}) should be the close as "
                              f"delivered, {want.feed_close!r}; it is {got.feed_close!r}.")
        if not abs(got.repaired_close - want.repaired_close) <= 1e-6:
            raise CheckFailed(f"`repaired_close` on {where} ({label(got.date)} {got.ticker}) should be "
                              f"{want.repaired_close!r}; it is {got.repaired_close!r}.")


SPEC_ORDER = (
    "Apply the rules in the brief's order: splits first, then the fat-finger test on the split-adjusted "
    "closes against the nearest delivered close on each side, then stale runs of four or more identical "
    "delivered closes. Only then estimate what is unknown."
)


# ---- repair_prices --------------------------------------------------------------------------------

@check(
    "repair_prices: every business day and ticker, with splits and fat fingers restored to the master's closes",
    concept="ds.outlier_rules",
    feedback="The repaired history has a row for every Monday to Friday from the feed's first date to its "
    "last, a column per ticker in alphabetical order and no gaps. A split is undone by dividing every "
    "earlier close by its ratio; a fat finger is restored by the power of ten it is out by. Both are "
    "exact: done right, they agree with the master to the cent. " + SPEC_ORDER,
)
def repair_known(s):
    repaired, _ = player_repair(s)
    reference, causes = reference_real()
    expect.true(isinstance(repaired.index, pd.DatetimeIndex),
                f"`repaired` should be indexed by date (a DatetimeIndex), not {type(repaired.index).__name__}.")
    same_shape = repaired.shape == reference.shape and repaired.index.equals(reference.index)
    expect.true(same_shape, f"`repaired` has {repaired.shape[0]} dates and {repaired.shape[1]} tickers; it should have "
                f"{reference.shape[0]} business days ({FIRST} to {LAST}) and the feed's {reference.shape[1]} tickers.")
    expect.equal(list(repaired.columns), list(reference.columns), what="the columns of repaired")
    missing = int(repaired.isna().sum().sum())
    expect.true(missing == 0, f"`repaired` still has {missing} missing closes. Every unknown close is estimated.")
    master = master_wide()
    for cause in ["unadjusted split", "fat finger"]:
        for day, ticker in causes.stack().loc[lambda c: c == cause].index:
            got = repaired.loc[day, ticker]
            expect.close(got, master.loc[day, ticker], tol=0.005,
                         what=f'repaired.loc["{label(day)}", "{ticker}"] ({cause})')


@check(
    "repair_prices: unknown closes are estimated on a straight line between known ones, and nothing else moves",
    concept="ds.imputation",
    feedback="A close that is unknown (no row, an empty close, or a repeat in a stale run) is estimated from "
    "the nearest known closes either side, in proportion to the business days between them; at the start "
    "or end of a series it takes the nearest known close. The first close of a stale run is genuine and "
    "stays; a run of three identical closes is not stale at all. Every close that is not repaired must be "
    "exactly what the vendor sent.",
)
def repair_estimates(s):
    repaired, _ = player_repair(s)
    reference, causes = reference_real()
    expect.true(repaired.shape == reference.shape, "`repaired` has the wrong shape; see the check above.")
    same_frame(repaired[reference.columns], reference, "repaired", tol=1e-6, rel=0)
    expect.close(repaired.loc["2026-06-26", "HVU"], 336.743333, tol=1e-5, what='repaired.loc["2026-06-26", "HVU"] (stale)')
    expect.close(repaired.loc["2025-11-21", "PNF"], 34.345, tol=1e-6, what='repaired.loc["2025-11-21", "PNF"] (no row)')


@check(
    "repair_prices: the audit trail lists every repaired close with what arrived, what replaced it and why",
    concept="se.reproducibility",
    feedback="One row for every close that was estimated or changed, and only those: `feed_close` exactly as "
    "delivered (NaN where nothing came), `repaired_close` exactly as in `repaired`, and the first cause that "
    "applies, in part 1's words. Sorted by date and ticker, with a fresh index. Put each `feed_close` back "
    "and you must have the vendor's feed again; run the repair twice and you must get the same trail; and "
    "the feed itself, the evidence, is never written into.",
)
def audit_trail(s):
    repaired, audit = player_repair(s)
    reference, causes = reference_real()
    feed, actions = real_inputs()
    check_audit(audit, expected_audit(reference, causes, feed), "audit")
    counts = {key: int(value) for key, value in audit["cause"].value_counts().items()}
    expect.equal(counts, CAUSE_COUNTS, what="the causes in the audit trail")
    for row in audit.itertuples(index=False):
        expect.close(repaired.loc[row.date, row.ticker], row.repaired_close, tol=1e-9,
                     what=f"repaired_close for {row.ticker} on {label(row.date)}, against repaired")
    before = (feed.copy(), actions.copy())
    try:
        again = s.fn("repair_prices")(feed, actions)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`repair_prices(feed, actions)` raised {type(error).__name__}: {error}") from None
    expect.true(feed.equals(before[0]) and list(feed.columns) == list(before[0].columns) and actions.equals(before[1]),
                "`repair_prices` changed the feed or the calendar it was given. They are the evidence the audit "
                "trail is checked against: build new frames instead.")
    expect.true(isinstance(again, tuple) and len(again) == 2 and isinstance(again[1], pd.DataFrame) and again[1].equals(audit),
                "Running `repair_prices` twice on the same feed gave two different audit trails.")


# ---- valuation -------------------------------------------------------------------------------------

@check(
    "valuation: each account's daily value and flows, counting everything booked before the first price date",
    concept="ds.pandas_index",
    feedback="An account's value at a close is everything it has ever booked: cash is the running total of "
    "every amount up to that date, and each holding is purchases less sales up to that date, priced at "
    "that close. Most accounts opened long before the first date of `prices`, so the running totals must "
    "start from their first transaction and only then be read off at the price dates (a forward fill onto "
    "those dates does it). `flows` holds only deposits and withdrawals, on the day they happen. The "
    "transactions and prices you are given are shared: never write into them.",
)
def valuation_real(s):
    accounts = ["ACC0026", "ACC0016", "ACC0071"]
    transactions, prices = pd.read_csv("transactions.csv"), master_wide()
    before = (transactions.copy(), prices.copy())
    try:
        result = s.fn("valuation")(transactions, prices, accounts)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`valuation(transactions, prices, accounts)` raised {type(error).__name__}: {error}") from None
    values, flows = pair(result, 'valuation(transactions, prices, ["ACC0026", "ACC0016", "ACC0071"])')
    expect.true(transactions.equals(before[0]) and list(transactions.columns) == list(before[0].columns)
                and prices.equals(before[1]), "`valuation` changed the transactions or the prices it was given.")
    want_values, want_flows = real_values(accounts)
    same_frame(values, want_values, "values", tol=1e-6)
    same_frame(flows, want_flows, "flows", tol=1e-9)


# ---- the reporting system's return code ------------------------------------------------------------

@check(
    "daily_returns: flows are netted out on the day they happen, and a day after an empty account is not measured",
    concept="se.debugging",
    feedback="Reproduce each symptom on a case small enough to work by hand: one account, three days, one "
    "withdrawal. The return on the day of a flow compares that day's value, less the flow, with the "
    "previous close's value; subtract the flow on any other day and the account seems to fall on the day "
    "the money leaves and to recover the next. An account that has not opened is worth zero, and dividing "
    "by zero gives `inf` without complaint: the brief says such a day is not measured, so its return is "
    "NaN, which compounding then leaves out.",
)
def daily_flows(s):
    dates = pd.bdate_range("2026-03-02", periods=4)
    values = pd.DataFrame({"A": [1000.0, 1050.0, 750.0, 780.0], "B": [500.0, 505.0, 1510.05, 1500.0]}, index=dates)
    flows = pd.DataFrame({"A": [0.0, 0.0, -300.0, 0.0], "B": [0.0, 0.0, 1000.0, 0.0]}, index=dates)
    expected = pd.DataFrame({"A": [0.05, 0.0, 0.04], "B": [0.01, 0.01, 1500.0 / 1510.05 - 1]}, index=dates[1:])
    same_frame(s.call("daily_returns", values, flows), expected, "daily_returns(values, flows)")
    accounts = ["ACC0026"]
    values, flows = real_values(accounts)
    daily = as_frame(s.call("daily_returns", values, flows), "daily_returns(values, flows)")
    for day, want in [("2025-12-16", -0.0071937), ("2025-12-17", 0.0007669)]:
        expect.close(daily.loc[day, "ACC0026"], want, tol=5e-7, what=f'daily_returns(values, flows).loc["{day}", "ACC0026"]')
    values, flows = real_values(["ACC0071"])
    daily = as_frame(s.call("daily_returns", values, flows), "daily_returns(values, flows)")
    got = daily.loc["2026-03-31", "ACC0071"]
    expect.true(np.isnan(got), f'`daily_returns(values, flows).loc["2026-03-31", "ACC0071"]` should be NaN: the '
                f"previous close's value was zero. It is {got!r}.")
    measured = daily["ACC0071"].replace([np.inf, -np.inf], np.nan).notna().sum()
    expect.equal(int(measured), 153, what="the number of measured days for ACC0071, which opened on 31 March")


@check(
    "monthly_returns: each month's daily returns compound, and the months compound to the period's return",
    category="numerical",
    concept="ds.pandas_resample",
    feedback="Returns compound; they do not add. A month's return is the product of one plus each daily "
    "return, less one, and twelve monthly figures compounded must give the same period return as the daily "
    "ones. A month in which an account had no value at any earlier close has no measured day: its return "
    "is missing (NaN), not 0.0. `resample(\"ME\")` labels each month by its last calendar day.",
)
def monthly_compound(s):
    accounts = ["ACC0015", "ACC0026", "ACC0071"]
    values, flows = real_values(accounts)
    monthly = as_frame(s.call("monthly_returns", values, flows), "monthly_returns(values, flows)")
    same_frame(monthly, reference_monthly(values, flows), "monthly_returns(values, flows)", tol=1e-12)
    expect.close((1 + monthly["ACC0015"]).prod() - 1, 0.1935594, tol=5e-7,
                 what='(1 + monthly_returns(values, flows)["ACC0015"]).prod() - 1')


@check(
    "Returns priced from your repaired feed agree with returns priced from the master within a basis point",
    category="numerical",
    concept="ds.imputation",
    feedback="This is the test the repair exists to pass: every account valued with your repaired closes for "
    "the vendor's twelve shares (and the master's for the rest) must have a period time-weighted return "
    "within 0.0001 of the same account valued entirely from the master. A split left unadjusted moves "
    "returns by hundreds of basis points; a keying error left in place moves any account with a deposit "
    "or withdrawal on the day of the bad price.",
)
def proof_against_master(s):
    repaired, _ = player_repair(s)
    master = master_wide()
    expect.true(repaired.index.equals(master.index), "`repaired` must cover every business day of the period; see the first check.")
    blended = master.copy()
    blended[repaired.columns] = repaired.to_numpy()
    if "proof" not in _cache:
        accounts = pd.read_csv("accounts.csv")["account_id"].tolist()
        values, flows = reference_values(pd.read_csv("transactions.csv"), master, accounts)
        _cache["proof"] = (accounts, (1 + reference_daily(values, flows)).prod() - 1)
    accounts, truth = _cache["proof"]
    tx = pd.read_csv("transactions.csv")
    values, flows = reference_values(tx, blended, accounts)
    yours = (1 + reference_daily(values, flows)).prod() - 1
    gap = (yours - truth).abs()
    worst = gap.idxmax()
    expect.true(gap.max() < 1e-4, f"Priced from your repaired feed, {worst}'s return for the period is "
                f"{yours[worst]:.6f}; priced from the master it is {truth[worst]:.6f}, a gap of "
                f"{gap.max() * 10_000:.1f} basis points.")


# ---- hidden cases -----------------------------------------------------------------------------------

@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.outlier_rules",
    feedback="A hidden feed, for shares the master has never heard of, tests each rule at its edges. A "
    "genuine fall of 38% that stays fallen is not a fat finger and must not be touched. A close keyed a "
    "hundred times too large, and one a tenth of its value, are restored; a suspicious close on the last "
    "day has nothing after it to confirm it and is left as delivered. A three-for-one split, a split for "
    "a share that is not in the feed, a run of three identical closes (genuine) and a run of five "
    "(stale), a missing first close and two missing days in a row. Rows arrive in no order, dates as text.",
)
def repair_hidden(s):
    days = pd.bdate_range("2026-03-02", "2026-03-20")
    closes = {
        "ZAA": [100.0, 101.0, 99.5, 100.2, 101.0, 100.5, 101.2, 100.6, 62.0, 61.5, 63.0, 62.4, 62.9, 63.3, 62.8],
        "ZBB": [45.0, 45.2, 45.3, 4510.0, 45.1, 45.0, 45.2, 45.4, 45.6, 4.54, 45.5, 45.3, 45.2, 45.1, 454.0],
        "ZCC": [None, 12.0, 12.2, 12.1, 12.4, None, np.nan, 12.6, 12.5, 12.7, 12.9, 12.8, 12.7, 12.9, None],
        "ZDD": [90.0, 91.5, 90.9, 92.4, 93.0, 93.6, 31.4, 31.6, 31.5, 31.8, 32.0, 31.9, 32.1, 32.4, 32.2],
        "ZEE": [20.1, 20.0, 20.0, 20.0, 20.3, 20.4, 20.6, 20.9, 21.5, 21.5, 21.5, 21.5, 21.5, 22.5, 22.3],
    }
    rows = [(day.strftime("%Y-%m-%d"), ticker, close, 1000)
            for ticker, values in closes.items() for day, close in zip(days, values) if close is not None]
    feed = pd.DataFrame(rows, columns=["date", "ticker", "close", "volume"]).sample(frac=1.0, random_state=11)
    feed = feed.reset_index(drop=True)
    actions = pd.DataFrame({"ticker": ["ZDD", "NGB"], "effective_date": ["2026-03-10", "2026-05-18"],
                            "ratio": [3.0, 2.0], "description": ["3-for-1 share split", "2-for-1 share split"]})
    repaired, audit = player_repair(s, feed, actions, "repair_prices(feed, actions)")
    reference, causes = reference_repair(feed, actions)
    same_frame(repaired, reference, "repaired", tol=1e-6, rel=0)
    check_audit(audit, expected_audit(reference, causes, feed), "audit")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden book tests `valuation` at its edges: an account with no transactions at all (worth "
    "0.0 every day), an account that bought before the first price date and sold out during the period, "
    "dividends and fees that move cash but are not flows, a deposit on the first price date (in the value "
    "and in the flows), a transaction after the last date (not yet), an account that is not asked for, "
    "and accounts requested in an order that is not alphabetical: columns follow the order given.",
)
def valuation_hidden(s):
    prices = pd.DataFrame({"AAA": [100.0, 101.0, 102.0, 103.0, 104.0], "BBB": [50.0, 51.0, 52.0, 51.0, 50.0]},
                          index=pd.bdate_range("2026-03-02", periods=5, name="date"))
    transactions = pd.DataFrame(
        [
            ("T1", "ACC1", "2026-02-20", "DEPOSIT", None, None, None, 10000.0, "USD"),
            ("T2", "ACC1", "2026-02-23", "BUY", "AAA", 50.0, 98.0, -4900.0, "USD"),
            ("T3", "ACC2", "2026-03-02", "DEPOSIT", None, None, None, 3000.0, "USD"),
            ("T4", "ACC2", "2026-03-02", "BUY", "BBB", 10.0, 50.0, -500.0, "USD"),
            ("T5", "ACC1", "2026-03-03", "DIVIDEND", "AAA", 50.0, 0.5, 25.0, "USD"),
            ("T6", "ACC1", "2026-03-04", "SELL", "AAA", 50.0, 102.0, 5100.0, "USD"),
            ("T7", "ACC2", "2026-03-04", "BUY", "BBB", 5.0, 52.0, -260.0, "USD"),
            ("T8", "ACC1", "2026-03-05", "FEE", None, None, None, -10.0, "USD"),
            ("T9", "ACC9", "2026-03-05", "DEPOSIT", None, None, None, 7000.0, "USD"),
            ("T10", "ACC1", "2026-03-06", "WITHDRAWAL", None, None, None, -2000.0, "USD"),
            ("T11", "ACC2", "2026-03-09", "DEPOSIT", None, None, None, 900.0, "USD"),
        ],
        columns=["transaction_id", "account_id", "date", "type", "ticker", "quantity", "price", "amount", "currency"],
    )
    accounts = ["ACC2", "ACC3", "ACC1"]
    values, flows = pair(s.call("valuation", transactions, prices, accounts), "valuation(...)")
    want_values, want_flows = reference_values(transactions, prices, accounts)
    same_frame(values, want_values, "values", tol=1e-9)
    same_frame(flows, want_flows, "flows", tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_resample",
    feedback="A hidden case tests the return code at its edges: a flow on the very first date (there is no "
    "return for that date, so it is not counted), an account that is empty for its first days and then "
    "opens, a month with a single measured day, and a month in which one account has no measured day at "
    "all. Neither function may change the frames it is given.",
)
def returns_hidden(s):
    dates = pd.to_datetime(["2026-04-28", "2026-04-29", "2026-04-30", "2026-05-01", "2026-05-04", "2026-05-29", "2026-06-01"])
    values = pd.DataFrame({"OLD": [800.0, 820.0, 790.0, 640.0, 650.0, 700.0, 690.0],
                           "NEW": [0.0, 0.0, 0.0, 0.0, 0.0, 500.0, 520.0]}, index=dates)
    flows = pd.DataFrame({"OLD": [800.0, 0.0, 0.0, -150.0, 0.0, 0.0, 0.0],
                          "NEW": [0.0, 0.0, 0.0, 0.0, 0.0, 500.0, 0.0]}, index=dates)
    before = (values.copy(), flows.copy())
    daily = as_frame(s.fn("daily_returns")(values, flows), "daily_returns(values, flows)")
    monthly = as_frame(s.fn("monthly_returns")(values, flows), "monthly_returns(values, flows)")
    expect.true(values.equals(before[0]) and flows.equals(before[1]), "The return code changed the frames it was given.")
    same_frame(daily, reference_daily(values, flows), "daily_returns(values, flows)")
    same_frame(monthly, reference_monthly(values, flows), "monthly_returns(values, flows)")
