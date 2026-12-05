import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def option_values(legs, prices):
    """Value at expiry, per share held, of a structure's options at each price."""
    prices = np.asarray(prices, dtype=float)
    total = np.zeros_like(prices)
    for kind, strike, quantity in zip(legs["kind"], legs["strike"], legs["quantity"]):
        pay = np.maximum(prices - strike, 0.0) if kind == "call" else np.maximum(strike - prices, 0.0)
        total = total + quantity * pay
    return total


def net_premium(legs, shares):
    """EUR the family pays today for a structure (negative when it receives)."""
    return float((legs["quantity"] * legs["premium"]).sum() * shares)


def structure_values(term_sheet, shares, prices):
    """Value at expiry in EUR of the shares alone and with each structure, net of premium."""
    prices = np.asarray(prices, dtype=float)
    table = {"unhedged": shares * prices}
    for name, legs in term_sheet.groupby("structure", sort=False):
        table[name] = shares * (prices + option_values(legs, prices)) - net_premium(legs, shares)
    return pd.DataFrame(table, index=pd.Index(prices, name="price"))


def structure_summary(term_sheet, shares):
    """Net premium, floor and cap of each structure; the value is linear between strikes, so its extremes are at zero
    or a strike unless it keeps rising (or falling) above the highest strike."""
    rows = {}
    for name, legs in term_sheet.groupby("structure", sort=False):
        candidates = np.concatenate([[0.0], legs["strike"].to_numpy(dtype=float)])
        values = shares * (candidates + option_values(legs, candidates)) - net_premium(legs, shares)
        slope = 1 + legs.loc[legs["kind"] == "call", "quantity"].sum()
        rows[name] = {"net_premium": net_premium(legs, shares),
                      "floor": float("-inf") if slope < 0 else float(values.min()),
                      "cap": float("inf") if slope > 0 else float(values.max())}
    return pd.DataFrame.from_dict(rows, orient="index")


SHARES, SPOT = 1_500_000, 38.07
sheet = pd.read_csv("term_sheet.csv")
summary = structure_summary(sheet, SHARES)
for name, row in summary.iterrows():
    print(f"{name:15} net premium EUR {row['net_premium']:>13,.0f}  floor {row['floor']:>14,.0f}  cap {row['cap']:>14,.0f}")

prices = np.linspace(0, 80, 321)
values = structure_values(sheet, SHARES, prices)
fig, ax = plt.subplots()
for column in values.columns:
    ax.plot(prices, (values[column] - SHARES * SPOT) / 1e6, label=column)
ax.set_title("Profit at expiry on Isobel Penrose's Halcyon shares, EUR millions")
ax.set_xlabel("Share price in August 2028, EUR")
ax.legend()
plt.show()
