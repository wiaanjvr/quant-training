"""C6.1 (Volatility): every figure the lesson quotes, from v1/market/index.csv, regimes.csv and v1/environments.

Definitions: docs/briefs/c6_definitions.md section 5 (rolling sample volatility x sqrt(252); EWMA lambda 0.94 seeded
with the first squared return; pandas autocorr). Run with the sandbox interpreter.
"""
from pathlib import Path

import numpy as np
import pandas as pd

D = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1")


def ewma(r, lam=0.94):
    out, var = [], None
    for x in r:
        var = x * x if var is None else lam * var + (1 - lam) * x * x
        out.append(var)
    return pd.Series(np.sqrt(np.array(out) * 252), index=r.index)


def main():
    idx = pd.read_csv(D / "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
    reg = pd.read_csv(D / "market/regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
    r = idx.pct_change().iloc[1:]
    panel = pd.DataFrame({
        "full": r.expanding(2).std() * np.sqrt(252),
        "r21": r.rolling(21).std() * np.sqrt(252),
        "r63": r.rolling(63).std() * np.sqrt(252),
        "r252": r.rolling(252).std() * np.sqrt(252),
        "ewma": ewma(r),
        "ewma97": ewma(r, 0.97),
    })
    print("n returns", len(r), r.index[0].date(), r.index[-1].date())
    for d in ["2025-10-10", "2025-10-13", "2025-10-24", "2025-11-21", "2025-12-11", "2026-01-30"]:
        print(d, (panel.loc[d] * 100).round(2).to_dict())
    spell = r[(reg.reindex(r.index) == "high_volatility") & (r.index >= "2025-10-13") & (r.index <= "2025-12-11")]
    print("spell days", len(spell), "realised vol", round(spell.std() * np.sqrt(252), 4))
    calm = r["2025-07-11":"2025-10-10"]
    print("calm before days", len(calm), "vol", round(calm.std() * np.sqrt(252), 4))
    # first date at or above 20% after the spell starts
    after = panel.loc["2025-10-13":]
    for col in ["ewma", "r21", "r63", "r252", "full"]:
        hit = after.index[after[col] >= 0.20]
        print(col, "first >= 20%:", hit[0].date() if len(hit) else None,
              (np.searchsorted(r.index, hit[0]) - np.searchsorted(r.index, pd.Timestamp("2025-10-13")) + 1) if len(hit) else None)
    # SE of the 63-day figure on the Friday
    s63 = panel.loc["2025-10-10", "r63"]
    print("SE 63-day", round(s63 / np.sqrt(2 * 62), 4), "SE full", round(panel.loc["2025-10-10", "full"] / np.sqrt(2 * (len(r[:"2025-10-10"]) - 1)), 4))
    # autocorrelations
    for name, x in [("r", r), ("r2", r ** 2), ("abs", r.abs())]:
        print(name, [round(x.autocorr(k), 3) for k in range(1, 11)])
    print("band", round(1.96 / np.sqrt(len(r)), 3))
    # log against simple
    lr = np.log1p(r)
    print("vol simple", round(r.std() * np.sqrt(252), 5), "log", round(lr.std() * np.sqrt(252), 5))
    # EWMA weights
    lam = 0.94
    print("half-life", round(np.log(0.5) / np.log(lam), 2), "weight 11 most recent", round(1 - lam ** 11, 4))
    # pandas variants on 2025-10-24
    var_std = r.ewm(alpha=0.06).std() * np.sqrt(252)
    var_adj = np.sqrt(r.pow(2).ewm(alpha=0.06).mean() * 252)
    print("ewm().std on 10-24", round(var_std["2025-10-24"], 4), "adjust=True", round(var_adj["2025-10-24"], 4),
          "firm", round(panel.loc["2025-10-24", "ewma"], 4))
    print("early dates: firm", (panel["ewma"].iloc[:3] * 100).round(2).tolist(), "adjust=True", (var_adj.iloc[:3] * 100).round(2).tolist())
    # centred window look-ahead
    centred = r.rolling(21, center=True).std() * np.sqrt(252)
    print("centred 21 on 2025-10-10", round(centred["2025-10-10"], 4), "trailing", round(panel.loc["2025-10-10", "r21"], 4))
    # weekly
    wk = idx.resample("W-FRI").last().pct_change().dropna()
    print("weekly vol", round(wk.std() * np.sqrt(52), 4), len(wk))
    # environments
    for env in ["regime_change", "high_volatility", "bear", "calm_bull"]:
        m = pd.read_csv(D / f"environments/{env}_market.csv", parse_dates=["date"]).set_index("date")
        er = m["index"].pct_change().iloc[1:]
        print(env, "full vol", round(er.std() * np.sqrt(252), 4), "acf r2 lag1", round((er ** 2).autocorr(1), 3))


if __name__ == "__main__":
    main()
