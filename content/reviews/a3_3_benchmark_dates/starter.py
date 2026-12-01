import pandas as pd


def growth_on_common_dates(nav, benchmark):
    """Fund and benchmark rebased to 1.0 on their first shared date, with the gap between them."""
    ...


nav = pd.read_csv("fund_nav.csv", parse_dates=["date"], index_col="date")["nav"]
benchmark = pd.read_csv("benchmark.csv", parse_dates=["date"], index_col="date")["level"]
print(len(nav), len(benchmark))
