import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def bsm(kind, spot, strike, years, rate, vol, income):
    """Black-Scholes-Merton price and delta."""
    d1 = (math.log(spot / strike) + (rate - income + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    carry, disc = math.exp(-income * years), math.exp(-rate * years)
    if kind == "call":
        return spot * carry * norm.cdf(d1) - strike * disc * norm.cdf(d2), carry * norm.cdf(d1)
    return strike * disc * norm.cdf(-d2) - spot * carry * norm.cdf(-d1), -carry * norm.cdf(-d1)


def smile_vol(quotes, spot, years, rate, income, strike):
    """Implied volatility at `strike`, straight lines between the quotes' own implied volatilities."""
    sheet = quotes.sort_values("strike")
    vols = [brentq(lambda v: bsm(k, spot, K, years, rate, v, income)[0] - p, 1e-6, 5.0, xtol=1e-14)
            for K, k, p in zip(sheet["strike"], sheet["kind"], sheet["price"])]
    strikes = sheet["strike"].to_numpy(dtype=float)
    if not strikes[0] <= strike <= strikes[-1]:
        raise ValueError(f"strike {strike} is outside the quoted range")
    return float(np.interp(strike, strikes, vols))


def collar_value(spot, years, rate, income, put_strike, put_vol, call_strike, call_vol):
    """One share, a bought put and a sold call, each at its own volatility."""
    return (spot + bsm("put", spot, put_strike, years, rate, put_vol, income)[0]
            - bsm("call", spot, call_strike, years, rate, call_vol, income)[0])


family = json.load(open("penrose.json"))
SPOT, INCOME, GBP_PER_EUR = 46.14, 0.01, 0.8675617
SHARES = family["shares"]["quantity"]
T28, R28, T27, R27 = 650 / 365, 0.0253878, 364 / 365, 0.0233126
sheet28, sheet27 = pd.read_csv("hld_quotes_2028.csv"), pd.read_csv("hld_quotes_2027.csv")
put_vol = smile_vol(sheet28, SPOT, T28, R28, INCOME, 32.0)
call_vol = smile_vol(sheet28, SPOT, T28, R28, INCOME, 50.0)
value = lambda s: collar_value(s, T28, R28, INCOME, 32.0, put_vol, 50.0, call_vol)  # noqa: E731
delta = 1 + bsm("put", SPOT, 32.0, T28, R28, put_vol, INCOME)[1] - bsm("call", SPOT, 50.0, T28, R28, call_vol, INCOME)[1]
new_vol = smile_vol(sheet27, SPOT, T27, R27, INCOME, 41.5)
new_put = lambda s: bsm("put", s, 41.5, T27, R27, new_vol, INCOME)[0]  # noqa: E731
change = lambda move: SHARES * (value(SPOT * (1 + move)) - value(SPOT)) * GBP_PER_EUR  # noqa: E731

FINDINGS = {
    "put_vol": put_vol,
    "call_vol": call_vol,
    "position_value_gbp": SHARES * value(SPOT) * GBP_PER_EUR,
    "position_delta": SHARES * delta,
    "stress_minus_50_gbp": change(-0.5),
    "stress_minus_30_gbp": change(-0.3),
    "stress_plus_30_gbp": change(0.3),
    "new_put_vol": new_vol,
    "new_put_cost_eur": SHARES * new_put(SPOT),
    "new_put_cost_pct": new_put(SPOT) / SPOT / T27,
    "stress_minus_30_with_new_put_gbp": change(-0.3) + SHARES * (new_put(SPOT * 0.7) - new_put(SPOT)) * GBP_PER_EUR,
}
# today's Greeks of one share, the put and the call, for the Taylor estimate of the 30% fall and the vega
d1 = lambda strike, vol: (math.log(SPOT / strike) + (R28 - INCOME + vol**2 / 2) * T28) / (vol * math.sqrt(T28))  # noqa: E731
gamma = sum(sign * math.exp(-INCOME * T28) * norm.pdf(d1(k, v)) / (SPOT * v * math.sqrt(T28)) for k, v, sign in ((32.0, put_vol, 1), (50.0, call_vol, -1)))
vega = sum(sign * SPOT * math.exp(-INCOME * T28) * norm.pdf(d1(k, v)) * math.sqrt(T28) for k, v, sign in ((32.0, put_vol, 1), (50.0, call_vol, -1)))
move = -0.3 * SPOT
FINDINGS["stress_minus_30_delta_gamma_gbp"] = SHARES * (delta * move + 0.5 * gamma * move**2) * GBP_PER_EUR
FINDINGS["position_vega_eur"] = SHARES * vega
print({k: round(v, 4) for k, v in FINDINGS.items()})
