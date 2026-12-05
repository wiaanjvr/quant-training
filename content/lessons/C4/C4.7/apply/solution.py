import pandas as pd

ERP = 0.05


def _closes(prices, securities, fx_rates):
    """Local closes, and the same closes in US dollars, one column per ticker."""
    local = prices.pivot(index="date", columns="ticker", values="close").sort_index()
    rates = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    currency = securities.set_index("ticker")["currency"].reindex(local.columns)
    usd = local * rates.reindex(local.index)[currency].to_numpy()
    return local, usd


def constant_currency_returns(prices, securities, fx_rates, fundamentals):
    """The index's weights at the previous close applied to each share's local-currency return."""
    local, usd = _closes(prices, securities, fx_rates)
    shares = fundamentals[fundamentals["fiscal_year"] == 2025].set_index("ticker")["shares_m"].reindex(local.columns)
    value = usd * shares.to_numpy()
    weights = value.div(value.sum(axis=1), axis=0).shift(1)
    return (weights * local.pct_change()).sum(axis=1, min_count=1).iloc[1:]


def slope(y, x):
    """OLS slope of y on x, with an intercept, on the dates both have."""
    pair = pd.concat([y, x], axis=1).dropna()
    yv, xv = pair.iloc[:, 0].to_numpy(float), pair.iloc[:, 1].to_numpy(float)
    xc = xv - xv.mean()
    return float(xc @ (yv - yv.mean()) / (xc @ xc))


def beta_table(prices, securities, fx_rates, fundamentals, index_levels, risk_free):
    """The vendor's beta beside the firm's two betas, and the CAPM required return for a dollar investor."""
    local, usd = _closes(prices, securities, fx_rates)
    cc = constant_currency_returns(prices, securities, fx_rates, fundamentals)
    market_excess = index_levels.pct_change() - risk_free
    usd_excess = usd.pct_change().sub(risk_free, axis=0)
    local_returns = local.pct_change()
    info = securities.set_index("ticker")
    rows = []
    for ticker in sorted(local.columns):
        rows.append({
            "ticker": ticker,
            "currency": info.loc[ticker, "currency"],
            "vendor_beta": info.loc[ticker, "beta"],
            "beta_usd": slope(usd_excess[ticker], market_excess),
            "beta_cc": slope(local_returns[ticker], cc),
        })
    table = pd.DataFrame(rows).set_index("ticker")
    table["required_return"] = 252 * risk_free.sort_index().iloc[-1] + ERP * table["beta_usd"]
    return table


prices = pd.read_csv("prices.csv", parse_dates=["date"])
securities = pd.read_csv("securities.csv")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
fundamentals = pd.read_csv("fundamentals.csv")
index_levels = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
risk_free = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

table = beta_table(prices, securities, fx_rates, fundamentals, index_levels, risk_free)
for column in ["beta_usd", "beta_cc"]:
    gap = (table[column] - table["vendor_beta"]).abs().mean()
    print(f"mean absolute gap to the vendor, {column}: {gap:.3f}")
print(table.groupby("currency")[["vendor_beta", "beta_usd", "beta_cc"]].mean().round(3))
print(f"required returns from {table['required_return'].min():.4f} to {table['required_return'].max():.4f}")
