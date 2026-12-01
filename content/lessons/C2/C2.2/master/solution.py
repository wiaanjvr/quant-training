import numpy as np
import pandas as pd

COLUMNS = ["net_debt_to_ebitda", "interest_cover", "ebitda_headroom", "ebit_headroom", "breach"]


def covenant_test(balance, income, tickers, year, max_leverage, min_cover):
    """Net debt to EBITDA and interest cover against two loan limits, with the headroom to each."""
    both = balance[balance["fiscal_year"] == year].merge(
        income[income["fiscal_year"] == year], on=["ticker", "fiscal_year", "currency"], validate="one_to_one"
    ).set_index("ticker").reindex(tickers)
    if both["ebitda_m"].isna().any():
        raise ValueError(f"no balance sheet and income statement for some of {tickers} in {year}")

    net_debt = both["short_term_debt_m"] + both["long_term_debt_m"] - both["cash_m"]
    ebitda, ebit, interest = both["ebitda_m"], both["operating_profit_m"], both["interest_expense_m"]
    has_ebitda, has_ebit = ebitda > 0, ebit > 0

    test = pd.DataFrame(index=pd.Index(tickers, name="ticker"))
    test["net_debt_to_ebitda"] = (net_debt / ebitda).where(has_ebitda)
    test["interest_cover"] = ebit / interest
    # From net_debt / (ebitda * (1 - h)) = max_leverage, and ebit * (1 - h) / interest = min_cover:
    leverage_room = pd.Series(np.where(net_debt <= 0, 1.0, 1 - net_debt / (max_leverage * ebitda)), index=test.index)
    test["ebitda_headroom"] = leverage_room.where(has_ebitda)
    test["ebit_headroom"] = (1 - min_cover * interest / ebit).where(has_ebit)
    test["breach"] = (~has_ebitda) | (test["net_debt_to_ebitda"] > max_leverage) | (test["interest_cover"] < min_cover)
    return test[COLUMNS]


balance = pd.read_csv("balance_sheet.csv")
income = pd.read_csv("income_statement.csv")
utilities = ["MSG", "EMW", "FEL", "HVU", "KGN", "WRW"]
print(covenant_test(balance, income, utilities, 2025, 6.0, 2.0).round(3).to_string())
