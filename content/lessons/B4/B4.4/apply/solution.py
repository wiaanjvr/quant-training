import pandas as pd
from scipy import stats


def dividend_cohort(fundamentals, prices, fiscal_year):
    """Dividend payers of the previous year: whether they raised for `fiscal_year`, and their next-year return.

    The return runs from the first trading day on or after 1 March of fiscal_year + 1 (when the accounts are
    known) to the last trading day before 1 March of fiscal_year + 2. Indexed by ticker, alphabetically.
    """
    dps = fundamentals.pivot(index="ticker", columns="fiscal_year", values="dividend_per_share")
    closes = prices.pivot(index="date", columns="ticker", values="close")
    payers = dps.index[dps[fiscal_year - 1] > 0]
    start = closes.index[closes.index >= f"{fiscal_year + 1}-03-01"][0]
    end = closes.index[closes.index < f"{fiscal_year + 2}-03-01"][-1]
    cohort = pd.DataFrame({
        "raised": dps.loc[payers, fiscal_year] > dps.loc[payers, fiscal_year - 1],
        "next_year_return": closes.loc[end, payers] / closes.loc[start, payers] - 1,
    })
    return cohort.sort_index()


def raiser_test(cohort):
    """Welch's two-sided test of equal mean next-year returns for raisers and the others."""
    raisers = cohort.loc[cohort["raised"], "next_year_return"]
    others = cohort.loc[~cohort["raised"], "next_year_return"]
    result = stats.ttest_ind(raisers, others, equal_var=False)
    return {
        "n_raisers": len(raisers),
        "n_others": len(others),
        "difference": float(raisers.mean() - others.mean()),
        "t": float(result.statistic),
        "df": float(result.df),
        "p_value": float(result.pvalue),
    }


fundamentals = pd.read_csv("fundamentals.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
for year in (2023, 2024):
    print(f"FY{year}:", raiser_test(dividend_cohort(fundamentals, prices, year)))
