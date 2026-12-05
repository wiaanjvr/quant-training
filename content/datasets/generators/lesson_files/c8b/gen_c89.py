"""C8.9: Halvard Ostrand, a dual-listed company. One Halvard Ostrand NV share (Amsterdam, EUR, HONV) carries the same
economic rights as two Halvard Ostrand plc shares (London, GBP, HOPL): the equalisation ratio is 2. Both lines are
simulated on the v1 calendar with the v1 exchange rates (USD per unit), seed 20261213:

    v_t   log USD value of one NV share: random walk, drift 0.0002 a day, normal shocks sd 0.014
    u_t   log discount of the plc line to parity: AR(1) around -0.06 with phi 0.97 and shocks sd 0.006, plus a widening
          of -0.0075 a day for 35 business days from 2025-10-13 (the autumn sell-off, when London holders were forced
          sellers), after which it reverts at the same speed
    HONV  = exp(v_t + e1) / EURUSD, HOPL = exp(v_t + u_t + e2) / 2 / GBPUSD, e1 and e2 normal with sd 0.002 (quotes),
          rounded to cents and pence

Writes out/dual_listing.csv (date, HOPL, HONV). Copy it into the C8.9 folders that use it.
"""
import numpy as np
import pandas as pd

import c8bref as ref

SEED = 20261213


def build():
    rng = np.random.default_rng(SEED)
    fx = pd.read_csv(ref.V1 / "market" / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    dates = fx.index
    n = len(dates)
    v = np.log(80.0) + np.cumsum(np.r_[0.0, 0.0002 + 0.014 * rng.standard_normal(n - 1)])
    u = np.empty(n)
    u[0] = -0.06
    start = dates.get_loc(pd.Timestamp("2025-10-13"))
    for t in range(1, n):
        shock = -0.0075 if start <= t < start + 35 else 0.0
        u[t] = -0.06 + 0.97 * (u[t - 1] + 0.06) + 0.006 * rng.standard_normal() + shock
    e1, e2 = 0.002 * rng.standard_normal(n), 0.002 * rng.standard_normal(n)
    honv = np.exp(v + e1) / fx["EUR"].to_numpy()
    hopl = np.exp(v + u + e2) / 2 / fx["GBP"].to_numpy()
    return pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "HOPL": np.round(hopl, 2), "HONV": np.round(honv, 2)})


if __name__ == "__main__":
    out = build()
    (ref.HERE / "out").mkdir(exist_ok=True)
    out.to_csv(ref.HERE / "out" / "dual_listing.csv", index=False)
    fx = pd.read_csv(ref.V1 / "market" / "fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
    d = pd.to_datetime(out["date"])
    disc = np.log(2 * out["HOPL"].to_numpy() * fx.loc[d, "GBP"].to_numpy()) - np.log(out["HONV"].to_numpy() * fx.loc[d, "EUR"].to_numpy())
    s = pd.Series(disc, index=d)
    print(out.head(), out.tail(3))
    print("discount mean", s.mean(), "min", s.min(), s.idxmin().date(), "max", s.max())
    print(s.resample("QE").mean().round(4))
