import numpy as np
import pandas as pd

from qcheck import check, expect

_P = pd.read_parquet("panel.parquet")
_F = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")


def _spread(panel, weight):
    rows = []
    for _, m in panel.dropna(subset=["bm", "next_return"]).groupby("date"):
        lo, hi = m["bm"].quantile(0.3), m["bm"].quantile(0.7)
        legs = []
        for part in (m[m["bm"] >= hi], m[m["bm"] <= lo]):
            w = part["mcap"].to_numpy() if weight == "value" else np.ones(len(part))
            legs.append((part["next_return"].to_numpy() * w).sum() / w.sum())
        rows.append(legs[0] - legs[1])
    return 12 * np.mean(rows)


EQUAL = _spread(_P, "equal")
SURVIVOR = _spread(_P[_P["survivor"]], "equal")
_hml = _F["HML"].dropna()
_h = len(_hml) // 2


@check("equal_premium computed")
def e1(s):
    expect.close(s.var("equal_premium"), EQUAL, tol=1e-6, what="equal_premium")


@check("survivor_premium computed")
def e2(s):
    expect.close(s.var("survivor_premium"), SURVIVOR, tol=1e-6, what="survivor_premium")


@check("smb_hml_corr and vif computed")
def e3(s):
    corr = _F["SMB"].corr(_F["HML"])
    expect.close(s.var("smb_hml_corr"), corr, tol=1e-6, what="smb_hml_corr")
    expect.close(s.var("vif"), 1 / (1 - corr ** 2), tol=1e-6, what="vif")


@check("first_half and second_half computed")
def e4(s):
    expect.close(s.var("first_half"), 12 * _hml.iloc[:_h].mean(), tol=1e-6, what="first_half")
    expect.close(s.var("second_half"), 12 * _hml.iloc[_h:].mean(), tol=1e-6, what="second_half")
