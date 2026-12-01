# Explore: one company's income statements, in millions of its listing currency.
# Nothing here is graded. Change things, run, and read the output.
import pandas as pd

income = pd.read_csv("income_statement.csv")

ticker = "TMH"
company = income[income["ticker"] == ticker].set_index("fiscal_year")

margins = pd.DataFrame({
    "gross_margin": company["gross_profit_m"] / company["revenue_m"],
    "ebitda_margin": company["ebitda_m"] / company["revenue_m"],
    "operating_margin": company["operating_profit_m"] / company["revenue_m"],
    "net_margin": company["net_income_m"] / company["revenue_m"],
})
print(ticker, "margins")
print(margins.round(4))

growth = company["revenue_m"].pct_change()
print("\nRevenue growth by year:", growth.round(4).tolist())

# Compound annual growth rate of revenue, first year to last
first = company["revenue_m"].iloc[0]
last = company["revenue_m"].iloc[-1]
periods = 5
revenue_cagr = (last / first) ** (1 / periods) - 1
print("Revenue CAGR:", round(revenue_cagr, 4))
