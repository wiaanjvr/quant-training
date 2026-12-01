import pandas as pd


def add_margins(income):
    """A new table: income plus gross, EBITDA, operating and net margins and revenue growth."""
    ...


def cagr(first_value, last_value, years):
    """Compound annual growth rate from first_value to last_value over `years` years; NaN if either is not positive."""
    ...


income = pd.read_csv("income_statement.csv")
print(income[income["ticker"] == "TMH"])
