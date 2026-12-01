import csv


def load_gold(path):
    """date -> gold price, USD per troy ounce, from commodities.csv."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["price_usd"]) for row in csv.DictReader(handle) if row["commodity"] == "gold"}


def load_usd_per_gbp(path):
    """date -> US dollars per pound, from fx_rates.csv."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["usd_per_unit"]) for row in csv.DictReader(handle) if row["currency"] == "GBP"}


def margin_account(gold, usd_per_gbp, start, end, contracts, initial=12_000.0, maintenance=10_800.0, size=100):
    """A futures margin account day by day: calls in USD and GBP, equity, profit and leverage."""
    pass


gold = load_gold("commodities.csv")
usd_per_gbp = load_usd_per_gbp("fx_rates.csv")
print(margin_account(gold, usd_per_gbp, "2025-09-08", "2026-01-02", 3))
