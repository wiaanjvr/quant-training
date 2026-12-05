"""C8.5 data: pairs.csv (Apply) and adviser_pair.csv (Master), purpose-built daily closes on the business days of
v1/finance/commodities.csv (2023-11-01 to 2026-10-30, 783 days).

    backend/sandbox/.venv/bin/python gen_c85.py <out folder>

Illustrative data: each seed is the first date, tried in order, whose sample shows what the series are by
construction (a sample of a random walk can reject a unit root by chance, and a lesson about telling the two apart
should not open with the exception). The conditions are stated beside each search."""
import sys

import numpy as np
import pandas as pd

import tsref

V1 = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
gold = pd.read_csv(f"{V1}/finance/commodities.csv", parse_dates=["date"])
gold = gold[gold["commodity"] == "gold"].set_index("date")["price_usd"]
dates = gold.index
n = len(dates)
lg = np.log(gold.to_numpy())


def dates_from(start):
    day = pd.Timestamp(start)
    while True:
        yield int(day.strftime("%Y%m%d"))
        day += pd.Timedelta(days=1)


# Apply. Selworth Holdings (SELW) owns most of Brackley Engineering (BRKL): its log price is 0.9 times Brackley's plus
# a discount that wanders but returns (AR(1), phi 0.94, half-life about 11 days). Pellbrook Mining (PLBK) is a gold
# miner: its daily log return is 1.5 times gold's plus its own news, which accumulates (no cointegration with gold).
# Condition: every price fails to reject a unit root (DF t above -2.5), SELW and BRKL are cointegrated (Engle-Granger
# t below -4), PLBK and gold are not (above -2.5).
for seed in dates_from("2026-12-05"):
    rng = np.random.default_rng(seed)
    brkl = np.log(18.40) + np.cumsum(rng.normal(0.0003, 0.016, n))
    u = np.zeros(n)
    for t in range(1, n):
        u[t] = 0.94 * u[t - 1] + rng.normal(0, 0.008)
    selw = np.log(11.25) + 0.9 * (brkl - brkl[0]) + u - 0.04
    plbk = np.log(6.80) + 1.5 * (lg - lg[0]) + np.cumsum(rng.normal(0.0, 0.015, n))
    ok = (min(tsref.dickey_fuller(s)[1] for s in (selw, brkl, plbk)) > -2.5
          and tsref.engle_granger(selw, brkl)["t"] < -4 and tsref.engle_granger(plbk, lg)["t"] > -2.5)
    if ok:
        break
print("apply seed", seed)
pairs = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "SELW": np.round(np.exp(selw), 2),
                      "BRKL": np.round(np.exp(brkl), 2), "PLBK": np.round(np.exp(plbk), 3)})
pairs.to_csv(f"{OUT}/pairs.csv", index=False, lineterminator="\n")

# Master. The adviser's pair, Wyvern Haulage (WYVN) and Glenarm Foods (GLNM): independent random walks with drift.
# The adviser found the pair by looking for a high R-squared. Condition: log-level R-squared between 0.945 and 0.955
# (the room was told 0.95), neither price rejects a unit root (DF t above -2.5), Engle-Granger t above -2.5, and daily
# log returns correlated by less than 0.05 in absolute value (they are independent).
for seed in dates_from("2026-12-06"):
    r = np.random.default_rng(seed)
    a = np.log(23.60) + np.cumsum(r.normal(0.0011, 0.015, n))
    b = np.log(41.10) + np.cumsum(r.normal(0.0009, 0.011, n))
    eg = tsref.engle_granger(a, b)
    if (0.945 <= eg["r2"] <= 0.955 and eg["t"] > -2.5 and min(tsref.dickey_fuller(a)[1], tsref.dickey_fuller(b)[1]) > -2.5
            and abs(np.corrcoef(np.diff(a), np.diff(b))[0, 1]) < 0.05):
        break
print("master seed", seed)
adv = pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "WYVN": np.round(np.exp(a), 2), "GLNM": np.round(np.exp(b), 2)})
adv.to_csv(f"{OUT}/adviser_pair.csv", index=False, lineterminator="\n")
