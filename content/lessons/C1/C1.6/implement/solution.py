from datetime import date

# Money-market day-count basis by currency: ACT/360 or ACT/365.
DAY_COUNT = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}

# US dollars per one unit, 31 December 2025 (fx_rates.csv has no USD row).
usd_per_unit = {"GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}


def usd_value(usd_per_unit, code):
    """US dollars per one unit of code; the dollar itself is always 1.0."""
    if code == "USD":
        return usd_per_unit.get("USD", 1.0)
    if code not in usd_per_unit:
        raise ValueError(f"no exchange rate for {code!r}")
    return usd_per_unit[code]


def cross_rate(usd_per_unit, base, quote):
    """Units of quote that one unit of base buys (the market quote BASE/QUOTE)."""
    return usd_value(usd_per_unit, base) / usd_value(usd_per_unit, quote)


def base_return(local_return, rate_start, rate_end):
    """(total, currency): the return in the base currency and the currency return."""
    currency = rate_end / rate_start - 1
    return (1 + local_return) * (1 + currency) - 1, currency


def forward_rate(spot, base, quote, rates, start, end):
    """Forward BASE/QUOTE for end, by covered interest parity with each currency's day count."""
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    grow_quote = 1 + rates[quote] * days / DAY_COUNT[quote]
    grow_base = 1 + rates[base] * days / DAY_COUNT[base]
    return spot * grow_quote / grow_base


print(cross_rate(usd_per_unit, "USD", "ZAR"))
print(base_return(0.08, 19.271536, 16.766427))
print(forward_rate(16.766427, "USD", "ZAR", {"USD": 0.04246, "ZAR": 0.07498}, "2025-12-31", "2026-03-31"))
