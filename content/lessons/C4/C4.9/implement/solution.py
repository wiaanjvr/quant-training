import pandas as pd

from pit import monthly_returns
from screening import load, month_ends


def momentum(month_end_closes):
    """12-1 momentum at each month end: the return from twelve month ends ago to one month end ago."""
    return month_end_closes.shift(1) / month_end_closes.shift(12) - 1


def volatility(returns):
    """The sample standard deviation of each company's last 12 monthly returns, defined only when all 12 exist."""
    return returns.rolling(12, min_periods=12).std()


def known_versions(filings, date):
    """Every quarter known on `date`, each in the version in force that day."""
    known = filings[filings["published_on"] <= date]
    return known.sort_values(["published_on", "filing_id"]).drop_duplicates(["company_id", "period_end"], keep="last")


def profitability(closes, filings):
    """Trailing-twelve-month return on equity at each month end, point in time; NaN unless the latest known quarter
    and the three before it are all known with net income, and equity is positive."""
    rows = {}
    for date in month_ends(closes):
        versions = known_versions(filings, date).sort_values(["company_id", "period_end"])
        last_four = versions.groupby("company_id").tail(4)
        grouped = last_four.groupby("company_id")
        span = (grouped["period_end"].max() - grouped["period_end"].min()).dt.days
        complete = (grouped.size() == 4) & (grouped["net_income_m"].count() == 4) & span.between(270, 276)
        ttm = grouped["net_income_m"].sum().where(complete)
        equity = versions.groupby("company_id").tail(1).set_index("company_id")["total_equity_m"]
        roe = (ttm / equity).where(equity > 0)
        listed = closes.loc[date].dropna().index
        rows[date] = roe.reindex(listed)
    return pd.DataFrame(rows).T.reindex(columns=closes.columns).rename_axis("date")


companies, filings, closes, fx = load()
ends = month_ends(closes)
signals = {"momentum": momentum(closes.loc[ends]), "volatility": volatility(monthly_returns(closes)),
           "profitability": profitability(closes, filings)}
day = pd.Timestamp("2025-10-31")
for name, table in signals.items():
    print(f"{name}: {table.loc[day].notna().sum()} companies on {day.date()}")
