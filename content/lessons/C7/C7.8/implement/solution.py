import math

from scipy.stats import norm


def black_scholes(kind, spot, strike, years, rate, vol, income=0.0):
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if kind == "call":
        return spot * math.exp(-income * years) * norm.cdf(d1) - strike * math.exp(-rate * years) * norm.cdf(d2)
    if kind == "put":
        return strike * math.exp(-rate * years) * norm.cdf(-d2) - spot * math.exp(-income * years) * norm.cdf(-d1)
    raise ValueError(f"unknown option kind {kind!r}")


def greeks(kind, spot, strike, years, rate, vol, income=0.0):
    """Black-Scholes-Merton Greeks per unit: spot, volatility, rate, and per year of time passing."""
    root = math.sqrt(years)
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * root)
    d2 = d1 - vol * root
    carry, disc, density = math.exp(-income * years), math.exp(-rate * years), norm.pdf(d1)
    gamma = carry * density / (spot * vol * root)
    vega = spot * carry * density * root
    decay = -spot * carry * density * vol / (2 * root)
    if kind == "call":
        return {"delta": carry * norm.cdf(d1), "gamma": gamma, "vega": vega,
                "theta": decay - rate * strike * disc * norm.cdf(d2) + income * spot * carry * norm.cdf(d1),
                "rho": strike * years * disc * norm.cdf(d2)}
    if kind == "put":
        return {"delta": -carry * norm.cdf(-d1), "gamma": gamma, "vega": vega,
                "theta": decay + rate * strike * disc * norm.cdf(-d2) - income * spot * carry * norm.cdf(-d1),
                "rho": -strike * years * disc * norm.cdf(-d2)}
    raise ValueError(f"unknown option kind {kind!r}")


def finite_difference_greeks(kind, spot, strike, years, rate, vol, h=1e-4, income=0.0):
    """The same five Greeks by central differences of the price."""
    price = lambda s=spot, t=years, r=rate, v=vol: black_scholes(kind, s, strike, t, r, v, income)  # noqa: E731
    ds = h * spot
    up, mid, down = price(s=spot + ds), price(), price(s=spot - ds)
    return {"delta": (up - down) / (2 * ds),
            "gamma": (up - 2 * mid + down) / ds**2,
            "vega": (price(v=vol + h) - price(v=vol - h)) / (2 * h),
            "theta": -(price(t=years + h) - price(t=years - h)) / (2 * h),
            "rho": (price(r=rate + h) - price(r=rate - h)) / (2 * h)}


def position_greeks(legs, spot, years, rate, vol):
    """The Greeks of a position: each leg's times its quantity, added; a share has a delta of one."""
    total = {"delta": 0.0, "gamma": 0.0, "vega": 0.0, "theta": 0.0, "rho": 0.0}
    for leg in legs:
        if leg["kind"] == "share":
            total["delta"] += leg["quantity"]
            continue
        for name, value in greeks(leg["kind"], spot, leg["strike"], years, rate, vol).items():
            total[name] += leg["quantity"] * value
    return total


collar = [{"kind": "share", "strike": None, "quantity": 1}, {"kind": "put", "strike": 32.0, "quantity": 1},
          {"kind": "call", "strike": 50.0, "quantity": -1}]
for name, value in position_greeks(collar, 46.14, 650 / 365, 0.025388, 0.4549).items():
    print(f"{name:5} {value:+.4f} per share")
