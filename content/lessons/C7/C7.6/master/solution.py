import math

import numpy as np
import pandas as pd


def implied_forwards(quotes, rate, years):
    """Put-call parity per strike: C - P = e^{-rT} (F - K), so F = K + (C - P) e^{rT}."""
    forwards = quotes["strike"] + (quotes["call"] - quotes["put"]) * math.exp(rate * years)
    return pd.Series(forwards.to_numpy(), index=quotes["strike"].to_numpy(), name="forward")


def inconsistent_strikes(quotes, rate, years, tolerance):
    """Strikes whose implied forward is further than `tolerance` from the sheet's median, which the bad pairs cannot move."""
    forwards = implied_forwards(quotes, rate, years)
    far = (forwards - forwards.median()).abs() > tolerance
    return sorted(float(k) for k in forwards.index[far])


def zero_cost_cap(quotes, put_strike):
    """The call strike whose interpolated call price equals the put's price at `put_strike`."""
    sheet = quotes.sort_values("strike")
    target = float(sheet.loc[sheet["strike"] == put_strike, "put"].iloc[0])
    strikes, calls = sheet["strike"].to_numpy(dtype=float), sheet["call"].to_numpy(dtype=float)
    for k0, k1, c0, c1 in zip(strikes[:-1], strikes[1:], calls[:-1], calls[1:]):
        if c0 >= target >= c1 and c0 > c1:
            return float(k0 + (k1 - k0) * (c0 - target) / (c0 - c1))
    raise ValueError(f"no two quoted calls bracket the put's price of {target}")


SPOT, RATE, YEARS = 38.07, 0.025135, 731 / 365
quotes = pd.read_csv("bank_quotes.csv")
bad = inconsistent_strikes(quotes, RATE, YEARS, 0.05)
forwards = implied_forwards(quotes, RATE, YEARS)
sheet_forward = float(forwards.drop(bad).mean())
cap = zero_cost_cap(quotes, 32.0)

FINDINGS = {
    "sheet_forward": sheet_forward,
    "carry_forward": SPOT * math.exp(RATE * YEARS),
    "borrow_charge": RATE - math.log(sheet_forward / SPOT) / YEARS,
    "inconsistent_strike": bad[0],
    "zero_cost_cap": cap,
    "cap_shortfall": cap - 48.0,
    "zero_cost_is_fair": False,
    "explanation": "On the bank's own prices the 48 call Isobel sells is worth more than the 32 put she buys, and its prices "
                   "assume a charge of about 1% a year for borrowing Halcyon shares; a fair zero-cost cap would be about 50.60.",
}
print(FINDINGS)
