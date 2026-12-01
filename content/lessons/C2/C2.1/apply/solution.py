import pandas as pd

ROWS = ["revenue_m", "revenue_growth", "gross_margin", "ebitda_margin", "operating_margin", "net_margin"]


def check_subtotals(company):
    """Raise ValueError naming the first subtotal (and year) that does not follow from its lines."""
    identities = {
        "gross_profit_m": company["revenue_m"] - company["cost_of_sales_m"],
        "ebitda_m": company["gross_profit_m"] - company["operating_expenses_m"] + company["other_operating_income_m"],
        "operating_profit_m": company["ebitda_m"] - company["depreciation_amortisation_m"] - company["impairment_m"],
        "pre_tax_income_m": company["operating_profit_m"] - company["interest_expense_m"],
        "net_income_m": company["pre_tax_income_m"] - company["tax_expense_m"],
    }
    for column, expected in identities.items():
        broken = (company[column] - expected).abs() > 0.005
        if broken.any():
            year = broken[broken].index[0]
            raise ValueError(f"{column} in {year} does not equal the lines above it: {company.loc[year, column]} "
                             f"reported, {round(expected[year], 2)} from the lines")


def statement_view(income, ticker):
    """One company's revenue, growth and margins: rows are measures, columns are fiscal years."""
    company = income[income["ticker"] == ticker].sort_values("fiscal_year").set_index("fiscal_year")
    if company.empty:
        raise ValueError(f"no income statements for {ticker!r}")
    check_subtotals(company)
    measures = pd.DataFrame({
        "revenue_m": company["revenue_m"],
        "revenue_growth": company["revenue_m"].pct_change(),
        "gross_margin": company["gross_profit_m"] / company["revenue_m"],
        "ebitda_margin": company["ebitda_m"] / company["revenue_m"],
        "operating_margin": company["operating_profit_m"] / company["revenue_m"],
        "net_margin": company["net_income_m"] / company["revenue_m"],
    })
    view = measures[ROWS].T
    view.columns = [int(year) for year in view.columns]
    return view


def profitability_verdict(view):
    """Compare the operating margin in the view's first and last years, with half a point of tolerance."""
    margin = view.loc["operating_margin"]
    change = margin.iloc[-1] - margin.iloc[0]
    if change > 0.005:
        return "more profitable"
    if change < -0.005:
        return "less profitable"
    return "about the same"


income = pd.read_csv("income_statement.csv")
page = statement_view(income, "TMH")
print(page.round(4))
print("Tamar Homeware is", profitability_verdict(page))
