"""The firm's reviewed factor functions: point-in-time returns, market caps and book-to-market (C4.8), the 2x3 sort
(C4.8), and the momentum, volatility and profitability signals (C4.9)."""
import pandas as pd

from screening import month_ends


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


def _weighted(returns, weights, mask):
    """The market-cap-weighted return of the companies in `mask`; NaN for an empty portfolio."""
    total = weights[mask].sum()
    return (returns[mask] * weights[mask]).sum() / total if total > 0 else float("nan")


def six_portfolios(characteristic, caps, returns):
    """Fama-French 2x3 portfolios formed at each month end on size and `characteristic`, each weighted by market cap,
    earned over the following month. Columns SL, SM, SH, BL, BM, BH; one row per month earned. A portfolio with no
    companies is NaN, and so is any factor built from it."""
    ends = caps.index
    rows = {}
    for formation, earned in zip(ends[:-1], ends[1:]):
        weights = caps.loc[formation].dropna()
        signal = characteristic.loc[formation].reindex(weights.index) if formation in characteristic.index else None
        if signal is None or signal.notna().sum() == 0:
            continue
        r = returns.loc[earned].reindex(weights.index)
        small = weights <= weights.median()
        has = signal.notna()
        low, high = signal[has].quantile([0.3, 0.7])
        levels = {"L": has & (signal <= low), "M": has & (signal > low) & (signal < high), "H": has & (signal >= high)}
        rows[earned] = {size + level: _weighted(r, weights, in_size & mask)
                        for size, in_size in (("S", small), ("B", ~small)) for level, mask in levels.items()}
    return pd.DataFrame(rows).T.rename_axis("date")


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
