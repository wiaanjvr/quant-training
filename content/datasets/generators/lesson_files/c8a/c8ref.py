"""Reference implementations of docs/briefs/c8_definitions.md on the shipped panels, for prose figures and keys.
Independent of the player-facing solutions."""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[2] / "v1"


def panel(name="research_panel.parquet"):
    return pd.read_parquet(HERE / "out" / name)


def founders():
    return pd.read_csv(V1 / "research" / "founders.csv", parse_dates=["effective_on", "published_on"])


def state(frame, f, on="published_on"):
    """Founder state in force at each row's date: latest effective_on among rows with `on` <= date (loop over dates)."""
    out = []
    for d in sorted(frame["date"].unique()):
        known = f[f[on] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        out.append(known.assign(date=d)[["date", "company_id", "founder_ceo", "founder_stake"]])
    return frame.merge(pd.concat(out), on=["date", "company_id"], how="left")


def winsorise(x, lo=0.01, hi=0.99):
    return x.clip(x.quantile(lo), x.quantile(hi))


def founder_score(frame, column="founder_stake"):
    fam = frame[frame[column] > 0].copy()
    fam["w"] = fam.groupby("date")[column].transform(winsorise)
    g = fam.groupby(["date", "sector"])["w"]
    fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
    return fam["score"].reindex(frame.index)


def ic_series(frame, score):
    d = frame[frame[score].notna() & frame["next_return"].notna()]
    return d.groupby("date").apply(lambda g: g[score].corr(g["next_return"], method="spearman"), include_groups=False)


def t_stat(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def nw_t(x, lags=3):
    x = pd.Series(x).dropna().to_numpy(float)
    e = x - x.mean()
    n = len(x)
    s = e @ e / n
    for l in range(1, lags + 1):
        s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean() / np.sqrt(s / n)


def quintiles(frame, score):
    d = frame[frame[score].notna() & frame["next_return"].notna()].copy()
    d["q"] = d.groupby("date")[score].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    return d


def spread(frame, score, earned=True):
    d = quintiles(frame, score)
    legs = d.groupby(["date", "q"])["next_return"].mean().unstack()
    out = legs[5] - legs[1]
    if earned:
        dates = sorted(frame["date"].unique())
        nxt = dict(zip(dates[:-1], dates[1:]))
        nxt[dates[-1]] = pd.Timestamp("2026-10-30")
        out.index = out.index.map(nxt)
    return out


def zscore(x):
    x = winsorise(x)
    return (x - x.mean()) / x.std(ddof=1)


def neutralise(frame, score, controls=("size", "value", "quality")):
    f = frame.assign(size=np.log(frame["mcap"]), value=np.log(frame["bm"]), quality=frame["roe"], momentum=frame["mom"])
    out = pd.Series(np.nan, index=frame.index)
    for d, g in f[f[score].notna()].groupby("date"):
        g = g.dropna(subset=list(controls))
        if len(g) < 50:
            continue
        X = np.column_stack([np.ones(len(g))] + [zscore(g[k]).to_numpy() for k in controls])
        y = g[score].to_numpy()
        out.loc[g.index] = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    return out


def fama_macbeth(frame, score, controls=("size", "value", "quality")):
    f = frame.assign(size=np.log(frame["mcap"]), value=np.log(frame["bm"]), quality=frame["roe"], momentum=frame["mom"])
    coefs = {}
    for d, g in f[f[score].notna() & f["next_return"].notna()].groupby("date"):
        g = g.dropna(subset=list(controls))
        if len(g) < 50:
            continue
        X = np.column_stack([np.ones(len(g)), g[score].to_numpy()] + [zscore(g[k]).to_numpy() for k in controls])
        coefs[d] = np.linalg.lstsq(X, g["next_return"].to_numpy(), rcond=None)[0][1]
    return pd.Series(coefs)
