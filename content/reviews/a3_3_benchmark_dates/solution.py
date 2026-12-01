import pandas as pd


def growth_on_common_dates(nav, benchmark):
    """Fund and benchmark rebased to 1.0 on their first shared date, with the gap between them."""
    fund, index = nav.align(benchmark, join="inner")
    fund_growth = fund / fund.iloc[0]
    index_growth = index / index.iloc[0]
    return pd.DataFrame({"fund": fund_growth, "benchmark": index_growth, "gap": fund_growth - index_growth})


nav = pd.read_csv("fund_nav.csv", parse_dates=["date"], index_col="date")["nav"]
benchmark = pd.read_csv("benchmark.csv", parse_dates=["date"], index_col="date")["level"]
print(growth_on_common_dates(nav, benchmark).tail())
