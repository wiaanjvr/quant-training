"""C5.8 (Rebalancing): every figure the lesson quotes. The four model portfolios with three years of history, daily NAV
returns 2023-11-02 to 2026-10-30, 10 bp per unit of turnover, the firm's reference rules (c5_definitions.md section 10;
the decisions here are fed to qcheck.backtest). Bootstrap figures come from c58_truth.py."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[5] / "backend/sandbox"))
from qcheck import backtest  # noqa: E402

from c5b_common import D  # noqa: E402

nav = pd.read_csv(D / "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
MODELS = {"cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10},
          "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}}
POLICIES = {"monthly": {"kind": "calendar", "every": "M"}, "quarterly": {"kind": "calendar", "every": "Q"},
            "annual": {"kind": "calendar", "every": "Y"},
            "band 2% to target": {"kind": "band", "band": 0.02, "to": "target"},
            "band 5% to target": {"kind": "band", "band": 0.05, "to": "target"},
            "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
            "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"}}
exec(open(__import__("pathlib").Path(__file__).with_name("ref58_block.py")).read())

bal = pd.Series(MODELS["balanced"])
R = nav[list(bal.index)].pct_change().iloc[1:]
held = (1 + R).cumprod() * bal
share = held.div(held.sum(axis=1), axis=0)
print("balanced left alone: MWEI from 0.55 to", share["MWEI"].iloc[-1].round(4), "max", share["MWEI"].max().round(4),
      "on", share["MWEI"].idxmax().date(), "largest deviation", (share - bal).abs().max(axis=1).max().round(4))
rows = []
for name, t in MODELS.items():
    t = pd.Series(t)
    Rm = nav[list(t.index)].pct_change().iloc[1:]
    for pn, policy in POLICIES.items():
        m = reference_measures(reference_simulation(Rm, t, policy, 10), Rm, t)
        rows.append((name, pn, m["cost"] * 1e4, m["tracking_error"], m["trades"], m["turnover"], m["cost"] + 2 * m["tracking_error"] ** 2))
df = pd.DataFrame(rows, columns=["model", "policy", "cost_bp", "te", "trades", "turnover", "loss"])
pd.set_option("display.width", 200)
print(df[df.model == "balanced"].round(6).to_string())
print("average loss by policy:", df.groupby("policy")["loss"].mean().sort_values().round(8).to_dict())
print("5% band to edge, tracking error by model:", df[df.policy == "band 5% to edge"].set_index("model")["te"].round(5).to_dict())
