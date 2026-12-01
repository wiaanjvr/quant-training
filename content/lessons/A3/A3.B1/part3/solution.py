# The data desk audit, part 3: prove the returns and draw them.

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from numpy.testing import assert_allclose
from pandas.testing import assert_frame_equal
from scipy import optimize

# ---- Part 2: reference solution (what part 3 builds on) ------------------------------------------

def valuation(transactions, prices, accounts):
    """Daily value and external flows of each account, in its own currency.

    `prices` is a wide table of closes (business days by ticker). Returns (values, flows), each indexed
    like `prices` with one column per account in the order given.
    """
    accounts = list(accounts)
    dates = prices.index
    tx = transactions.assign(date=pd.to_datetime(transactions["date"]))
    tx = tx[tx["account_id"].isin(accounts)].sort_values("date")

    cash = tx.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum", fill_value=0.0)
    cash = cash.reindex(columns=accounts, fill_value=0.0).cumsum()
    cash = cash.reindex(dates, method="ffill").fillna(0.0)

    trades = tx[tx["type"].isin(["BUY", "SELL"])]
    invested = pd.DataFrame(0.0, index=dates, columns=accounts)
    if len(trades):
        signed = trades["quantity"].where(trades["type"] == "BUY", -trades["quantity"])
        held = (
            trades.assign(signed=signed)
            .pivot_table(index="date", columns=["account_id", "ticker"], values="signed", aggfunc="sum", fill_value=0.0)
            .cumsum()
            .reindex(dates, method="ffill")
            .fillna(0.0)
        )
        closes = prices[held.columns.get_level_values("ticker")].to_numpy()
        market = held * closes
        invested = market.T.groupby(level="account_id").sum().T.reindex(columns=accounts, fill_value=0.0)
    values = cash + invested

    moves = tx[tx["type"].isin(["DEPOSIT", "WITHDRAWAL"])]
    flows = moves.pivot_table(index="date", columns="account_id", values="amount", aggfunc="sum")
    flows = flows.reindex(index=dates, columns=accounts).fillna(0.0)
    return values, flows


def daily_returns(values, flows):
    """Daily time-weighted returns: each close's value net of that day's flows, over the previous close's
    value. A day after a close with no value is not measured (NaN)."""
    previous = values.shift(1)
    returns = (values - flows) / previous.where(previous != 0) - 1
    return returns.iloc[1:]


def monthly_returns(values, flows):
    """Monthly time-weighted returns: each calendar month's daily returns, compounded. A month with no
    measured day is NaN."""
    daily = daily_returns(values, flows)
    return (1 + daily).resample("ME").prod(min_count=1) - 1


# ---- Part 3 --------------------------------------------------------------------------------------

def family_totals(values, flows, accounts, clients, fx):
    """Each family's daily value and flows in its base currency: (family_values, family_flows).

    `values` and `flows` hold one column per account, in the account's own currency. Each amount is
    converted at that date's rates (US dollars per unit; a US dollar is 1.0) and summed by family.
    """
    rates = fx.assign(date=pd.to_datetime(fx["date"])).pivot(index="date", columns="currency", values="usd_per_unit")
    rates = rates.reindex(values.index)
    rates["USD"] = 1.0
    book = accounts.set_index("account_id").loc[list(values.columns)]
    base = clients.set_index("client_id").loc[book["client_id"], "base_currency"]
    # dates x accounts: units of base currency per unit of account currency, by broadcasting row-wise
    convert = rates[book["currency"]].to_numpy() / rates[base].to_numpy()
    family = book["client_id"].to_numpy()

    def by_family(frame):
        converted = frame * convert
        return converted.T.groupby(family).sum().T

    return by_family(values), by_family(flows)


def measured_period(values, flows):
    """The part of the period that starts at the first close with value above zero."""
    start = values[values > 0].index[0]
    return values.loc[start:], flows.loc[start:]


def money_weighted_return(values, flows):
    """Money-weighted return for the period (not annualised), from daily values and flows (Series).

    The rate r at which the first value and every later flow, each grown for the fraction of the period
    still to run, add up to the last value.
    """
    values, flows = measured_period(values, flows)
    elapsed = (values.index - values.index[0]).days.to_numpy()
    total = elapsed[-1]
    remaining = (total - elapsed[1:]) / total
    later = flows.iloc[1:].to_numpy()

    def shortfall(rate):
        return values.iloc[0] * (1 + rate) + np.sum(later * (1 + rate) ** remaining) - values.iloc[-1]

    return float(optimize.brentq(shortfall, -0.99, 10.0))


