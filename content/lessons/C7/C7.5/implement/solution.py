import math


def forward_price(spot, rate, years, income=0.0, storage=0.0):
    """No-arbitrage forward price: spot grown at the cost of carry, all rates continuously compounded."""
    return spot * math.exp((rate + storage - income) * years)


def continuous_rate(simple_rate, days, basis):
    """The continuously compounded rate over days / 365 years that matches a simple money-market rate on its basis."""
    return math.log(1 + simple_rate * days / basis) / (days / 365)


def fx_forward(spot, rate_quote, rate_base, days, basis_quote, basis_base):
    """Covered interest parity with simple money-market rates: spot in units of the quote currency per one base unit."""
    return spot * (1 + rate_quote * days / basis_quote) / (1 + rate_base * days / basis_base)


def forward_value(forward_now, strike, rate, years, long=True):
    """Today's value of a forward struck at `strike` when the forward for the same date is `forward_now`."""
    value = (forward_now - strike) * math.exp(-rate * years)
    return value if long else -value


def basis(spot, futures):
    """Spot minus futures: zero when the contract expires."""
    return spot - futures


spot = 17.5294                                    # rand per dollar, 30 October 2026
forward = fx_forward(spot, 0.06859, 0.03343, 182, 365, 360)
print(f"six-month USD/ZAR forward {forward:.4f}, {(forward - spot) * 10_000:.0f} points above spot")
same = forward_price(spot, continuous_rate(0.06859, 182, 365), 182 / 365, income=continuous_rate(0.03343, 182, 360))
print(f"the same forward from the cost of carry: {same:.4f}")
print(f"gold one year forward at 3.4% and 0.12% storage: {forward_price(1888.28, 0.034, 1.0, storage=0.0012):.2f}")
