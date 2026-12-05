"""The firm's reviewed dual-listing tools (C8.9 Implement and Apply): parity_discount, zscores, spread_positions."""
import numpy as np
import pandas as pd



def parity_discount(hopl, honv, gbp_usd, eur_usd, ratio=2.0):
    both = pd.concat([hopl, honv, gbp_usd, eur_usd], axis=1, join="inner").dropna().sort_index()
    return np.log(ratio * both.iloc[:, 0] * both.iloc[:, 2]) - np.log(both.iloc[:, 1] * both.iloc[:, 3])


def zscores(discount, window=126):
    return ((discount - discount.rolling(window).mean()) / discount.rolling(window).std()).iloc[window - 1:]


def spread_positions(discount, window=126, entry=2.0, exit=0.5, stop=4.0):
    """+1 (long London, short Amsterdam), -1 or 0 at each close, from the trailing z-score of the discount."""
    position, cooling, out = 0, False, {}
    for day, z in zscores(discount, window).items():
        if cooling and abs(z) < entry:
            cooling = False
        if position == 0 and not cooling:
            if z <= -entry:
                position = 1
            elif z >= entry:
                position = -1
        elif position == 1:
            if z <= -stop:
                position, cooling = 0, True
            elif z >= -exit:
                position = 0
        elif position == -1:
            if z >= stop:
                position, cooling = 0, True
            elif z <= exit:
                position = 0
        out[day] = position
    return pd.Series(out, dtype=float)


