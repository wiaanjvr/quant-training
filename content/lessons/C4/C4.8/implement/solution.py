import pandas as pd

from screening import load, month_ends


def monthly_returns(closes):
    """USD returns for each month, dated by its month end; a company that stops trading earns its delisting return."""
    ends = month_ends(closes)
    rows = {}
    for start, end in zip(ends[:-1], ends[1:]):
        window = closes[(closes.index >= start) & (closes.index <= end)]
        last_close = window.ffill().iloc[-1]
        rows[end] = last_close / closes.loc[start] - 1
    return pd.DataFrame(rows).T.rename_axis("date")


def latest_quarters(filings, date):
    """Each company's latest known quarter on `date`, in the version in force on that date."""
    known = filings[filings["published_on"] <= date]
    versions = known.sort_values(["published_on", "filing_id"]).drop_duplicates(["company_id", "period_end"], keep="last")
    return versions.sort_values("period_end").drop_duplicates("company_id", keep="last").set_index("company_id")


def market_cap(closes, filings):
    """Market capitalisation in USD millions at each month end: the close times the latest known share count."""
    rows = {}
    for date in month_ends(closes):
        shares = latest_quarters(filings, date)["shares_m"]
        price = closes.loc[date].dropna()
        rows[date] = price * shares.reindex(price.index)
    return pd.DataFrame(rows).T.reindex(columns=closes.columns).rename_axis("date")


def book_to_market(closes, filings, companies, fx):
    """Book equity over market value at each month end, both in USD; undefined unless book equity is positive."""
    caps = market_cap(closes, filings)
    currency = companies["reporting_currency"].reindex(caps.columns)
    rows = {}
    for date in caps.index:
        equity = latest_quarters(filings, date)["total_equity_m"].reindex(caps.columns)
        book = equity * fx.loc[date].reindex(currency).to_numpy()
        rows[date] = (book / caps.loc[date]).where(equity > 0)
    return pd.DataFrame(rows).T.rename_axis("date")


companies, filings, closes, fx = load()
caps = market_cap(closes, filings)
bm = book_to_market(closes, filings, companies, fx)
day = pd.Timestamp("2024-10-31")
print(f"{day.date()}: {bm.loc[day].notna().sum()} companies with a book-to-market; "
      f"Radstock Gas's market cap USD {caps.loc[day, 3]:,.1f} million")
