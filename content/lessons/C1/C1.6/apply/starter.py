import csv


def load_rates(path):
    """Dict from (date, currency) to US dollars per one unit, as floats."""
    pass


def rate_on(rates, day, currency):
    """USD per unit of currency on day, or on the latest earlier date with a rate. USD is 1.0."""
    pass


def statement(accounts, rates, start, end, base="ZAR"):
    """One entry per account (local, currency, base, start, end, line) and a "total" entry."""
    pass


accounts = {
    "USD": (2_750_000, 2_970_000),
    "GBP": (640_000, 676_480),
    "ZAR": (18_500_000, 19_610_000),
}
rates = load_rates("fx_rates.csv")
report = statement(accounts, rates, "2024-12-31", "2025-12-31")
print(report)
