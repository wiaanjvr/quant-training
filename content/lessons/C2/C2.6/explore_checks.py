import pandas as pd
from qcheck import check, expect

MARKET_CAP = 8.83 * 165.1755
NET_INCOME = {2021: 286.47, 2022: 429.59, 2023: 73.96, 2024: -40.88, 2025: -69.37}


@check("pe_by_year divides today's market cap by each year's net income")
def e1(s):
    pe = s.var("pe_by_year")
    expect.true(isinstance(pe, pd.Series) and len(pe) == 5, "pe_by_year should be a Series with one value per year")
    expect.seq_close(list(pe.sort_index()), [MARKET_CAP / NET_INCOME[y] for y in sorted(NET_INCOME)], tol=1e-6, what="pe_by_year")


@check("normalised_pe uses average net income over the five years")
def e2(s):
    average = sum(NET_INCOME.values()) / 5
    expect.close(s.var("normalised_pe"), MARKET_CAP / average, rel=1e-6, what="normalised_pe")


@check("earnings_yield and pe_2025 are reciprocals, both negative")
def e3(s):
    expect.close(s.var("earnings_yield"), NET_INCOME[2025] / MARKET_CAP, rel=1e-6, what="earnings_yield")
    expect.close(s.var("pe_2025"), MARKET_CAP / NET_INCOME[2025], rel=1e-6, what="pe_2025")


@check("pb / roe reproduces the P/E")
def e4(s):
    equity = 1318.82
    expect.close(s.var("pb"), MARKET_CAP / equity, rel=1e-6, what="pb")
    expect.close(s.var("roe"), NET_INCOME[2025] / equity, rel=1e-6, what="roe")
    expect.close(s.var("check"), MARKET_CAP / NET_INCOME[2025], rel=1e-6, what="check")
