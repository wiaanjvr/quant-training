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


def price_in(rates, day, foreign, base):
    """Units of base that one unit of foreign buys on day (a cross rate through the dollar)."""
    usd = lambda code: 1.0 if code == "USD" else rates[(day, code)]
    return usd(foreign) / usd(base)


def forward(spot, foreign, base, curves, start, end):
    """Covered interest parity for FOREIGN/BASE, each currency on its own day count."""
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    grow_base = 1 + curves[(start, base)] * days / DAY_COUNT[base]
    grow_foreign = 1 + curves[(start, foreign)] * days / DAY_COUNT[foreign]
    return spot * grow_base / grow_foreign


def hedge_report(values, foreign, base, rates, curves):
    """Quarter-by-quarter and whole-span returns in base, unhedged and hedged with forwards."""
    dates = sorted(values)
    periods = []
    unhedged_growth = hedged_growth = 1.0
    for start, end in zip(dates, dates[1:]):
        v0, v1 = values[start], values[end]
        s0, s1 = price_in(rates, start, foreign, base), price_in(rates, end, foreign, base)
        agreed = forward(s0, foreign, base, curves, start, end)
        unhedged = v1 * s1 / (v0 * s0) - 1
        hedged = (v1 * s1 + v0 * (agreed - s1)) / (v0 * s0) - 1
        periods.append({"start": start, "end": end, "spot_start": s0, "spot_end": s1,
                        "forward": agreed, "unhedged": unhedged, "hedged": hedged})
        unhedged_growth *= 1 + unhedged
        hedged_growth *= 1 + hedged
    first, last = dates[0], dates[-1]
    return {
        "periods": periods,
        "local": values[last] / values[first] - 1,
        "currency": price_in(rates, last, foreign, base) / price_in(rates, first, foreign, base) - 1,
        "unhedged": unhedged_growth - 1,
        "hedged": hedged_growth - 1,
    }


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
report = hedge_report(values, "USD", "ZAR", rates, curves)
for period in report["periods"]:
    print(f"{period['start']} to {period['end']}: forward {period['forward']:.4f}, "
          f"unhedged {period['unhedged']:+.2%}, hedged {period['hedged']:+.2%}")
print(f"2025 in ZAR: unhedged {report['unhedged']:+.1%}, hedged {report['hedged']:+.1%}")
