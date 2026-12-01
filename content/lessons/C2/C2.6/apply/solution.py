import pandas as pd

YIELDS = ["earnings_yield", "normalised_earnings_yield"]
MULTIPLES = ["pe", "normalised_pe"]


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def normalised_multiples(income, balance, close, fiscal_year=2025, years=5):
    """Trailing and normalised P/E and earnings yield for every ticker in `close`."""
    tickers = pd.Index(sorted(close.index), name="ticker")
    year = income[income["fiscal_year"] == fiscal_year].set_index("ticker").reindex(tickers)
    shares = balance[balance["fiscal_year"] == fiscal_year].set_index("ticker")["shares_year_end_m"]
    market_cap = close.reindex(tickers).astype(float) * shares.reindex(tickers)

    window = income[income["fiscal_year"].between(fiscal_year - years + 1, fiscal_year)]
    by_ticker = window.groupby("ticker")["net_income_m"].agg(["mean", "count"])
    normalised = by_ticker["mean"].where(by_ticker["count"] == years).reindex(tickers)

    earnings = year["net_income_m"]
    table = pd.DataFrame(
        {
            "pe": ratio(market_cap, earnings),
            "earnings_yield": ratio(earnings, market_cap),
            "normalised_pe": ratio(market_cap, normalised),
            "normalised_earnings_yield": ratio(normalised, market_cap),
        },
        index=tickers,
    )
    return table.astype(float)


def cheapest_first(table, column):
    """Tickers from cheapest to dearest on `column`: high yields or low P/Es first, undefined last."""
    if column not in YIELDS + MULTIPLES:
        raise ValueError(f"cannot rank on {column!r}: use one of {YIELDS + MULTIPLES}")
    frame = pd.DataFrame({"value": table[column].to_numpy(dtype=float), "ticker": list(table.index)})
    ordered = frame.sort_values(["value", "ticker"], ascending=[column in MULTIPLES, True], na_position="last")
    return list(ordered["ticker"])


income = pd.read_csv("income_statement.csv")
balance = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
close = prices.sort_values("date").groupby("ticker")["close"].last()

materials = securities.loc[securities["sector"] == "Materials", "ticker"]
table = normalised_multiples(income, balance, close[close.index.isin(materials)])
print(table.round(3))
print("Trailing:  ", cheapest_first(table, "earnings_yield"))
print("Normalised:", cheapest_first(table, "normalised_earnings_yield"))
