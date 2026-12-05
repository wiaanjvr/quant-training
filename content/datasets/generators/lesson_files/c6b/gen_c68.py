"""C6.8: bond_returns.csv (every bond's daily local total return, C4 section 12's BOND rule at its own maturity and its
spread today), rating_pd.csv, the Farrington family's positions, and every figure the lesson quotes."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402

LESSON = ref.ROOT / "content" / "lessons" / "C6" / "C6.8"
BOND_RETURNS = ref.ROOT / "content" / "datasets" / "lessons" / "C6" / "bond_returns.csv"
FACE = {"VHB061": 14_000_000, "VHB062": 10_000_000}


def bond_returns():
    b = ref.bonds()
    c = ref.curves()
    days = sorted(c["date"].unique())
    by_day = {d: c[c["date"] == d] for d in days}
    out = {}
    for r in b.itertuples():
        today = ref.bond_analytics(r.coupon_rate, r.coupons_per_year, r.maturity_date, r.clean_price, ref.AS_OF)
        spread = today["ytm"] - ref.par_yield(by_day[pd.Timestamp(ref.AS_OF)], r.currency, today["maturity"])
        y, D = {}, {}
        for d in days:
            if d < pd.Timestamp(r.issue_date):
                continue
            t, cf, w, acc = ref.bond_cashflows(r.coupon_rate, r.coupons_per_year, r.maturity_date, d.date().isoformat())
            yy = ref.par_yield(by_day[d], r.currency, float(t[-1])) + spread
            f = r.coupons_per_year
            pv = cf * (1 + yy / f) ** (-f * t)
            y[d], D[d] = yy, float(np.sum(t * pv) / pv.sum() / (1 + yy / f))
        s_y, s_D = pd.Series(y), pd.Series(D)
        out[r.bond_id] = (s_y.shift(1) / 252 - s_D.shift(1) * s_y.diff()).iloc[1:]
    return pd.DataFrame(out).reindex(pd.DatetimeIndex(days[1:]))


def positions():
    h = ref.client_positions("C032")
    shares = pd.DataFrame({"holding": h["ticker"], "kind": "share", "currency": h["currency"], "quantity": h["quantity"]})
    bonds = pd.DataFrame({"holding": list(FACE), "kind": "bond", "currency": "ZAR", "quantity": list(FACE.values())})
    return pd.concat([shares, bonds], ignore_index=True)


if __name__ == "__main__":
    BOND_RETURNS.parent.mkdir(parents=True, exist_ok=True)
    br = bond_returns()
    br.round(12).to_csv(BOND_RETURNS, index_label="date")
    print("bond_returns", br.shape, br[list(FACE)].describe().round(5))
    pos = positions()
    pd_table = pd.DataFrame({"rating": list(ref.RATING_PD), "pd_1y": list(ref.RATING_PD.values())})
    for part in ("", "implement", "apply", "master"):
        folder = LESSON / part / "files" if part else LESSON / "files"
        folder.mkdir(parents=True, exist_ok=True)
        pd_table.to_csv(folder / "rating_pd.csv", index=False)
        if part != "implement":
            pos.to_csv(folder / "farrington_positions.csv", index=False)
    print(pos)
