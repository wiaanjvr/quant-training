import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
_RATE = {(r.date, r.currency): r.usd_per_unit for r in FX.itertuples()}
TARGETS = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
FUNDS = NAV[list(TARGETS.index)]


def rate(date, currency):
    return 1.0 if currency == "USD" else _RATE[(date, currency)]


def reference_base(nav, base):
    """Day by day from dictionaries: (NAV today / yesterday) x (base price of a dollar today / yesterday) - 1."""
    rows = []
    dates = list(nav.index)
    for d0, d1 in zip(dates[:-1], dates[1:]):
        fx_factor = rate(d0, base) / rate(d1, base)          # (1 / rate_today) / (1 / rate_yesterday)
        rows.append([(nav.at[d1, c] / nav.at[d0, c]) * fx_factor - 1 for c in nav.columns])
    return pd.DataFrame(rows, index=dates[1:], columns=nav.columns)


def reference_year():
    year = reference_base(FUNDS, "EUR").loc["2025-10-31":"2026-10-30"]
    ends = set(year.index.to_series().groupby([year.index.year, year.index.month]).max())
    w, growth, contrib = TARGETS.to_numpy(dtype=float), 1.0, np.zeros(3)
    for d, r in zip(year.index, year.to_numpy()):
        r_p = w @ r
        contrib += growth * w * r
        growth *= 1 + r_p
        w = TARGETS.to_numpy(dtype=float) if d in ends else w * (1 + r) / (1 + r_p)
    return growth - 1, pd.Series(contrib, index=TARGETS.index)


def _ref_simulate(returns, targets, rebalance_dates):
    resets = set(pd.to_datetime(list(rebalance_dates)))
    target = targets.reindex(returns.columns).to_numpy(dtype=float)
    w, growth, daily, contrib = target.copy(), 1.0, [], np.zeros(len(target))
    for d, r in zip(returns.index, returns.to_numpy(dtype=float)):
        r_p = float(w @ r)
        daily.append(r_p)
        contrib += growth * w * r
        growth *= 1 + r_p
        w = target.copy() if d in resets else w * (1 + r) / (1 + r_p)
    return pd.Series(daily, index=returns.index, name="portfolio"), pd.Series(contrib, index=returns.columns)


def good_portfolio_returns(returns, targets, rebalance_dates):
    return _ref_simulate(returns, targets, rebalance_dates)[0]


def good_contributions(returns, targets, rebalance_dates):
    return _ref_simulate(returns, targets, rebalance_dates)[1]


def good_base_returns(nav, fx_rates, base):
    fx = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    price = 1 / fx[base].reindex(nav.index)
    return ((1 + nav.pct_change()).mul(price / price.shift(1), axis=0) - 1).iloc[1:]


def summed_contributions(returns, targets, rebalance_dates):
    """Faulty: adds up each day's weight times return, ignoring compounding."""
    resets = set(pd.to_datetime(list(rebalance_dates)))
    target = targets.reindex(returns.columns).to_numpy(dtype=float)
    w, total = target.copy(), np.zeros(len(target))
    for d, r in zip(returns.index, returns.to_numpy(dtype=float)):
        r_p = float(w @ r)
        total += w * r
        w = target.copy() if d in resets else w * (1 + r) / (1 + r_p)
    return pd.Series(total, index=returns.columns)


def inverted_base_returns(nav, fx_rates, base):
    """Faulty: multiplies by the change in usd_per_unit itself, the rate the wrong way up."""
    fx = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit")
    fx["USD"] = 1.0
    quoted = fx[base].reindex(nav.index)
    return ((1 + nav.pct_change()).mul(quoted / quoted.shift(1), axis=0) - 1).iloc[1:]


GOOD = {"base_returns": good_base_returns, "portfolio_returns": good_portfolio_returns, "contributions": good_contributions}


def converted(s, base):
    got = s.call("base_returns", FUNDS, FX, base)
    label = f"base_returns(nav, fx_rates, \"{base}\")"
    expect.true(isinstance(got, pd.DataFrame), f"`{label}` should return a DataFrame, but it returned {short(got)}.")
    ref = reference_base(FUNDS, base)
    expect.true(list(got.columns) == list(ref.columns) and len(got) == len(ref) and list(got.index) == list(ref.index),
                f"`{label}` should have the funds as columns and one row per date from the second NAV date "
                f"({len(ref)} rows); it has {len(got)} rows and columns {list(got.columns)}.")
    for c in ref.columns:
        expect.seq_close(got[c].to_numpy(), list(ref[c]), tol=1e-12, what=f"{label}['{c}']")


