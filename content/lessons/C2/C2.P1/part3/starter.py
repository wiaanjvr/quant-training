# Part 3: The pack.
# The reference solutions to parts 1 and 2 are below; write quality_flags, chart_pack, analysis_pack
# and at least two test_ functions to Tobias's specification.
import math

import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

import pandas as pd

TOLERANCE = 0.005
IDENTITIES = [
    "gross_profit", "ebitda", "operating_profit", "net_income", "balance_sheet", "equity",
    "operating_cash_flow", "net_income_tie", "cash_roll", "cash_tie", "opening_cash",
]


def load_company(ticker, folder="."):
    """The company's profile and its three statements, each indexed by fiscal year."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv").set_index("ticker")
    if ticker not in securities.index:
        raise ValueError(f"unknown ticker {ticker!r}: it is not in securities.csv")
    row = securities.loc[ticker]
    company = {"profile": {"ticker": ticker, "name": row["name"], "sector": row["sector"], "currency": row["currency"]}}
    for key, name in [("income", "income_statement.csv"), ("balance", "balance_sheet.csv"), ("cash_flow", "cash_flow.csv")]:
        table = pd.read_csv(folder / name)
        own = table[table["ticker"] == ticker].drop(columns=["ticker", "currency"])
        company[key] = own.set_index("fiscal_year").sort_index()
    return company


def articulation(company):
    """One row per identity and fiscal year: the difference between its two sides, and whether it holds."""
    inc, bal, cf = company["income"], company["balance"], company["cash_flow"]
    years = inc.index
    bal_rows = bal.reindex(years)
    cash_rows = cf.reindex(years)
    opening_cash = bal["cash_m"].reindex(years - 1).to_numpy()
    differences = {
        "gross_profit": inc["gross_profit_m"] - (inc["revenue_m"] - inc["cost_of_sales_m"]),
        "ebitda": inc["ebitda_m"] - (inc["gross_profit_m"] - inc["operating_expenses_m"] + inc["other_operating_income_m"]),
        "operating_profit": inc["operating_profit_m"] - (inc["ebitda_m"] - inc["depreciation_amortisation_m"] - inc["impairment_m"]),
        "net_income": inc["net_income_m"] - (inc["operating_profit_m"] - inc["interest_expense_m"] - inc["tax_expense_m"]),
        "balance_sheet": bal_rows["total_assets_m"] - (bal_rows["total_liabilities_m"] + bal_rows["total_equity_m"]),
        "equity": bal_rows["total_equity_m"] - (bal_rows["share_capital_m"] + bal_rows["retained_earnings_m"]),
        "operating_cash_flow": cash_rows["cash_from_operations_m"] - (cash_rows["net_income_m"] + cash_rows["depreciation_amortisation_m"]
                                                                + cash_rows["impairment_m"] + cash_rows["other_non_cash_m"]
                                                                + cash_rows["change_in_working_capital_m"]),
        "net_income_tie": cash_rows["net_income_m"] - inc["net_income_m"],
        "cash_roll": cash_rows["cash_end_m"] - (cash_rows["cash_start_m"] + cash_rows["cash_from_operations_m"] + cash_rows["cash_from_investing_m"]
                                        + cash_rows["cash_from_financing_m"]),
        "cash_tie": cash_rows["cash_end_m"] - bal_rows["cash_m"],
        "opening_cash": cash_rows["cash_start_m"] - opening_cash,
    }
    rows = []
    for identity in IDENTITIES:
        for year, difference in differences[identity].items():
            rows.append({"identity": identity, "fiscal_year": int(year), "difference": float(difference)})
    table = pd.DataFrame(rows, columns=["identity", "fiscal_year", "difference"])
    table["holds"] = table["difference"].abs() <= TOLERANCE
    return table


def assert_articulates(company):
    """Raise AssertionError naming the first identity and year that does not hold."""
    table = articulation(company)
    broken = table[~table["holds"]]
    if len(broken):
        first = broken.iloc[0]
        ticker = company["profile"]["ticker"]
        raise AssertionError(f"{ticker}: {first['identity']} does not hold in FY{first['fiscal_year']} (difference {first['difference']:.2f})")


RATIOS = ["revenue_growth", "gross_margin", "ebitda_margin", "net_margin", "asset_turnover", "equity_multiplier", "roe",
          "roic", "net_debt_to_ebitda", "interest_cover", "fcf_margin", "earnings_cover", "accrual_ratio"]
NOT_MEANINGFUL_FOR_FINANCIALS = ["gross_margin", "ebitda_margin", "roic", "net_debt_to_ebitda", "interest_cover",
                                 "fcf_margin", "accrual_ratio"]
PEER_METRICS = ["net_margin", "roe", "roic", "net_debt_to_ebitda", "fcf_margin", "pe", "pb", "ev_ebitda"]


def ratio(top, bottom):
    """top / bottom where bottom is positive; NaN where it is zero, negative or missing."""
    return (top / bottom).where(bottom > 0)


def ratios(company):
    """The firm's standard ratios for every fiscal year of the income statement."""
    inc, cf = company["income"], company["cash_flow"].reindex(company["income"].index)
    bal = company["balance"].reindex(inc.index)
    opening_assets = company["balance"]["total_assets_m"].reindex(inc.index - 1).to_numpy()
    net_debt = bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]
    tax_rate = (inc["tax_expense_m"] / inc["pre_tax_income_m"]).where(inc["pre_tax_income_m"] > 0, 0.0)
    table = pd.DataFrame(
        {
            "revenue_growth": inc["revenue_m"] / inc["revenue_m"].shift(1) - 1,
            "gross_margin": ratio(inc["gross_profit_m"], inc["revenue_m"]),
            "ebitda_margin": ratio(inc["ebitda_m"], inc["revenue_m"]),
            "net_margin": ratio(inc["net_income_m"], inc["revenue_m"]),
            "asset_turnover": ratio(inc["revenue_m"], bal["total_assets_m"]),
            "equity_multiplier": ratio(bal["total_assets_m"], bal["total_equity_m"]),
            "roe": ratio(inc["net_income_m"], bal["total_equity_m"]),
            "roic": ratio(inc["operating_profit_m"] * (1 - tax_rate), bal["total_equity_m"] + net_debt),
            "net_debt_to_ebitda": ratio(net_debt, inc["ebitda_m"]),
            "interest_cover": ratio(inc["operating_profit_m"], inc["interest_expense_m"]),
            "fcf_margin": ratio(cf["free_cash_flow_m"], inc["revenue_m"]),
            "earnings_cover": ratio(inc["eps_basic"], inc["dividend_per_share"]),
            "accrual_ratio": ratio(inc["net_income_m"] - cf["cash_from_operations_m"],
                                   (bal["total_assets_m"] + opening_assets) / 2),
        },
        index=inc.index,
    ).astype(float)
    if company["profile"]["sector"] == "Financials":
        table[NOT_MEANINGFUL_FOR_FINANCIALS] = np.nan
    return table


