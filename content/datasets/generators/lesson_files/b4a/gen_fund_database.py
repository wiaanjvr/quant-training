"""Generator for B4.2's fund_database.csv (the vendor's database: surviving funds only) and closed_funds.csv
(the regulator's archive of funds that closed). 300 global equity funds report annual returns for 2016-2025.
Each fund's active return after fees is its skill, -0.010 plus a small N(0, 0.003) spread, plus N(0, 0.05) luck
each year. A fund is closed at the end of the first year in which the sum of its active returns since 2016 is
below -0.10. Seeded; run with --write to write the files."""
import sys
import numpy as np, pandas as pd
from pathlib import Path

SEED = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20261202
rng = np.random.default_rng(SEED)
YEARS = list(range(2016, 2026))
N = 300
bench = np.round(rng.normal(0.08, 0.15, len(YEARS)), 4)
skill = -0.010 + rng.normal(0, 0.003, N)
active = skill[:, None] + rng.normal(0, 0.05, (N, len(YEARS)))
fund = np.round(bench[None, :] + active, 4)
active = fund - bench[None, :]
cum = active.cumsum(axis=1)
below = cum < -0.10
closed_at = np.where(below.any(axis=1), below.argmax(axis=1), -1)
live, dead = [], []
for i in range(N):
    last = len(YEARS) - 1 if closed_at[i] < 0 else closed_at[i]
    rows = [dict(fund_id=f"GEF{i + 1:03d}", year=YEARS[t], fund_return=fund[i, t], benchmark_return=bench[t]) for t in range(last + 1)]
    (live if closed_at[i] < 0 else dead).extend(rows)
db, ar = pd.DataFrame(live), pd.DataFrame(dead)
fa = lambda df: (df.fund_return - df.benchmark_return).groupby(df.fund_id).mean()
dba, ara = fa(db), fa(ar)
alla = pd.concat([dba, ara])
print(SEED, "bench", bench.tolist())
print("live", dba.size, "closed", ara.size, "db avg %.5f pop avg %.5f bias %.5f se %.5f all fund-years TE %.4f mean %.4f" % (
    dba.mean(), alla.mean(), dba.mean() - alla.mean(), alla.std() / np.sqrt(alla.size),
    pd.concat([db, ar]).eval("fund_return - benchmark_return").std(), pd.concat([db, ar]).eval("fund_return - benchmark_return").mean()))
if "--write" in sys.argv:
    L = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/B4/B4.2")
    for sub in ["apply/files", "master/files"]:
        (L / sub).mkdir(parents=True, exist_ok=True)
        db.to_csv(L / sub / "fund_database.csv", index=False, float_format="%.4f")
        ar.to_csv(L / sub / "closed_funds.csv", index=False, float_format="%.4f")
