import pandas as pd


def band_positions(premium, window, entry, exit):
    """+1 when the trailing z-score is at or below -entry, -1 at or above entry, back to 0 once |z| <= exit."""
    z = ((premium - premium.rolling(window).mean()) / premium.rolling(window).std()).iloc[window - 1:]
    position, out = 0, {}
    for day, value in z.items():
        if position == 0:
            if value <= -entry:
                position = 1
            elif value >= entry:
                position = -1
        elif abs(value) <= exit:
            position = 0
        out[day] = position
    return pd.Series(out, dtype=float)


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
kgld = funds[funds["fund_id"] == "KGLD"].set_index("date")
premium = kgld["market_price"] / kgld["nav"] - 1
positions = band_positions(premium, 63, 2.0, 0.5)
opened = ((positions != 0) & (positions.shift(1, fill_value=0) == 0)).sum()
print(f"{opened} trades, {(positions != 0).sum()} days in the market")
