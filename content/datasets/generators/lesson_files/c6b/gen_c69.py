"""C6.9: the Iyer Family Trust's positions (21 shares, three dollar bonds, gold) and every figure the lesson quotes."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

LESSON = ref.ROOT / "content" / "lessons" / "C6" / "C6.9"
BONDS = {"VHB035": 1_500_000, "VHB046": 700_000, "VHB042": 400_000}
GOLD_USD = 600_000


def positions():
    h = ref.client_positions("C025")
    shares = pd.DataFrame({"holding": h["ticker"], "kind": "share", "currency": h["currency"], "quantity": h["quantity"]})
    bonds = pd.DataFrame({"holding": list(BONDS), "kind": "bond", "currency": "USD", "quantity": list(BONDS.values())})
    units = int(round(GOLD_USD / ref.nav().loc[ref.AS_OF, "KGLD"], -1))
    gold = pd.DataFrame({"holding": ["KGLD"], "kind": "fund", "currency": ["USD"], "quantity": [units]})
    return pd.concat([shares, bonds, gold], ignore_index=True)


def book(pos):
    """Today's values in USD, bond analytics, betas, and the sensitivity vector."""
    px, fx = ref.prices(), ref.usd_per_unit()
    b = ref.bonds().set_index("bond_id")
    values, risk = {}, {}
    for h, kind, c, q in pos[["holding", "kind", "currency", "quantity"]].itertuples(index=False):
        if kind == "share":
            values[h] = q * px.loc[ref.AS_OF, h] * fx.loc[ref.AS_OF, c]
        elif kind == "bond":
            r = b.loc[h]
            risk[h] = ref.bond_analytics(r.coupon_rate, int(r.coupons_per_year), r.maturity_date, r.clean_price, ref.AS_OF)
            risk[h]["rating"] = r.rating
            values[h] = q * risk[h]["dirty"] / 100
        else:
            values[h] = q * ref.nav().loc[ref.AS_OF, h]
    values = pd.Series(values)
    shares = pos[pos["kind"] == "share"]["holding"].tolist()
    beta = ref.betas(px[shares].pct_change().iloc[1:], ref.index_returns())
    return values, risk, beta


if __name__ == "__main__":
    pos = positions()
    for part in ("", "apply", "master"):
        folder = LESSON / part / "files" if part else LESSON / "files"
        folder.mkdir(parents=True, exist_ok=True)
        pos.to_csv(folder / "iyer_positions.csv", index=False)
    print(pos)
