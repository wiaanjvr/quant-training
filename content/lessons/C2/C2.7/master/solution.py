import numpy as np
import pandas as pd

def latest_known_year(as_of):
    """The latest fiscal year whose accounts are published (on 1 March of the next year) by `as_of`."""
    day = pd.Timestamp(as_of)
    return day.year - 1 if (day.month, day.day) >= (3, 1) else day.year - 2


def known_years(dates):
    """latest_known_year for every date in a Series of Timestamps, vectorised."""
    return pd.Series(np.where(dates.dt.month >= 3, dates.dt.year - 1, dates.dt.year - 2), index=dates.index)


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def profitability(income, balance):
    """Margins and ROIC for every company and year in `income`, indexed by (ticker, fiscal_year)."""
    merged = income.merge(balance, on=["ticker", "fiscal_year"], how="left", suffixes=("", "_balance"))
    merged = merged.set_index(["ticker", "fiscal_year"]).sort_index()
    invested = merged["total_equity_m"] + merged["short_term_debt_m"] + merged["long_term_debt_m"] - merged["cash_m"]
    tax_rate = (merged["tax_expense_m"] / merged["pre_tax_income_m"]).where(merged["pre_tax_income_m"] > 0, 0.0)
    return pd.DataFrame(
        {
            "gross_margin": ratio(merged["gross_profit_m"], merged["revenue_m"]),
            "operating_margin": ratio(merged["operating_profit_m"], merged["revenue_m"]),
            "net_margin": ratio(merged["net_income_m"], merged["revenue_m"]),
            "roic": ratio(merged["operating_profit_m"] * (1 - tax_rate), invested),
        }
    ).astype(float)


def movers(measures, securities, measure, fiscal_year):
    """Each company's change in `measure` against its own history and against its sector's median change."""
    sectors = securities.set_index("ticker")["sector"]
    wide = measures[measure].unstack("fiscal_year").reindex(sectors.index)
    earlier = [year for year in wide.columns if year < fiscal_year]
    latest = wide[fiscal_year] if fiscal_year in wide.columns else pd.Series(np.nan, index=wide.index)
    table = pd.DataFrame({"sector": sectors, "latest": latest, "baseline": wide[earlier].mean(axis=1)})
    table["own_change"] = table["latest"] - table["baseline"]
    table["sector_change"] = table.groupby("sector")["own_change"].transform("median")
    table["relative_change"] = table["own_change"] - table["sector_change"]
    table.index.name = "ticker"
    order = table.assign(size=table["relative_change"].abs(), name=table.index).sort_values(
        ["size", "name"], ascending=[False, True], na_position="last"
    )
    return table.loc[order.index]


def monitor_as_of(income, balance, securities, as_of, measure="operating_margin"):
    """The movers table using only the accounts published by `as_of`."""
    year = latest_known_year(as_of)
    known = income[income["fiscal_year"] <= year]
    table = movers(profitability(known, balance), securities, measure, year)
    table.insert(0, "fiscal_year", year)
    return table


def pe_as_known(income, balance, prices, ticker):
    """Daily P/E of `ticker` on the latest net income and year-end shares known on each date."""
    own = prices[prices["ticker"] == ticker][["date", "close"]].copy()
    own["date"] = pd.to_datetime(own["date"])
    own = own.sort_values("date")
    own["fiscal_year"] = known_years(own["date"])
    earnings = income.loc[income["ticker"] == ticker, ["fiscal_year", "net_income_m"]]
    shares = balance.loc[balance["ticker"] == ticker, ["fiscal_year", "shares_year_end_m"]]
    merged = own.merge(earnings, on="fiscal_year", how="left").merge(shares, on="fiscal_year", how="left")
    pe = ratio(merged["close"] * merged["shares_year_end_m"], merged["net_income_m"])
    return pd.Series(pe.to_numpy(dtype=float), index=pd.DatetimeIndex(merged["date"], name="date"), name="pe")


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
coverage = securities[~securities["sector"].isin(["Financials", "Real Estate", "Utilities"])]

print(monitor_as_of(income, balance, coverage, "2026-02-27").head(3).round(4))
print(monitor_as_of(income, balance, coverage, "2026-03-02").head(3).round(4))
trs = pe_as_known(income, balance, prices, "TRS")
print(trs["2024-02-27":"2024-03-04"].round(2))
