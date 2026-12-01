import pandas as pd

from qcheck import CheckFailed, check, expect, short

PNL = {
    "fiscal_year": [2022, 2023, 2024, 2025],
    "fee_revenue_m": [18.40, 19.90, 22.10, 24.60],
    "staff_costs_m": [9.10, 10.20, 11.80, 13.40],
    "premises_and_systems_m": [3.20, 3.50, 3.90, 4.40],
}


def margins(s, table, what):
    result = s.call("operating_margins", table)
    if not isinstance(result, pd.Series):
        raise CheckFailed(f"`{what}` should return a Series, but it returned {short(result)}.")
    return result


@check("One operating margin per year, oldest first", concept="fin.margins",
       feedback="Operating profit is fee revenue less both cost lines; its margin divides by fee revenue.")
def values(s):
    result = margins(s, pd.DataFrame(PNL), "operating_margins(pnl)")
    expect.equal([int(y) for y in result.index], [2022, 2023, 2024, 2025], what="list(operating_margins(pnl).index)")
    expect.seq_close(list(result), [6.1 / 18.4, 6.2 / 19.9, 6.4 / 22.1, 6.8 / 24.6], tol=1e-9, what="operating_margins(pnl)")


@check("The fee revenue CAGR spans three years of growth", concept="fin.growth_rates",
       feedback="2022 to 2025 is three years of growth: the exponent is one third, not one quarter.")
def cagr(s):
    s.expect_call("revenue_cagr", pd.DataFrame(PNL), returns=(24.6 / 18.4) ** (1 / 3) - 1, tol=1e-12, rel=1e-9)


@check("Rows in any order, and a gap year, give the right answers", category="edge", concept="fin.growth_rates",
       feedback="Sort by fiscal year before taking the first and last rows, and count the years between them "
       "from the fiscal years themselves, not from the number of rows.")
def shuffled_gap(s):
    table = pd.DataFrame(PNL).iloc[[3, 0, 2]]   # 2025, 2022, 2024: 2023 missing
    s.expect_call("revenue_cagr", table, returns=(24.6 / 18.4) ** (1 / 3) - 1, tol=1e-12, rel=1e-9)
    result = margins(s, table, "operating_margins(shuffled pnl)")
    expect.seq_close(list(result), [6.1 / 18.4, 6.4 / 22.1, 6.8 / 24.6], tol=1e-9, what="operating_margins(shuffled pnl)")
