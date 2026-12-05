import math

import pandas as pd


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



def inheritance_forward(fx_rates, curves, date, delivery, usd_amount):
    """The rand a family can lock in today for dollars arriving on `delivery`, by covered interest parity on 6M yields."""
    spot = 1 / fx_rates.loc[(fx_rates["date"] == date) & (fx_rates["currency"] == "ZAR"), "usd_per_unit"].iloc[0]
    six_month = curves[(curves["date"] == date) & (curves["tenor"] == "6M")].set_index("currency")["yield"]
    days = (pd.Timestamp(delivery) - pd.Timestamp(date)).days
    forward = fx_forward(spot, six_month["ZAR"], six_month["USD"], days, 365, 360)
    return {"spot": spot, "forward": forward, "points": (forward - spot) * 10_000, "premium": forward / spot - 1,
            "rand_locked": usd_amount * forward, "rand_at_spot": usd_amount * spot}


def margin_flows(futures, contracts, size=10_000):
    """Daily variation margin in rand on `contracts` futures (negative for a short) of `size` dollars each."""
    table = futures[["date", "settlement"]].copy().set_index("date")
    table["variation"] = table["settlement"].diff().fillna(0.0) * size * contracts
    table["cumulative"] = table["variation"].cumsum()
    return table


def hedge_result(futures, usd_amount, size=10_000):
    """A dollar receipt hedged by selling futures on the first date and buying them back on the last, when the dollars are sold at spot."""
    contracts = -usd_amount / size
    first, last = futures.iloc[0], futures.iloc[-1]
    gain = margin_flows(futures, contracts, size)["variation"].sum()
    rand = usd_amount * last["spot"] + gain
    return {"contracts": contracts, "futures_gain": gain, "rand_received": rand, "effective_rate": rand / usd_amount,
            "basis_at_close": basis(last["spot"], last["settlement"]), "locked_at_start": first["settlement"]}


fx_rates = pd.read_csv("fx_rates.csv")
curves = pd.read_csv("yield_curves.csv")
futures = pd.read_csv("usdzar_futures.csv")
quote = inheritance_forward(fx_rates, curves, "2026-10-30", "2027-04-30", 4_500_000)
print({k: round(v, 4) for k, v in quote.items()})
result = hedge_result(futures, 1_000_000)
print({k: round(v, 4) for k, v in result.items()})
print("F0 + basis at close:", round(result["locked_at_start"] + result["basis_at_close"], 4))