def latest_known_year(as_of):
    """The latest fiscal year published (on 1 March of the next year) by `as_of`."""
    day = pd.Timestamp(as_of)
    return day.year - 1 if (day.month, day.day) >= (3, 1) else day.year - 2


def peer_table(ticker, folder="."):
    """The company against the median of its sector, on the latest close and the latest fiscal year known then."""
    folder = Path(folder)
    securities = pd.read_csv(folder / "securities.csv").set_index("ticker")
    if ticker not in securities.index:
        raise ValueError(f"unknown ticker {ticker!r}: it is not in securities.csv")
    prices = pd.read_csv(folder / "prices.csv", parse_dates=["date"])
    price_date = prices["date"].max()
    year = latest_known_year(price_date)
    close = prices[prices["date"] == price_date].set_index("ticker")["close"]
    sector = securities.loc[ticker, "sector"]
    peers = securities.index[securities["sector"] == sector]

    def year_rows(name):
        table = pd.read_csv(folder / name)
        return table[table["fiscal_year"] == year].set_index("ticker").reindex(peers)

    inc, bal, cf = year_rows("income_statement.csv"), year_rows("balance_sheet.csv"), year_rows("cash_flow.csv")
    market_cap = close.reindex(peers) * bal["shares_year_end_m"]
    net_debt = bal["short_term_debt_m"] + bal["long_term_debt_m"] - bal["cash_m"]
    tax_rate = (inc["tax_expense_m"] / inc["pre_tax_income_m"]).where(inc["pre_tax_income_m"] > 0, 0.0)
    metrics = pd.DataFrame(
        {
            "net_margin": ratio(inc["net_income_m"], inc["revenue_m"]),
            "roe": ratio(inc["net_income_m"], bal["total_equity_m"]),
            "roic": ratio(inc["operating_profit_m"] * (1 - tax_rate), bal["total_equity_m"] + net_debt),
            "net_debt_to_ebitda": ratio(net_debt, inc["ebitda_m"]),
            "fcf_margin": ratio(cf["free_cash_flow_m"], inc["revenue_m"]),
            "pe": ratio(market_cap, inc["net_income_m"]),
            "pb": ratio(market_cap, bal["total_equity_m"]),
            "ev_ebitda": ratio(market_cap + net_debt, inc["ebitda_m"]),
        }
    ).astype(float)
    if sector == "Financials":
        metrics[["roic", "net_debt_to_ebitda", "fcf_margin", "ev_ebitda"]] = np.nan
    result = pd.DataFrame({"company": metrics.loc[ticker], "sector_median": metrics.median()})
    result["difference"] = result["company"] - result["sector_median"]
    result.index.name = "metric"
    return result.loc[PEER_METRICS]

