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


FLAGS = ["loss_maker", "one_off_items", "receivables_build", "inventory_build", "payables_stretch",
         "rising_accruals", "capitalising_more"]
DAYS_THRESHOLD = 15.0
ACCRUAL_THRESHOLD = 0.01
CAPITALISATION_THRESHOLD = 0.02


def change_from_history(series):
    """The latest value minus the mean of the earlier ones."""
    return series.iloc[-1] - series.iloc[:-1].mean()


def quality_flags(company, table):
    """Earnings-quality flags for the latest fiscal year; None where the template makes a flag meaningless."""
    inc = company["income"]
    bal = company["balance"].reindex(inc.index)
    cf = company["cash_flow"].reindex(inc.index)
    latest = inc.index[-1]
    capitalised = -cf["capitalised_development_m"]
    spend = inc["operating_expenses_m"] + capitalised
    capitalisation = (capitalised / spend).where(spend > 0)
    flags = {
        "loss_maker": bool(inc.loc[latest, "net_income_m"] < 0),
        "one_off_items": bool(inc.loc[latest, "impairment_m"] != 0 or inc.loc[latest, "other_operating_income_m"] != 0),
        "capitalising_more": bool(change_from_history(capitalisation) > CAPITALISATION_THRESHOLD),
    }
    if company["profile"]["sector"] == "Financials":
        for key in ["receivables_build", "inventory_build", "payables_stretch", "rising_accruals"]:
            flags[key] = None
    else:
        revenue, cost = inc["revenue_m"], inc["cost_of_sales_m"]
        dso = (bal["receivables_m"] * 365 / revenue).where(revenue > 0)
        dio = (bal["inventory_m"] * 365 / cost).where(cost > 0)
        dpo = (bal["payables_m"] * 365 / cost).where(cost > 0)
        flags["receivables_build"] = bool(change_from_history(dso) > DAYS_THRESHOLD)
        flags["inventory_build"] = bool(change_from_history(dio) > DAYS_THRESHOLD)
        flags["payables_stretch"] = bool(change_from_history(dpo) > DAYS_THRESHOLD)
        flags["rising_accruals"] = bool(change_from_history(table["accrual_ratio"]) > ACCRUAL_THRESHOLD)
    return {key: flags[key] for key in FLAGS}


def chart_pack(company, table):
    """A two-by-two page: revenue and profit, margins, returns, and profit against cash."""
    profile, inc, cf = company["profile"], company["income"], company["cash_flow"].reindex(company["income"].index)
    years = list(inc.index)
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    currency = profile["currency"]

    axes[0, 0].plot(years, inc["revenue_m"], marker="o", label="Revenue")
    axes[0, 0].plot(years, inc["net_income_m"], marker="o", label="Net income")
    axes[0, 0].set_title(f"Revenue and net income ({currency} m)")

    for column, label in [("ebitda_margin", "EBITDA margin"), ("net_margin", "Net margin")]:
        if table[column].notna().any():
            axes[0, 1].plot(years, table[column], marker="o", label=label)
    axes[0, 1].set_title("Margins")

    axes[1, 0].plot(years, table["roe"], marker="o", label="ROE")
    if table["roic"].notna().any():
        axes[1, 0].plot(years, table["roic"], marker="o", label="ROIC")
    axes[1, 0].set_title("Returns on capital")

    axes[1, 1].plot(years, inc["net_income_m"], marker="o", label="Net income")
    axes[1, 1].plot(years, cf["cash_from_operations_m"], marker="o", label="Operating cash flow")
    axes[1, 1].set_title(f"Profit against cash ({currency} m)")

    for ax in axes.flat:
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set_xticks(years)
        ax.legend()
    fig.suptitle(f"{profile['name']} ({profile['ticker']}), {profile['sector']}")
    return fig


def analysis_pack(ticker, folder="."):
    """The firm's standard analysis pack for one company, refusing figures that do not articulate."""
    company = load_company(ticker, folder)
    assert_articulates(company)
    table = ratios(company)
    return {
        "profile": company["profile"],
        "articulation": articulation(company),
        "ratios": table,
        "peers": peer_table(ticker, folder),
        "flags": quality_flags(company, table),
        "figure": chart_pack(company, table),
    }


def test_bank_has_no_ev_ebitda():
    pack = analysis_pack("GRB")
    plt.close(pack["figure"])
    assert math.isnan(pack["peers"].loc["ev_ebitda", "company"])
    assert pack["flags"]["receivables_build"] is None


def test_loss_maker_has_no_pe():
    pack = analysis_pack("TRS")
    plt.close(pack["figure"])
    assert math.isnan(pack["peers"].loc["pe", "company"])
    assert pack["flags"]["loss_maker"] is True


pack = analysis_pack("TMH")
print(pack["flags"])
print(pack["peers"].round(3))
