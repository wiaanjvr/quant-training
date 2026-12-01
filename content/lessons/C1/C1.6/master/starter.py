import csv
from datetime import date

# Money-market day-count basis by currency: ACT/360 or ACT/365.
DAY_COUNT = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}


def load_rates(path):
    """{(date, currency): US dollars per one unit} from fx_rates.csv. The dollar has no rows."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {(row["date"], row["currency"]): float(row["usd_per_unit"]) for row in csv.DictReader(handle)}


def load_curves(path):
    """{(date, currency): three-month government yield} from yield_curves.csv."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {(row["date"], row["currency"]): float(row["yield"]) for row in csv.DictReader(handle) if row["tenor"] == "3M"}


def hedge_report(values, foreign, base, rates, curves):
    """Quarter-by-quarter and whole-span returns in base, unhedged and hedged with forwards."""
    pass


# The van der Merwe dollar account, in USD, on each hedge date of 2025.
values = {
    "2024-12-31": 2_750_000,
    "2025-03-31": 2_662_000,
    "2025-06-30": 2_834_000,
    "2025-09-30": 2_915_500,
    "2025-12-31": 2_970_000,
}
rates = load_rates("fx_rates.csv")
curves = load_curves("yield_curves.csv")
print(hedge_report(values, "USD", "ZAR", rates, curves))
