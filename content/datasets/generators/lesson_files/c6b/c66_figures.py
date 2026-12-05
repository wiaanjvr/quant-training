"""Every figure quoted in C6.6's prose, questions, explore insights and acceptance lines."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from gen_c66 import build, positions  # noqa: E402

F = ref.asset_factors()[["EQUITY", "BOND", "GOLD"]]

# Implement's demo: the four funds at the flagship's weights
nav = ref.nav()[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
m = ref.factor_model(nav, F)
flag = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
t, s = ref.attribution(flag, nav.cov() * 252)
fac, fs, bp = ref.factor_attribution(flag, m)
print("FUNDS loadings\n", m["loadings"].round(4), "\nR2", m["r_squared"].round(4).to_dict(), "specific vol", np.sqrt(m["specific"]).round(4).to_dict())
print("flagship sample", round(s, 4), "model", round(fs, 4), "shares", t["share"].round(4).to_dict())
print("factor comps", fac.round(5).to_dict(), "factor shares", (fac / fs).round(4).to_dict(), "bp", bp.round(4).to_dict())

pos = positions()
R, values = build(pos)
w = values / values.sum()
m = ref.factor_model(R, F)
S = R.cov() * 252
table, sig = ref.attribution(w, S)
mt, msig = ref.attribution(w, ref.model_cov(m))
fac, fsig, bp = ref.factor_attribution(w, m)
print("\nREYES-MONTOYA value", round(values.sum(), 2), "n holdings", len(w))
print("by kind", w.groupby(pos.set_index("holding")["kind"]).sum().round(4).to_dict())
print("sample", round(sig, 6), "model", round(msig, 6), "eq exposure", round(bp["EQUITY"], 6))
print("factor comps", fac.round(6).to_dict())
print("factor shares", (fac / fsig).round(6).to_dict())
print(table.round(5).sort_values("component", ascending=False).to_string())
print("marginal ranking", table["marginal"].sort_values(ascending=False).round(4).head(5).to_dict())
top3 = table["component"].nlargest(3)
print("top3", list(top3.index), round(top3.sum() / sig, 6), round(w[top3.index].sum(), 6))
top5 = table["component"].nlargest(5)
print("top5 share", round(top5.sum() / sig, 4))
eq_w = w[pos.set_index("holding")["kind"] == "share"].sum() + w["MWEI"]
print("money in equities", round(eq_w, 4))

# stressed days: bear and high volatility (C4.3's stress set)
reg = pd.read_csv(ref.V1 / "market" / "regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
stress = reg.reindex(R.index).isin(["bear", "high_volatility"])
calm = reg.reindex(R.index).eq("calm")
for label, mask in (("stress", stress), ("calm", calm)):
    ms = ref.factor_model(R[mask], F[F.index.isin(R.index[mask])])
    f2, s2, b2 = ref.factor_attribution(w, ms)
    t2, sg2 = ref.attribution(w, R[mask].cov() * 252)
    print(label, "days", int(mask.sum()), "sample", round(sg2, 4), "model", round(s2, 4), "EQUITY share", round(f2["EQUITY"] / s2, 4),
          "specific share", round(f2["specific"] / s2, 4), "top3", list(t2["component"].nlargest(3).index))

# the switch: all of CRA and HLD into SGBE
dw = pd.Series(0.0, index=w.index)
for name in ("CRA", "HLD"):
    dw[name] -= w[name]
    dw["SGBE"] += w[name]
w2 = w + dw
new = math.sqrt(w2 @ S @ w2)
print("switch predicted", round(float(table["marginal"] @ dw), 6), "actual", round(new - sig, 6), "new vol", round(new, 6))
f3, s3, _ = ref.factor_attribution(w2, m)
print("after: model vol", round(s3, 4), "EQUITY share", round(f3["EQUITY"] / s3, 4), "specific", round(f3["specific"] / s3, 4))
# a 1% switch from each share into SGBE: which cuts most
small = {h: float(table.loc[h, "marginal"] - table.loc["SGBE", "marginal"]) * 0.01 for h in w.index if h != "SGBE"}
print("1% into SGBE, best", sorted(small.items(), key=lambda kv: -kv[1])[:4])
# t-stat of HLD's BOND loading (classical)
data = pd.concat([R["HLD"], F], axis=1).dropna()
X = np.column_stack([np.ones(len(data)), data[["EQUITY", "BOND", "GOLD"]].to_numpy()])
y = data["HLD"].to_numpy()
b = np.linalg.solve(X.T @ X, X.T @ y)
e = y - X @ b
se = np.sqrt(np.diag(e @ e / (len(y) - 4) * np.linalg.inv(X.T @ X)))
print("HLD loadings", b.round(4), "t", (b / se).round(2))
# sum of weighted vols (diversification ratio)
print("weighted vol sum", round(float(w @ np.sqrt(np.diag(S))), 4), "ratio", round(float(w @ np.sqrt(np.diag(S))) / sig, 3))
# after the switch, on the stressed days (the Master's u2)
S_st = R[stress].cov() * 252
print("after the switch, stressed-day volatility", round(math.sqrt(w2 @ S_st @ w2), 4))
