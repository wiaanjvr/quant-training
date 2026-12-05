"""C6.2 (Maximum drawdown): the five model portfolios' daily values, and every figure the lesson quotes.

Writes `model_values.csv` (date, cautious, income, balanced, growth, flagship): each model's value in USD, starting at
100 on 2023-11-01 (income on 2026-02-02, empty before), built from the NAVs in v1/finance/fund_prices.csv with the
C4 weights (c4_definitions.md section 3), rebalanced to target at the close of the last business day of each month,
drifting in between: net of fund charges, gross of the firm's advisory fee. The build is B4.1's
(b4a/gen_model_portfolios.py) with the flagship added, and it is cross-checked against qcheck.backtest.
Copies go to the lesson's files/ and every challenge's files/. Run with the sandbox interpreter.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training")
D = ROOT / "content/datasets/v1"
LESSON = ROOT / "content/lessons/C6/C6.2"
sys.path.insert(0, str(ROOT / "backend/sandbox"))
from qcheck import backtest  # noqa: E402

MODELS = {"cautious": ({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "2023-11-01"),
          "income": ({"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05}, "2026-02-02"),
          "balanced": ({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
          "growth": ({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "2023-11-01"),
          "flagship": ({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01")}


def build():
    nav = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id",
                                                                                 values="nav")
    fr = nav.pct_change()
    dates = nav.index
    month_end = set(pd.Series(dates, index=dates).resample("ME").last().tolist())
    out = {}
    for name, (w, launch) in MODELS.items():
        funds = list(w)
        weights = np.array([w[f] for f in funds])
        vals, value, hold = [], None, None
        for d, date in enumerate(dates):
            if date < pd.Timestamp(launch):
                vals.append(np.nan)
                continue
            if value is None:
                value = 100.0
                hold = value * weights
            else:
                hold = hold * (1 + fr[funds].iloc[d].to_numpy())
                value = hold.sum()
                if date in month_end:
                    hold = value * weights
            vals.append(value)
        out[name] = vals
        # cross-check with the reference backtest: targets decided at the launch close and every month end after it
        decisions = [pd.Timestamp(launch)] + sorted(m for m in month_end if m >= pd.Timestamp(launch))
        targets = pd.DataFrame([w] * len(decisions), index=decisions)
        r = fr.loc[fr.index > pd.Timestamp(launch), funds]
        bt = backtest(targets, r)
        ref = 100 * (1 + bt["gross"]).cumprod()
        mine = pd.Series(vals, index=dates).loc[r.index]
        assert np.allclose(ref.to_numpy(), mine.to_numpy(), rtol=1e-10), name
    df = pd.DataFrame(out, index=dates).round(4)
    df.index.name = "date"
    return df


def episodes(values):
    v = values.dropna()
    dd = v / v.cummax() - 1
    rows, i, n = [], 0, len(v)
    while i < n:
        if dd.iloc[i] < 0:
            j = i
            while j < n and dd.iloc[j] < 0:
                j += 1
            seg = dd.iloc[i:j]
            trough = int(np.argmin(seg.to_numpy())) + i
            rows.append({"peak": v.index[i - 1].date(), "trough": v.index[trough].date(),
                         "recovery": v.index[j].date() if j < n else None, "depth": round(float(dd.iloc[trough]), 4),
                         "decline": trough - (i - 1), "recovery_days": (j - trough) if j < n else None,
                         "duration": (j - (i - 1)) if j < n else (n - 1 - (i - 1)), "ongoing": j >= n})
            i = j
        else:
            i += 1
    return pd.DataFrame(rows)


def main(write=True):
    df = build()
    if write:
        for sub in ["files", "implement/files", "apply/files", "master/files"]:
            (LESSON / sub).mkdir(parents=True, exist_ok=True)
            df.to_csv(LESSON / sub / "model_values.csv", float_format="%.4f")
    pd.set_option("display.width", 200)
    for name in MODELS:
        e = episodes(df[name])
        print(f"== {name}: {len(e)} episodes, record {df[name].count()} values")
        print(e.sort_values("depth").head(3).to_string())
        print("   longest:", e.sort_values("duration", ascending=False).head(1).to_string(header=False))
    r = df.pct_change()
    for name in MODELS:
        x = r[name].dropna()
        print(name, "ann mean", round(x.mean() * 252, 4), "vol", round(x.std() * np.sqrt(252), 4),
              "sharpe(raw)", round(x.mean() / x.std() * np.sqrt(252), 3), "n", len(x))


if __name__ == "__main__":
    main(write="--no-write" not in sys.argv)