@check("Euro returns of the three funds", concept="fin.fx_return",
       feedback="usd_per_unit is dollars per euro, so the euro price of a dollar is 1 / usd_per_unit. A euro return "
       "multiplies the fund's dollar growth factor by that price's growth factor over the same day.")
def euros(s):
    converted(s, "EUR")


@check("Sterling and rand work the same way; in dollars nothing is converted", category="edge", concept="fin.fx_return",
       feedback="For any base currency, use that currency's column; for a dollar investor the factor is one and the "
       "returns are the funds' own.")
def other_bases(s):
    converted(s, "GBP")
    converted(s, "ZAR")
    converted(s, "USD")


@check("Month ends", concept="port.weight_drift",
       feedback="Group the dates by year and month and keep the last date in each group, including a final month that "
       "ends before the calendar does.")
def months(s):
    dates = FUNDS.loc["2025-10-31":"2026-10-30"].index
    got = s.call("month_ends", dates)
    ref = sorted(dates.to_series().groupby([dates.year, dates.month]).max())
    expect.true(sorted(pd.to_datetime(list(got))) == ref,
                f"`month_ends(dates)` should give the {len(ref)} month ends from {ref[0].date()} to {ref[-1].date()}; "
                f"it gave {len(list(got))} dates.")


@check("The balanced model for a euro client, last year", concept="port.contribution",
       feedback="Convert to euros, keep the returns dated 2025-10-31 to 2026-10-30, rebalance at each month end, and "
       "add up each fund's gains over the starting value.")
def balanced(s):
    total, parts = reference_year()
    expect.close(s.var("balanced_eur"), total, tol=1e-10, what="balanced_eur")
    got = s.var("balanced_contributions")
    expect.true(isinstance(got, pd.Series), f"`balanced_contributions` should be a Series, but it is {short(got)}.")
    expect.seq_close(got.reindex(parts.index).to_numpy(), list(parts), tol=1e-10, what="balanced_contributions")


@check("Your tests pass on correct code", concept="se.unit_tests",
       feedback="Each test should build a small example and assert what must be true of it. If a test fails on correct "
       "code, it is asserting something false: check the arithmetic in its expected value.")
def tests_pass(s):
    names = s.tests()
    for wanted in ("test_contributions_add_up", "test_flat_fund_earns_the_currency"):
        expect.true(wanted in names, f"There is no `{wanted}`. The brief asks for two tests with these names.")
    failed = [(n, m) for n, ok, m in s.run_tests(GOOD) if not ok]
    expect.true(not failed, f"`{failed[0][0]}` fails on a correct implementation ({failed[0][1]})." if failed else "")


@check("Your tests notice contributions that are summed day by day", concept="se.unit_tests",
       feedback="A test that only checks the sign or the type cannot see this mistake. Compare the sum of the "
       "contributions with the compound return, on data where the two differ.")
def catches_summing(s):
    sound = {n for n, ok, _ in s.run_tests(GOOD) if ok}
    caught = [n for n, ok, _ in s.run_tests({**GOOD, "contributions": summed_contributions}) if n in sound and not ok]
    expect.true(caught, "Your tests all pass when the contributions are daily weight times return, summed. No test notices.")


@check("Your tests notice an exchange rate used the wrong way up", concept="se.unit_tests",
       feedback="Give the flat fund a dollar that moves, and assert the exact euro return: 1 / usd_per_unit today over "
       "1 / usd_per_unit yesterday, less one.")
def catches_inversion(s):
    sound = {n for n, ok, _ in s.run_tests(GOOD) if ok}
    caught = [n for n, ok, _ in s.run_tests({**GOOD, "base_returns": inverted_base_returns}) if n in sound and not ok]
    expect.true(caught, "Your tests all pass when base_returns uses usd_per_unit the wrong way up. No test notices.")


@check("The tables passed in are not changed", category="quality", concept="fin.fx_return",
       feedback="Pivot into new objects; never add a USD column to the fx table you were given.")
def no_mutation(s):
    s.expect_no_mutation("base_returns", FUNDS.copy(), FX.copy(), "EUR")
