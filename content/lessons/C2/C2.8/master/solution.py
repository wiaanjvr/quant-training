import pandas as pd

TAX_RATE = 0.25
DAYS_PER_QUARTER = 365 / 4


def year_earlier(label):
    """'2025Q3' -> '2024Q3'."""
    return f"{int(label[:4]) - 1}Q{label[-1]}"


def previous_quarter(label):
    """'2025Q1' -> '2024Q4'; '2025Q3' -> '2025Q2'."""
    year, quarter = int(label[:4]), int(label[-1])
    return f"{year - 1}Q4" if quarter == 1 else f"{year}Q{quarter - 1}"


def quarterly_quality(quarters):
    """Beats, growth, DSO, accruals and underlying figures for each quarter, with a receivables flag."""
    by_quarter = quarters.set_index("quarter").sort_index()
    last_year = [year_earlier(label) for label in by_quarter.index]
    before = [previous_quarter(label) for label in by_quarter.index]

    revenue_then = by_quarter["revenue_m"].reindex(last_year).to_numpy()
    receivables_then = by_quarter["receivables_m"].reindex(last_year).to_numpy()
    assets_before = by_quarter["total_assets_m"].reindex(before).to_numpy()

    one_offs = by_quarter["impairment_m"] - by_quarter["other_operating_income_m"]
    underlying_eps = (by_quarter["net_income_m"] + one_offs * (1 - TAX_RATE)) / by_quarter["shares_m"]

    table = pd.DataFrame(index=by_quarter.index)
    table["beat"] = by_quarter["eps"] - by_quarter["consensus_eps"]
    table["revenue_growth"] = by_quarter["revenue_m"] / revenue_then - 1
    table["receivables_growth"] = by_quarter["receivables_m"] / receivables_then - 1
    table["dso"] = by_quarter["receivables_m"] / by_quarter["revenue_m"] * DAYS_PER_QUARTER
    table["accrual_ratio"] = (by_quarter["net_income_m"] - by_quarter["cash_from_operations_m"]) / ((by_quarter["total_assets_m"] + assets_before) / 2)
    table["underlying_operating_profit"] = by_quarter["operating_profit_m"] + one_offs
    table["underlying_beat"] = underlying_eps - by_quarter["consensus_eps"]
    table["receivables_flag"] = (table["receivables_growth"] - table["revenue_growth"]) > 0.05
    return table


quarters = pd.read_csv("ribble_quarters.csv")
report = quarterly_quality(quarters)
print(report.round(3).to_string())
