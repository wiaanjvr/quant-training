"""Every figure in C7.10's prose, questions, dialogue, debriefs and master (run from the repository root)."""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ref)
c7a = ref.c7a


def bs_vec(kind, S, K, T, r, v):
    S = np.asarray(S, float)
    sd = v * np.sqrt(T)
    d1 = (np.log(S / K) + (r + v * v / 2) * T) / sd
    d2 = d1 - sd
    if kind == "call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2), norm.cdf(d1)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1), norm.cdf(d1) - 1


def hedge(times, spots, kind, K, r, v, every=1):
    """Vectorised over rows of spots; the rule of ref.hedge_short."""
    spots = np.atleast_2d(np.asarray(spots, float))
    times = np.asarray(times, float)
    T = times[-1]
    price, held = bs_vec(kind, spots[:, 0], K, T, r, v)
    cash = price - held * spots[:, 0]
    for i in range(1, len(times)):
        cash = cash * math.exp(r * (times[i] - times[i - 1]))
        if i == len(times) - 1:
            break
        if i % every == 0:
            _, new = bs_vec(kind, spots[:, i], K, T - times[i], r, v)
            cash = cash - (new - held) * spots[:, i]
            held = new
    pay = np.maximum(spots[:, -1] - K, 0) if kind == "call" else np.maximum(K - spots[:, -1], 0)
    return cash + held * spots[:, -1] - pay


# consistency with the scalar reference
rng = np.random.default_rng(3)
p = ref.gbm_paths(100.0, 1.0, 0.05, 0.3, 50, 3, rng)
t = np.linspace(0, 1, 51)
assert np.allclose(hedge(t, p, "call", 100, 0.03, 0.3, 5), [ref.hedge_short(t, row, "call", 100, 0.03, 0.3, 5) for row in p])

S, T, r, v, mu = 1139.57, 364 / 365, 0.033952, 0.2659, 0.06
paths = ref.gbm_paths(S, T, mu, v, 252, 2000, np.random.default_rng(20261201))
times = np.linspace(0, T, 253)
prem = ref.bs("call", S, 1140.0, T, r, v)
print("ATM call premium", prem, "vega", ref.greeks("call", S, 1140.0, T, r, v)["vega"])
for k in (1, 5, 21):
    e = hedge(times, paths, "call", 1140.0, r, v, k)
    print(f"every {k:2d}: mean {e.mean():8.3f} std {e.std(ddof=1):8.3f} std/premium {e.std(ddof=1) / prem:.4f} "
          f"DK approx {math.sqrt(math.pi / 4) * ref.greeks('call', S, 1140.0, T, r, v)['vega'] * v / math.sqrt(252 / k) / prem:.4f}")

# real paths: first calendar year of two environments, a short 90% put at last year's 21.90% vol
for env in ("calm_bull", "high_volatility"):
    m = pd.read_csv(f"content/datasets/v1/environments/{env}_market.csv")
    m = m[(m.date >= "2023-11-01") & (m.date <= "2024-10-31")]
    tt = np.array([(pd.Timestamp(d) - pd.Timestamp("2023-11-01")).days / 365 for d in m.date])
    s = m["index"].to_numpy()
    K = 0.9 * s[0]
    lr = np.diff(np.log(s))
    err = hedge(tt, s, "put", K, 0.043636, 0.2190, 1)[0]
    pr = ref.bs("put", s[0], K, tt[-1], 0.043636, 0.2190)
    print(env, "rows", len(s), "T", tt[-1], "realised", lr.std(ddof=1) * math.sqrt(252), "premium", pr, "error", err,
          "error/premium", err / pr, "weekly", hedge(tt, s, "put", K, 0.043636, 0.2190, 5)[0])

# duration hedge (master): VHB035 face 8m against VHB033, rate-shock USD moves
tab = c7a.bond_table().set_index("bond_id")
for b in ("VHB035", "VHB033", "VHB038"):
    row = tab.loc[b]
    print(b, "dirty", row.dirty, "ytm", row.ytm, "mod", row["mod"], "dv01/100", row["mod"] * row.dirty * 1e-4, "maturity", row.maturity)
rs = pd.read_csv("content/datasets/v1/environments/rate_shock_market.csv").set_index("date")
d2 = rs.loc["2024-11-06", "yield_usd_2y"] - rs.loc["2024-08-07", "yield_usd_2y"]
d10 = rs.loc["2024-11-06", "yield_usd_10y"] - rs.loc["2024-08-07", "yield_usd_10y"]
print("USD moves 2y", d2, "10y", d10)

# master FINDINGS (C7.10): VHB035 8m face hedged with VHB033 / VHB038, put protection on USD 12m
def state(b):
    row = tab.loc[b]
    t, cf, w, acc = c7a.bond_flows(row.coupon, int(row.f), row.maturity, c7a.SETTLE)
    return t, cf, row.ytm, row.dirty, int(row.f)


def change(holdings, m2, m10):
    tot = 0.0
    for b, face in holdings.items():
        t, cf, y, dirty, f = state(b)
        mv = m2 + min(max((t[-1] - 2) / 8, 0), 1) * (m10 - m2)
        tot += face / 100 * (c7a.dirty_from_yield(y + mv, t, cf, f) - dirty)
    return tot


dv = {b: tab.loc[b, "mod"] * tab.loc[b, "dirty"] * 1e-4 for b in ("VHB035", "VHB033", "VHB038")}
f29, f56 = 8e6 * dv["VHB035"] / dv["VHB033"], 8e6 * dv["VHB035"] / dv["VHB038"]
pos = {"VHB035": 8e6}
print("faces", f29, f56, "shock unhedged", change(pos, d2, d10), "hedged 2029", change({**pos, "VHB033": -f29}, d2, d10),
      "hedged 2056", change({**pos, "VHB038": -f56}, d2, d10), "parallel 2029", change({**pos, "VHB033": -f29}, 0.01, 0.01))
units = 12e6 / 1139.57
print("put cost", units * 68.37, "loss hedged -25%", units * (0.75 * 1139.57 - 1139.57 + (1026 - 0.75 * 1139.57) - 68.37))