def chart_pack(values, flows, title):
    """Two panels for one family: growth of 100 (time-weighted) above, drawdown in percent below."""
    values, flows = measured_period(values, flows)
    growth = 100 * (1 + daily_returns(values, flows)).cumprod()
    growth = pd.concat([pd.Series([100.0], index=values.index[:1]), growth])
    drawdown = 100 * (growth / growth.cummax() - 1)

    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(9, 6), height_ratios=[2, 1])
    top.plot(growth.index, growth.to_numpy(), color="#4FA89A", label="Growth of 100")
    top.axhline(100, color="#6E7885", linewidth=0.8)
    top.set_title(title)
    top.set_ylabel("Value of 100 invested")
    bottom.fill_between(drawdown.index, drawdown.to_numpy(), 0, color="#C4574E", alpha=0.6)
    bottom.set_ylabel("Drawdown (%)")
    bottom.set_ylim(top=0)
    fig.tight_layout()
    return fig


# ---- Tests: small cases whose answers can be worked out by hand ----------------------------------

def test_mwr_without_flows_is_the_simple_return():
    dates = pd.to_datetime(["2026-01-02", "2026-03-31", "2026-06-30"])
    values = pd.Series([200.0, 190.0, 230.0], index=dates)
    flows = pd.Series(0.0, index=dates)
    assert_allclose(money_weighted_return(values, flows), 0.15, rtol=1e-9)


def test_mwr_weights_a_deposit_by_the_time_it_was_invested():
    # 100 for the whole period and 100 more for its second half grow to 231 at 21%:
    # 100 x 1.21 + 100 x 1.21 ** 0.5 = 231.
    dates = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"])
    values = pd.Series([100.0, 210.0, 231.0], index=dates)
    flows = pd.Series([0.0, 100.0, 0.0], index=dates)
    assert_allclose(money_weighted_return(values, flows), 0.21, rtol=1e-9)


def test_mwr_counts_a_withdrawal_as_money_taken_out():
    # 300 x 1.21 - 110 x 1.21 ** 0.5 = 242: the withdrawal is money the family took back.
    dates = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"])
    values = pd.Series([300.0, 220.0, 242.0], index=dates)
    flows = pd.Series([0.0, -110.0, 0.0], index=dates)
    assert_allclose(money_weighted_return(values, flows), 0.21, rtol=1e-9)


def test_daily_returns_net_out_each_days_flow():
    dates = pd.bdate_range("2026-03-02", periods=3)
    values = pd.DataFrame({"A": [100.0, 210.0, 220.5]}, index=dates)
    flows = pd.DataFrame({"A": [0.0, 100.0, 0.0]}, index=dates)
    expected = pd.DataFrame({"A": [0.10, 0.05]}, index=dates[1:])
    assert_frame_equal(daily_returns(values, flows), expected)


def test_monthly_returns_compound_to_the_period_return():
    dates = pd.to_datetime(["2026-01-29", "2026-01-30", "2026-02-02", "2026-02-03"])
    values = pd.DataFrame({"A": [100.0, 110.0, 99.0, 108.9]}, index=dates)
    flows = pd.DataFrame({"A": 0.0}, index=dates)
    monthly = monthly_returns(values, flows)["A"]
    assert_allclose(monthly.to_numpy(), [0.10, 0.9 * 1.1 - 1], rtol=1e-9)  # February: -10% then +10%
    assert_allclose((1 + monthly).prod() - 1, 108.9 / 100.0 - 1, rtol=1e-9)


if __name__ == "__main__":
    prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    prices = prices.loc["2025-11-17":"2026-10-30"]  # the reporting period
    accounts, clients = pd.read_csv("accounts.csv"), pd.read_csv("clients.csv")
    values, flows = valuation(pd.read_csv("transactions.csv"), prices, accounts["account_id"].tolist())
    family_values, family_flows = family_totals(values, flows, accounts, clients, pd.read_csv("fx_rates.csv"))

    names = clients.set_index("client_id")
    report = pd.DataFrame({
        "family": names.loc[family_values.columns, "name"],
        "currency": names.loc[family_values.columns, "base_currency"],
        "time-weighted": (1 + daily_returns(family_values, family_flows)).prod() - 1,
        "money-weighted": [money_weighted_return(family_values[c], family_flows[c]) for c in family_values],
    })
    print(report.round(4).to_string())

    family = "C040"
    chart_pack(family_values[family], family_flows[family],
               f"{names.loc[family, 'name']}: 17 Nov 2025 to 30 Oct 2026, {names.loc[family, 'base_currency']}")
