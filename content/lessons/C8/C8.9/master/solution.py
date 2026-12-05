"""What could go wrong before the discount converges: every trade's worst moment, the carry, and what was knowable."""
import numpy as np
import pandas as pd

from spreads import parity_discount, spread_positions


def trade_log(discount, positions):
    """One row per trade: entry and exit, side, the discount at entry, exit and its worst, gain, adverse move, days."""
    d = discount.reindex(positions.index)
    rows, open_trade = [], None
    previous = 0.0
    for k, (day, position) in enumerate(positions.items()):
        if open_trade is not None:
            side = open_trade["side"]
            worst = min if side > 0 else max
            open_trade["worst_discount"] = worst(open_trade["worst_discount"], d[day])
            if position != side:
                open_trade.update(exit=day, exit_discount=d[day], days=k - open_trade.pop("_k"))
                rows.append(open_trade)
                open_trade = None
        if open_trade is None and position != 0 and position != previous:
            open_trade = {"entry": day, "exit": pd.NaT, "side": position, "entry_discount": d[day],
                          "exit_discount": np.nan, "worst_discount": d[day], "days": 0, "_k": k}
        previous = position
    if open_trade is not None:
        open_trade.update(exit_discount=d.iloc[-1], days=len(positions) - 1 - open_trade.pop("_k"))
        rows.append(open_trade)
    log = pd.DataFrame(rows, columns=["entry", "exit", "side", "entry_discount", "exit_discount", "worst_discount", "days"])
    log["gain"] = log["side"] * (log["exit_discount"] - log["entry_discount"])
    log["adverse"] = log["side"] * (log["worst_discount"] - log["entry_discount"])
    return log


def df_t(x):
    """Dickey-Fuller t with a constant."""
    x = np.asarray(x, dtype=float)
    X = np.column_stack([np.ones(len(x) - 1), x[:-1]])
    dx = np.diff(x)
    coef = np.linalg.lstsq(X, dx, rcond=None)[0]
    resid = dx - X @ coef
    se = np.sqrt(resid @ resid / (len(dx) - 2) * np.linalg.inv(X.T @ X)[1, 1])
    return float(coef[1] / se)


prices = pd.read_csv("dual_listing.csv", parse_dates=["date"]).set_index("date")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
discount = parity_discount(prices["HOPL"], prices["HONV"], fx["GBP"], fx["EUR"])
log = trade_log(discount, spread_positions(discount))
leverage = 25.0 / 10.0                      # USD 25m a leg against USD 10m of capital
carry_rate = 0.0075 + 0.0050                # borrow fee on the short leg + funding spread on the long, a year
worst = log.loc[log["adverse"].idxmin()]

FINDINGS = {
    "trades": len(log),
    "total_gain": log["gain"].sum(),
    "worst_adverse": worst["adverse"],
    "worst_adverse_on_capital": leverage * worst["adverse"],
    "longest_days": int(log["days"].max()),
    "carry": (log["days"] * carry_rate / 252).sum(),
    "pre_episode_df_t": df_t(discount[discount.index < "2025-10-13"]),
    "free_money": False,
    "explanation": "Every trade made money in the end, but the one open in the autumn of 2025 was 6.8 points against the "
                   "firm at its worst, a 17% loss on capital at this leverage, and before October 2025 the test could not "
                   "even confirm that the discount reverted.",
}

report = f"""# Halvard Ostrand: what could go wrong

## Risks
The rule made {FINDINGS['trades']} trades, gaining {FINDINGS['total_gain']:.4f} in log points of discount in all. The
worst moment came in the trade opened on {worst['entry'].date()} at a discount of {worst['entry_discount']:.4f}: the
discount widened to {worst['worst_discount']:.4f}, {worst['adverse']:.4f} against the position, which at USD 25m a leg on
USD 10m of capital is {FINDINGS['worst_adverse_on_capital']:.4f} of the capital before it came back. Holding the trades
cost about {FINDINGS['carry']:.4f} of one leg in borrow fees and funding. Before the widening began, the Dickey-Fuller t
of the discount was {FINDINGS['pre_episode_df_t']:.2f}, short of the -2.86 needed to say it reverts at all.

## Limitations
One simulated history of 783 days. The discount reverted to its own average, not to parity, and nothing guarantees
either: the equalisation agreement could be changed, a holder could be forced to sell for longer than the firm can
wait, or the short shares could be recalled. Margin calls, a widening beyond this one and costs above 10 bps are not
modelled, and none of this forecasts the next widening.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(log.round(4).to_string())
print(report)
