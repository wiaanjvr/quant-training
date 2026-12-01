from datetime import date

# Money-market day-count basis by currency: ACT/360 or ACT/365.
DAY_COUNT = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}

# US dollars per one unit, 31 December 2025 (fx_rates.csv has no USD row).
usd_per_unit = {"GBP": 1.233958, "EUR": 1.122777, "ZAR": 0.059643}


def cross_rate(usd_per_unit, base, quote):
    """Units of quote that one unit of base buys (the market quote BASE/QUOTE)."""
    pass


def base_return(local_return, rate_start, rate_end):
    """(total, currency): the return in the base currency and the currency return."""
    pass


def forward_rate(spot, base, quote, rates, start, end):
    """Forward BASE/QUOTE for end, by covered interest parity with each currency's day count."""
    pass


print(cross_rate(usd_per_unit, "USD", "ZAR"))
print(base_return(0.08, 19.271536, 16.766427))
print(forward_rate(16.766427, "USD", "ZAR", {"USD": 0.04246, "ZAR": 0.07498}, "2025-12-31", "2026-03-31"))
