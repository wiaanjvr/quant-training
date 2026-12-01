import pandas as pd


def multiples_table(fundamentals, balance_sheet, securities, prices, fiscal_year, price_date):
    """FY multiples for every company at the closes of `price_date`, indexed by ticker.

    EV is market capitalisation plus borrowings less cash, the same for every company. A multiple whose
    denominator is not positive is NaN, and so is EV/EBITDA for Financials, whose debt is raw material.
    """
    fy = fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker").sort_index()
    cash = balance_sheet[balance_sheet["fiscal_year"] == fiscal_year].set_index("ticker")["cash_m"]
    close = prices[prices["date"] == price_date].set_index("ticker")["close"]
    master = securities.set_index("ticker")

    table = pd.DataFrame(index=fy.index)
    table["sector"] = master["sector"]
    table["currency"] = master["currency"]
    table["market_cap_m"] = close * fy["shares_m"]
    table["enterprise_value_m"] = table["market_cap_m"] + fy["total_debt_m"] - cash
    ebitda_meaningful = (fy["ebitda_m"] > 0) & (table["sector"] != "Financials")
    table["ev_ebitda"] = (table["enterprise_value_m"] / fy["ebitda_m"]).where(ebitda_meaningful)
    table["pe"] = (table["market_cap_m"] / fy["net_income_m"]).where(fy["net_income_m"] > 0)
    table["pb"] = (table["market_cap_m"] / fy["total_equity_m"]).where(fy["total_equity_m"] > 0)
    return table


def peer_summary(table, peers, column):
    """Count, mean and median of `column` over the peers that have a meaningful value."""
    values = table.loc[list(peers), column].dropna()
    return {"count": int(values.size), "mean": float(values.mean()), "median": float(values.median())}


def sector_medians(table):
    """Median EV/EBITDA, P/E and P/B by sector, over the companies with a meaningful value."""
    return table.groupby("sector")[["ev_ebitda", "pe", "pb"]].median().sort_index()


fundamentals = pd.read_csv("fundamentals.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")

table = multiples_table(fundamentals, balance_sheet, securities, prices, 2025, "2026-10-30")
broker = peer_summary(table, ["ASE", "CFA", "FLM", "VRC"], "ev_ebitda")
print(f"Broker's peers: mean {broker['mean']:.2f}x, median {broker['median']:.2f}x; "
      f"Blackwater {table.loc['BKL', 'ev_ebitda']:.2f}x")
print(sector_medians(table).round(2))
