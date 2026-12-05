"""C8.2 Master: Dev's dataset for Naledi's founder-led screen (master/files/dev_dataset.parquet), and the keys.
Dev started from the vendor's companies (survivors only) and joined the founder data on effective_on."""
import numpy as np, pandas as pd
import c8ref as R
P = R.panel(); F = R.founders()
E = R.state(P, F, "effective_on"); C = R.state(P, F, "published_on")
dev = E[E.survivor][["date", "company_id", "founder_ceo", "founder_stake", "next_return"]].reset_index(drop=True)
dev["founder_ceo"] = dev["founder_ceo"].astype("int64")
dev.to_parquet("out/dev_dataset.parquet", index=False, compression="zstd", compression_level=19)
key = ["date", "company_id"]
m = P[key].merge(dev[key], on=key, how="left", indicator=True)
print("missing rows", (m._merge == "left_only").sum(), "missing companies", P.company_id.nunique() - dev.company_id.nunique())
j = dev.merge(C[key + ["founder_ceo", "founder_stake"]], on=key, suffixes=("", "_pit"))
wrong = ((j.founder_ceo != j.founder_ceo_pit) | (j.founder_stake != j.founder_stake_pit)).sum()
print("wrong founder rows", wrong)
def spread(frame):
    k = frame[frame.founder_ceo.notna()].groupby(["date", "founder_ceo"])["next_return"].mean().unstack()
    d = k[1] - k[0]
    return 12 * d.mean(), R.t_stat(d)
print("dev spread", spread(dev), "repaired", spread(C))
