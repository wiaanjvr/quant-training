import csv


def load_rates(path):
    """Dict from (date, currency) to US dollars per one unit, as floats."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {(row["date"], row["currency"]): float(row["usd_per_unit"]) for row in csv.DictReader(handle)}


def rate_on(rates, day, currency):
    """USD per unit of currency on day, or on the latest earlier date with a rate. USD is 1.0."""
    if currency == "USD":
        return 1.0
    dates = [d for (d, c) in rates if c == currency and d <= day]
    if not dates:
        raise ValueError(f"no {currency} rate on or before {day}")
    return rates[(max(dates), currency)]


def base_return(local_return, rate_start, rate_end):
    """(total, currency): the return in the base currency and the currency return."""
    currency = rate_end / rate_start - 1
    return (1 + local_return) * (1 + currency) - 1, currency


def statement(accounts, rates, start, end, base="ZAR"):
    """One entry per account (local, currency, base, start, end, line) and a "total" entry."""
    report = {}
    total_start = total_end = 0.0
    for currency, (value_start, value_end) in accounts.items():
        price_start = rate_on(rates, start, currency) / rate_on(rates, start, base)
        price_end = rate_on(rates, end, currency) / rate_on(rates, end, base)
        local = value_end / value_start - 1
        total, fx = base_return(local, price_start, price_end)
        report[currency] = {
            "local": local,
            "currency": fx,
            "base": total,
            "start": value_start * price_start,
            "end": value_end * price_end,
            "line": f"{currency} account: {local:+.1%} in {currency}, currency {fx:+.1%}, {total:+.1%} in {base}",
        }
        total_start += value_start * price_start
        total_end += value_end * price_end
    report["total"] = {"start": total_start, "end": total_end, "base": total_end / total_start - 1}
    return report


accounts = {
    "USD": (2_750_000, 2_970_000),
    "GBP": (640_000, 676_480),
    "ZAR": (18_500_000, 19_610_000),
}
rates = load_rates("fx_rates.csv")
report = statement(accounts, rates, "2024-12-31", "2025-12-31")
for currency in accounts:
    print(report[currency]["line"])
print(f"Family total in ZAR: {report['total']['base']:+.1%}")
