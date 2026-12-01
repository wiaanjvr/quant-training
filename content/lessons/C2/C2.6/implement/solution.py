import pandas as pd


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def multiples(income, balance, securities, close, fiscal_year=2025):
    """The multiples table: one row per security, eight float columns, NaN where a multiple is undefined."""
    tickers = pd.Index(sorted(securities["ticker"]), name="ticker")
    sector = securities.set_index("ticker")["sector"].reindex(tickers)
    inc = income[income["fiscal_year"] == fiscal_year].set_index("ticker").reindex(tickers)
    bal = balance[balance["fiscal_year"] == fiscal_year].set_index("ticker").reindex(tickers)
    price = close.reindex(tickers).astype(float)

    market_cap = price * bal["shares_year_end_m"]
    net_income = inc["net_income_m"]
    equity = bal["total_equity_m"]
    net_debt = bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]
    ev = market_cap + net_debt

    table = pd.DataFrame(
        {
            "market_cap_m": market_cap,
            "pe": ratio(market_cap, net_income),
            "earnings_yield": ratio(net_income, market_cap),
            "pb": ratio(market_cap, equity),
            "roe": ratio(net_income, equity),
            "net_debt_m": net_debt,
            "ev_m": ev,
            "ev_ebitda": ratio(ev, inc["ebitda_m"]).where(sector != "Financials"),
        },
        index=tickers,
    )
    return table.astype(float)


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
close = prices.sort_values("date").groupby("ticker")["close"].last()

table = multiples(income, balance, securities, close)
sectors = securities.set_index("ticker")["sector"]
print(table[sectors.reindex(table.index) == "Materials"].round(3))
