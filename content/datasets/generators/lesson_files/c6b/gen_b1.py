"""C6.B1: the Bekker Family Trust's positions, its daily rand returns, and every figure the boss quotes."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

LESSON = ref.ROOT / "content" / "lessons" / "C6" / "C6.B1"
BOND, FACE, GOLD_USD = "VHB050", 60_000_000, 1_500_000


def positions():
    h = ref.client_positions("C021")
    b = ref.bonds().set_index("bond_id").loc[BOND]
    a = ref.bond_analytics(b.coupon_rate, int(b.coupons_per_year), b.maturity_date, b.clean_price, ref.AS_OF)
    units = int(round(GOLD_USD / ref.nav().loc[ref.AS_OF, "KGLD"], -1))
    rows = [(t, "share", c, q, np.nan) for t, c, q in h.itertuples(index=False)]
    rows += [(BOND, "bond", "ZAR", FACE, round(FACE * a["dirty"] / 100, 2)), ("KGLD", "fund", "USD", units, np.nan)]
    return pd.DataFrame(rows, columns=["holding", "kind", "currency", "quantity", "custodian_value"])


def family(pos, base="ZAR"):
    px, fx, nav = ref.prices(), ref.usd_per_unit(), ref.nav()
    br = pd.read_csv(ref.ROOT / "content/datasets/lessons/C6/bond_returns.csv", parse_dates=["date"]).set_index("date")
    in_base = fx.div(fx[base], axis=0)
    levels, returns, values = {}, {}, {}
    for h, k, c, q, cv in pos.itertuples(index=False):
        if k == "bond":
            returns[h] = br[h] if c == base else (1 + br[h]) * (1 + in_base[c].pct_change()) - 1
            values[h] = cv
        else:
            lv = (px[h] if k == "share" else nav[h]) * in_base[c]
            returns[h] = lv.pct_change()
            values[h] = q * lv.iloc[-1]
    R = pd.DataFrame(returns).iloc[1:]
    return R, pd.Series(values)


if __name__ == "__main__":
    pos = positions()
    for part in ("part1", "part2", "part3"):
        (LESSON / part / "files").mkdir(parents=True, exist_ok=True)
        pos.to_csv(LESSON / part / "files" / "bekker_positions.csv", index=False)
    print(pos.tail(3))
    R, V = family(pos)
    w = V / V.sum()
    print("value", round(V.sum(), 2), "weights tail", w.tail(3).round(4).to_dict(), "returns", R.shape, R.isna().sum().sum())
