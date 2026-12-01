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


def growth_and_margin(fundamentals, securities, fiscal_year):
    """Sector, profit figures, four-year revenue CAGR and EBITDA margin for every company, by ticker."""
    now = fundamentals[fundamentals["fiscal_year"] == fiscal_year].set_index("ticker")
    then = fundamentals[fundamentals["fiscal_year"] == fiscal_year - 4].set_index("ticker")
    facts = now[["ebitda_m", "net_income_m"]].copy()
    facts["sector"] = securities.set_index("ticker")["sector"]
    facts["growth"] = (now["revenue_m"] / then["revenue_m"]) ** (1 / 4) - 1
    facts["margin"] = now["ebitda_m"] / now["revenue_m"]
    return facts


def defensible_peers(fundamentals, securities, target, fiscal_year, growth_band=0.05, margin_band=0.05):
    """Tickers, alphabetically, that pass the five peer rules for `target`."""
    facts = growth_and_margin(fundamentals, securities, fiscal_year)
    me = facts.loc[target]
    passes = (
        (facts["sector"] == me["sector"])
        & (facts.index != target)
        & (facts["ebitda_m"] > 0)
        & (facts["net_income_m"] > 0)
        & ((facts["growth"] - me["growth"]).abs() <= growth_band)
        & ((facts["margin"] - me["margin"]).abs() <= margin_band)
    )
    return sorted(facts.index[passes])


def implied_prices(table, fundamentals, balance_sheet, target, peers, fiscal_year):
    """Price per share for `target` implied by the peer medians of EV/EBITDA, P/E and P/B."""
    me = fundamentals[(fundamentals["ticker"] == target) & (fundamentals["fiscal_year"] == fiscal_year)].iloc[0]
    cash = balance_sheet[(balance_sheet["ticker"] == target) & (balance_sheet["fiscal_year"] == fiscal_year)]["cash_m"].iloc[0]
    median = {column: table.loc[list(peers), column].median() for column in ["ev_ebitda", "pe", "pb"]}
    net_debt = me["total_debt_m"] - cash
    return {
        "ev_ebitda": float((median["ev_ebitda"] * me["ebitda_m"] - net_debt) / me["shares_m"]),
        "pe": float(median["pe"] * me["net_income_m"] / me["shares_m"]),
        "pb": float(median["pb"] * me["total_equity_m"] / me["shares_m"]),
    }


fundamentals = pd.read_csv("fundamentals.csv")
balance_sheet = pd.read_csv("balance_sheet.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")
table = multiples_table(fundamentals, balance_sheet, securities, prices, 2025, "2026-10-30")

peers = defensible_peers(fundamentals, securities, "BKL", 2025)
print("Peers:", peers)
for multiple, price in implied_prices(table, fundamentals, balance_sheet, "BKL", peers, 2025).items():
    print(f"{multiple:>9}: ZAR {price:.2f} a share against a close of 82.56")
