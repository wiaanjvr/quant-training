"""Build v1/research/founders.csv: who founded the screening universe's companies, whether the founder still runs
each one, and how much the founding family owns, point in time.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_founders.py [--measure-only] [--seed N]

Reads ``v1/screening/screening.db`` (read-only) and the delisting fates and company stories recorded in
``v1/screening/manifest.json``. Writes ``v1/research/founders.csv`` and adds its entry (``files`` and a ``founders``
section with the measured traps) to ``v1/research/manifest.json``, leaving every other entry as it is. Never changes
``vendor_prices.csv``, ``vendor_fundamentals.csv`` or ``screening.db``.

No dataset records founders, so this one is invented, from characteristics and fate only. Nothing here looks at a
company's future returns. The rules:

* Founder-led at the start. For each company, the chance that its founder is chief executive on 31 December 2020
  (or on its listing day, for the 122 companies that list later) is a logistic function of its sector (technology
  and healthcare highest; utilities, real estate and financials lowest), its size (log of its first reported
  revenue in USD: smaller is likelier), its age (years listed: younger is likelier) and its fate (a company that
  later fails is likelier to be founder-led). A share of the other companies still has a founding family that owns
  shares without running the company.
* The family's stake. Drawn at the start, larger for smaller and younger companies. At each year end the family
  trades on what it can see then: it buys after the shares have fallen over the year and sells into strength
  (the change is minus 0.6 times the calendar-year USD return, as a share of the stake, plus noise and a slow
  drift down), except that a family whose company lost money over the fiscal year does not buy: it sells.
  The year-end stake is published in the annual report, on the day the company's fourth-quarter filing was first
  published; no annual report, no row.
* Founders stepping down. Each year a founder-led company's founder steps down with probability 0.04. A founder of a
  company that later fails steps down, with probability 0.7, between 4 and 12 months before the delisting. A step
  down is published late: in the next annual report, or in the delisting notice if the company delists first; if
  neither has happened by 2026-10-30 the row is not in the delivery.

Each row of founders.csv is the company's full state (founder_ceo and founder_stake) from ``effective_on`` (the day
it became true: the event, or the year end an annual report describes), known to the firm from ``published_on``.
On a date d, the state in force is the row with the latest ``effective_on`` among the company's rows with
``published_on <= d``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261202
V1 = Path(__file__).resolve().parent.parent / "v1"
DB = V1 / "screening" / "screening.db"
OUT = V1 / "research"
START = pd.Timestamp("2020-12-31")
DELIVERY = pd.Timestamp("2026-10-30")

SECTOR_LOGIT = {"Technology": 1.3, "Healthcare": 0.7, "Consumer Discretionary": 0.3, "Industrials": 0.0,
                "Consumer Staples": -0.3, "Energy": -0.5, "Materials": -0.5, "Real Estate": -0.9,
                "Financials": -0.9, "Utilities": -1.5}
PARAMS = dict(base=-1.3, size=-0.6, age=-0.04, failed=1.0, family_without_founder=0.25, step_down=0.04,
              failed_step_down=0.7, trade_on_return=-1.0, drift=-0.02, noise=0.08)


# --------------------------------------------------------------------------------------
# Reading the clean data
# --------------------------------------------------------------------------------------


def load():
    with sqlite3.connect(f"file:{DB}?mode=ro", uri=True) as con:
        companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"]).set_index("company_id")
        filings = pd.read_sql("SELECT * FROM filings", con, parse_dates=["period_end", "published_on"])
        prices = pd.read_sql("SELECT * FROM prices", con, parse_dates=["date"])
        fx = pd.read_sql("SELECT * FROM fx_rates", con, parse_dates=["date"])
    manifest = json.loads((V1 / "screening" / "manifest.json").read_text())
    fate = {ticker: f for ticker, _, f in manifest["defects"]["delisted"]["rows"]}
    companies["fate"] = companies["ticker"].map(fate).fillna("listed")
    fxw = fx.pivot(index="date", columns="currency", values="usd_per_unit")
    fxw["USD"] = 1.0
    local = prices.pivot(index="date", columns="company_id", values="close").sort_index()
    rate = fxw.reindex(local.index)[companies["listing_currency"].reindex(local.columns).to_numpy()].to_numpy()
    closes = pd.DataFrame(local.to_numpy() * rate, index=local.index, columns=local.columns)
    return companies, filings, closes, fxw


def month_ends(closes):
    d = closes.index.to_series()
    return pd.DatetimeIndex(d.groupby([d.index.year, d.index.month]).max().to_numpy())


# --------------------------------------------------------------------------------------
# The founders file
# --------------------------------------------------------------------------------------


def build(companies, filings, closes, seed=SEED, p=PARAMS):
    rng = np.random.default_rng(seed)
    first = filings.sort_values(["company_id", "published_on", "filing_id"]).groupby("company_id").head(1).set_index("company_id")
    rate0 = {"USD": 1.0, "GBP": 1.37, "EUR": 1.22, "ZAR": 0.068}  # early-2021 levels, for sizing only
    revenue = (first["revenue_m"].clip(lower=1.0) * companies["reporting_currency"].map(rate0)).reindex(companies.index)
    size = np.log(revenue.clip(lower=1.0))
    size = (size - size.mean()) / size.std()
    start = companies["listed_on"].where(companies["listed_on"] > START, START)
    age = ((start - companies["listed_on"]).dt.days / 365.25)
    logit = (p["base"] + companies["sector"].map(SECTOR_LOGIT) + p["size"] * size + p["age"] * (age - 20)
             + p["failed"] * (companies["fate"] == "failed"))
    chance = 1 / (1 + np.exp(-logit))

    # Q4 filings (annual reports): first publication of each fiscal year's fourth quarter.
    q4 = filings[filings["fiscal_quarter"] == 4].sort_values(["published_on", "filing_id"]).groupby(["company_id", "fiscal_year"]).head(1)
    annual_report = {(r.company_id, r.fiscal_year): r.published_on for r in q4.itertuples()}
    lag = (q4["published_on"] - q4["period_end"]).dt.days.groupby(q4["company_id"]).median()
    # Fiscal-year net income from the first published versions (the family knows its own results).
    firsts = filings.sort_values(["published_on", "filing_id"]).groupby(["company_id", "fiscal_year", "fiscal_quarter"]).head(1)
    fy_income = firsts.groupby(["company_id", "fiscal_year"])["net_income_m"].sum(min_count=1)
    year_end_close = {}
    for y in range(2021, 2026):
        inside = closes[closes.index.year == y]
        year_end_close[y] = inside.ffill().iloc[-1]
    first_close = closes.apply(lambda s: s.first_valid_index())

    rows = []
    for cid, c in companies.iterrows():
        u = rng.random(8)
        founder = bool(u[0] < chance[cid])
        if founder:
            stake = (0.12 + 0.25 * rng.beta(2.0, 2.0)) * float(np.exp(-0.15 * size[cid] - 0.01 * (age[cid] - 20)))
        elif u[1] < p["family_without_founder"]:
            stake = rng.uniform(0.02, 0.15)
        else:
            stake = 0.0
        stake = float(min(stake, 0.85))
        listed, delisted = c["listed_on"], c["delisted_on"]
        end = delisted if pd.notna(delisted) else DELIVERY + pd.Timedelta(days=1)
        if listed > START:
            rows.append((cid, listed, listed, "prospectus", int(founder), stake))
        else:
            fy2020 = START + pd.Timedelta(days=int(lag.get(cid, 60)))
            fy2020 = pd.Timestamp(np.busday_offset(np.datetime64(fy2020.date()), 0, roll="forward"))
            rows.append((cid, START, fy2020, "annual_report", int(founder), stake))
        # When the founder steps down (true date), if during the period.
        step = None
        if founder:
            begin = max(listed, START)
            step = begin + pd.Timedelta(days=int(rng.exponential(1 / p["step_down"]) * 365.25))
            if c["fate"] == "failed" and u[2] < p["failed_step_down"]:
                early = delisted - pd.Timedelta(days=int(rng.uniform(120, 360)))
                if early > begin:
                    step = min(step, early)
            if step >= end:
                step = None
        last = [int(founder), stake]  # what the company's latest row says
        step_published = False
        for y in range(2021, 2026):
            year_end = pd.Timestamp(f"{y}-12-31")
            if year_end < listed or year_end >= end:
                continue
            if stake > 0 and cid in year_end_close[y].index and np.isfinite(year_end_close[y][cid]):
                begin_close = year_end_close[y - 1].get(cid, np.nan) if y > 2021 else np.nan
                if not np.isfinite(begin_close):
                    first_day = first_close[cid]
                    begin_close = closes.at[first_day, cid] if first_day is not None and first_day.year == y else np.nan
                ret = year_end_close[y][cid] / begin_close - 1 if np.isfinite(begin_close) else 0.0
                ret = float(np.clip(ret, -0.6, 1.5))
                income = fy_income.get((cid, y), np.nan)
                if np.isfinite(income) and income < 0:
                    change = np.log(1 - 0.10 - 0.20 * rng.random())  # a family does not buy into losses: it sells
                else:
                    change = p["trade_on_return"] * np.log1p(ret)  # buys after falls, sells into strength
                change += p["drift"] + p["noise"] * rng.standard_normal()
                stake = float(np.clip(stake * np.exp(change), 0.0, 0.85))
                floor = 0.01 if (founder and (step is None or year_end < step)) else 0.005
                stake = 0.0 if stake < floor and not floor == 0.01 else round_stake(max(stake, floor if floor == 0.01 else 0.0))
            ceo = int(founder and (step is None or year_end < step))
            published = annual_report.get((cid, y))
            if published is None or published > DELIVERY:
                continue
            if step is not None and not step_published and step <= year_end:
                rows.append((cid, step, published, "annual_report", 0, last[1]))
                step_published = True
                last = [0, last[1]]
            if [ceo, stake] != last:
                rows.append((cid, year_end, published, "annual_report", ceo, stake))
                last = [ceo, stake]
        if step is not None and not step_published and pd.notna(delisted) and delisted <= DELIVERY:
            rows.append((cid, step, delisted, "delisting_notice", 0, last[1]))
    frame = pd.DataFrame(rows, columns=["company_id", "effective_on", "published_on", "source", "founder_ceo", "founder_stake"])
    frame["founder_stake"] = frame["founder_stake"].map(round_stake)
    frame = frame.merge(companies[["ticker"]], left_on="company_id", right_index=True)
    frame = frame.sort_values(["company_id", "effective_on", "published_on"]).reset_index(drop=True)
    return frame[["company_id", "ticker", "effective_on", "published_on", "source", "founder_ceo", "founder_stake"]]


def round_stake(x):
    return round(float(x) + 0.0, 4)


# --------------------------------------------------------------------------------------
# Measuring the traps
# --------------------------------------------------------------------------------------


def monthly_returns(closes):
    me = month_ends(closes)
    rows = {}
    for a, b in zip(me[:-1], me[1:]):
        inside = closes[(closes.index >= a) & (closes.index <= b)]
        rows[b] = inside.ffill().iloc[-1] / closes.loc[a] - 1
    return pd.DataFrame(rows).T


def characteristics(companies, filings, closes, fxw):
    """mcap, bm, roe and mom at each month end, point in time (c4_definitions.md section 10)."""
    out = []
    me = month_ends(closes)
    for k, t in enumerate(me):
        known = filings[filings["published_on"] <= t].sort_values(["published_on", "filing_id"])
        q = known.groupby(["company_id", "period_end"], as_index=False).tail(1).sort_values(["company_id", "period_end"])
        price = closes.loc[t].dropna()
        ids = price.index
        last = q.groupby("company_id").tail(1).set_index("company_id").reindex(ids)
        mcap = price * last["shares_m"]
        book = last["total_equity_m"] * fxw.loc[t, companies["reporting_currency"].reindex(ids).to_numpy()].to_numpy()
        tail = q.groupby("company_id").tail(4).groupby("company_id")
        span = (tail["period_end"].max() - tail["period_end"].min()).dt.days
        ttm = tail["net_income_m"].sum(min_count=4).where((tail.size() == 4) & (tail["net_income_m"].count() == 4) & span.between(270, 276)).reindex(ids)
        out.append(pd.DataFrame({"date": t, "company_id": ids, "mcap": mcap.to_numpy(),
                                 "bm": (book / mcap).where(last["total_equity_m"] > 0).to_numpy(),
                                 "roe": (ttm / last["total_equity_m"]).where(last["total_equity_m"] > 0).to_numpy(),
                                 "mom": (closes.loc[me[k - 1]].reindex(ids) / closes.loc[me[k - 12]].reindex(ids) - 1).to_numpy() if k >= 12 else np.nan}))
    return pd.concat(out, ignore_index=True)


def state(founders, dates, on):
    """Each company's founder_ceo and founder_stake in force at each date, dating rows by column `on`."""
    out = []
    for d in dates:
        known = founders[founders[on] <= d].sort_values(["effective_on", "published_on"])
        last = known.groupby("company_id").tail(1)
        out.append(last.assign(date=d)[["date", "company_id", "founder_ceo", "founder_stake"]])
    return pd.concat(out, ignore_index=True)


def t_stat(x):
    """Classical t-statistic of a mean: mean / (sd / sqrt(n)), sd with ddof=1."""
    x = pd.Series(x).dropna()
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def nw_t(x, lags=3):
    """Newey-West t-statistic of a mean (regression on a constant), Bartlett weights 1 - l/(lags+1), no small-sample factor."""
    x = pd.Series(x).dropna().to_numpy(float)
    e = x - x.mean()
    n = len(x)
    s = e @ e / n
    for l in range(1, lags + 1):
        s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    return float(x.mean() / np.sqrt(s / n))


def winsorise(x, lower=0.01, upper=0.99):
    lo, hi = x.quantile(lower), x.quantile(upper)
    return x.clip(lo, hi)


def founder_score(frame):
    """c8_definitions.md section 3: within-sector z-score (ddof=1) of the founder stake winsorised at the date's 1st and
    99th percentiles, among family companies; NaN in a sector with fewer than 5 of them that date."""
    fam = frame[frame["founder_stake"] > 0].copy()
    fam["w"] = fam.groupby("date")["founder_stake"].transform(winsorise)
    g = fam.groupby(["date", "sector"])["w"]
    fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
    return fam["score"].reindex(frame.index)


def zscore(x):
    x = winsorise(x)
    return (x - x.mean()) / x.std(ddof=1)


def evaluate(q, score="score"):
    """IC (Spearman per date), quintile spread (Q5 - Q1, equal-weighted), and the neutralised IC."""
    d = q[q[score].notna() & q["next_return"].notna()]
    ic = d.groupby("date").apply(lambda g: g[score].corr(g["next_return"], method="spearman"), include_groups=False)
    quint = d.groupby("date")[score].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.assign(qn=quint).groupby(["date", "qn"])["next_return"].mean().unstack()
    spread = legs[5] - legs[1]
    out = dict(ic_mean=round(float(ic.mean()), 4), ic_t=round(t_stat(ic), 2), ic_nw_t=round(nw_t(ic), 2),
               months=int(len(ic)), quintile_spread_annual=round(12 * float(spread.mean()), 4),
               quintile_spread_t=round(t_stat(spread), 2))
    return out, ic, spread, quint


def measure(founders, companies, filings, closes, fxw, panel=None):
    rets = monthly_returns(closes)
    me = month_ends(closes)
    nxt = dict(zip(me[:-1], me[1:]))
    if panel is None:
        ch = characteristics(companies, filings, closes, fxw)
        ch["ret_date"] = ch["date"].map(nxt)
        long = rets.stack().rename("next_return").rename_axis(["ret_date", "company_id"]).reset_index()
        panel = ch[ch["mcap"].notna() & (ch["date"] >= "2021-05-31") & (ch["date"] < me[-1])].merge(long, on=["ret_date", "company_id"], how="left")
        panel = panel.merge(companies[["sector", "fate", "delisted_on"]], left_on="company_id", right_index=True)
    dates = sorted(panel["date"].unique())
    result = {"traps": {}, "clean": {}}
    for on in ("published_on", "effective_on"):
        s = state(founders, dates, on)
        q = panel.merge(s, on=["date", "company_id"], how="left")
        q["raw"] = q["founder_stake"].where(q["founder_stake"] > 0)
        for who, sub in (("all_companies", q), ("survivors_only", q[q["delisted_on"].isna()])):
            known = sub[sub["founder_ceo"].notna()]
            legs = known.groupby(["date", "founder_ceo"])["next_return"].mean().unstack()
            diff = legs[1] - legs[0]
            stats, _, _, _ = evaluate(sub, "raw")
            result["traps"][f"{who}|dated_by_{on}"] = dict(
                founder_led_minus_others_annual=round(12 * float(diff.mean()), 4), founder_led_minus_others_t=round(t_stat(diff), 2),
                raw_stake_ic_mean=stats["ic_mean"], raw_stake_ic_t=stats["ic_t"],
                raw_stake_quintile_spread_annual=stats["quintile_spread_annual"], raw_stake_quintile_spread_t=stats["quintile_spread_t"])
        if on == "published_on":
            clean = result["clean"]
            clean["founder_led_share"] = round(float(q.groupby("date")["founder_ceo"].mean().mean()), 4)
            clean["family_company_share"] = round(float((q["founder_stake"] > 0).groupby(q["date"]).mean().mean()), 4)
            tech = q["sector"] == "Technology"
            clean["founder_led_share_technology"] = round(float(q[tech].groupby("date")["founder_ceo"].mean().mean()), 4)
            q["small"] = q.groupby("date")["mcap"].transform(lambda m: m <= m.median())
            clean["founder_led_share_small"] = round(float(q[q["small"]].groupby("date")["founder_ceo"].mean().mean()), 4)
            clean["founder_led_share_big"] = round(float(q[~q["small"]].groupby("date")["founder_ceo"].mean().mean()), 4)
            raw, _, _, _ = evaluate(q, "raw")
            clean["raw_stake"] = raw
            q["score"] = founder_score(q)
            stats, ic, spread, quint = evaluate(q, "score")
            clean["founder_score"] = stats
            # Correlation of the raw stake with size and sector, the tilt C8.3 removes.
            fam = q[q["raw"].notna()]
            clean["raw_stake_rank_corr_with_log_mcap"] = round(float(fam.groupby("date").apply(lambda g: g["raw"].corr(g["mcap"], method="spearman"), include_groups=False).mean()), 4)
            # Turnover of the top quintile: share of its companies not in it the month before.
            top = q.assign(qn=quint)[lambda f: f["qn"] == 5].groupby("date")["company_id"].apply(set)
            turnover = [len(b - a) / len(b) for a, b in zip(top.iloc[:-1], top.iloc[1:])]
            clean["founder_score_top_quintile_monthly_turnover"] = round(float(np.mean(turnover)), 4)
            # Decay: IC of the score at t with the return earned h months later.
            wide = rets.copy()
            decay = {}
            for h in (1, 3, 6, 12):
                later = {d: me[list(me).index(d) + h] for d in dates if list(me).index(d) + h < len(me)}
                d2 = q[q["score"].notna() & q["date"].isin(later)].copy()
                d2["r_h"] = [wide.at[later[d], c] if c in wide.columns else np.nan for d, c in zip(d2["date"], d2["company_id"])]
                ich = d2.dropna(subset=["r_h"]).groupby("date").apply(lambda g: g["score"].corr(g["r_h"], method="spearman"), include_groups=False)
                decay[f"h{h}"] = round(float(ich.mean()), 4)
            clean["founder_score_ic_by_horizon"] = decay
            # Neutralised: residual of the score on z-scores of log mcap, log bm and roe (winsorised 1/99), per date.
            for label, controls in (("size_value_quality", ("size", "value", "quality")),
                                    ("size_value_quality_momentum", ("size", "value", "quality", "momentum"))):
                ics, coefs = [], []
                for d, g in q[q["score"].notna() & q["next_return"].notna()].groupby("date"):
                    g = g.assign(size=np.log(g["mcap"]), value=np.log(g["bm"]), quality=g["roe"], momentum=g["mom"])
                    g = g.dropna(subset=list(controls))
                    if len(g) < 50:
                        continue
                    X = np.column_stack([np.ones(len(g))] + [zscore(g[k]).to_numpy() for k in controls])
                    y = g["score"].to_numpy()
                    resid = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
                    ics.append(pd.Series(resid).corr(pd.Series(g["next_return"].to_numpy()), method="spearman"))
                    coefs.append(np.linalg.lstsq(np.column_stack([X, y]), g["next_return"].to_numpy(), rcond=None)[0][-1])
                clean[f"neutralised_{label}"] = dict(ic_mean=round(float(np.mean(ics)), 4), ic_t=round(t_stat(ics), 2),
                                                     ic_nw_t=round(nw_t(ics), 2),
                                                     fama_macbeth_coef_monthly=round(float(np.mean(coefs)), 5),
                                                     fama_macbeth_t=round(t_stat(coefs), 2))
    return result, panel


def vendor_trap(founders):
    """The careless test (C8.2): vendor_prices.csv (survivors only, listing currency) on the database's month ends, with
    the founders file joined by ticker on effective_on (when each state became true): founder-led spread and raw stake IC.

    The month ends are the last date in the file in each calendar month (listing days are dropped); each row's next
    return is the next month end's close over this one, minus one, for the same ticker; formation months run from
    May 2021 to September 2026."""
    vp = pd.read_csv(OUT / "vendor_prices.csv", parse_dates=["date"])
    vp = vp[vp["date"] == vp.groupby(vp["date"].dt.to_period("M"))["date"].transform("max")]
    vp = vp.sort_values(["ticker", "date"])
    vp["next_return"] = vp.groupby("ticker")["close"].shift(-1) / vp["close"] - 1
    vp = vp[(vp["date"] >= "2021-05-31") & (vp["date"] <= "2026-09-30")]
    f = founders.sort_values(["effective_on", "published_on"])
    joined = pd.merge_asof(vp.sort_values("date"), f[["ticker", "effective_on", "founder_ceo", "founder_stake"]],
                           left_on="date", right_on="effective_on", by="ticker")
    joined["raw"] = joined["founder_stake"].where(joined["founder_stake"] > 0)
    legs = joined.groupby(["date", "founder_ceo"])["next_return"].mean().unstack()
    diff = legs[1] - legs[0]
    stats, _, _, _ = evaluate(joined, "raw")
    return dict(founder_led_minus_others_annual=round(12 * float(diff.mean()), 4), founder_led_minus_others_t=round(t_stat(diff), 2),
                raw_stake_ic_mean=stats["ic_mean"], raw_stake_ic_t=stats["ic_t"],
                raw_stake_quintile_spread_annual=stats["quintile_spread_annual"], raw_stake_quintile_spread_t=stats["quintile_spread_t"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure-only", action="store_true")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    companies, filings, closes, fxw = load()
    founders = build(companies, filings, closes, seed=args.seed)
    result, _ = measure(founders, companies, filings, closes, fxw)
    result["traps"]["vendor_file|dated_by_effective_on"] = vendor_trap(founders)
    print(json.dumps(result, indent=1))
    print(len(founders), founders["source"].value_counts().to_dict())
    if args.measure_only or args.seed != SEED:
        return
    text = founders.assign(effective_on=founders["effective_on"].dt.strftime("%Y-%m-%d"),
                           published_on=founders["published_on"].dt.strftime("%Y-%m-%d")).to_csv(index=False, lineterminator="\n")
    (OUT / "founders.csv").write_text(text, encoding="utf-8")
    write_manifest(text, founders, result)


def write_manifest(text, founders, result):
    """Add founders.csv to v1/research/manifest.json without touching the vendor files' entries."""
    path = OUT / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["files"]["founders.csv"] = dict(rows=len(founders), bytes=len(text.encode()), sha256=hashlib.sha256(text.encode()).hexdigest())
    first = founders.groupby("company_id").head(1)
    manifest["founders"] = dict(
        generator="content/datasets/generators/build_founders.py", seed=SEED,
        description=("Invented point-in-time founder data for the 2,000 companies of screening.db: whether the founder is "
                     "chief executive and the founding family's stake, each row dated by when it became true and when it "
                     "was published. No dataset records founders; this one is built from characteristics and fate only, "
                     "and never from a company's future returns. Prices in screening.db were generated without it, so any "
                     "relationship between founders and returns comes only through what founder data is correlated with."),
        columns={
            "company_id": "References screening.db companies.",
            "ticker": "The company's ticker, as in screening.db and the vendor files.",
            "effective_on": "ISO date the row's state became true: the event (a listing, a founder stepping down) or the year end an annual report describes (31 December).",
            "published_on": "ISO date the row was published and became known to the firm: the prospectus (listing day), the annual report (the day the company's fourth-quarter filing was first published in screening.db; for FY2020, which has no filing, 31 December 2020 plus the company's median fourth-quarter lag), or the delisting notice (delisted_on).",
            "source": "prospectus, annual_report or delisting_notice.",
            "founder_ceo": "1 if the company's founder is its chief executive from effective_on, else 0.",
            "founder_stake": "The founding family's share of the company's shares from effective_on, a decimal to four places; 0 when the family owns none. A founder-led company's stake is never below 0.01.",
        },
        point_in_time_rule=("On a date d, a company's state is the row with the latest effective_on among its rows with "
                            "published_on <= d (ties: the later published_on). Before its first row is published, the "
                            "company's founder data is unknown, not zero. Every row repeats both fields, changed or not."),
        construction=dict(
            founder_led_at_start=("Each company's founder is chief executive on 31 December 2020 (or on its listing day, for the 122 "
                                  "companies that list later) with probability 1 / (1 + exp(-z)), z = -1.3 + a sector term "
                                  "(Technology 1.3, Healthcare 0.7, Consumer Discretionary 0.3, Industrials 0, Consumer Staples -0.3, "
                                  "Energy and Materials -0.5, Real Estate and Financials -0.9, Utilities -1.5) - 0.6 x the "
                                  "standardised log of its first reported revenue in USD - 0.04 x (years listed - 20) + 1.0 if the "
                                  "company later fails (fate 'failed' in the screening manifest)."),
            family_stake=("A founder-led company's family starts with (0.12 + 0.25 x Beta(2, 2)) x exp(-0.15 x size - 0.01 x "
                          "(years listed - 20)); a quarter of the other companies have a family stake drawn uniformly from 0.02 "
                          "to 0.15; the rest have none. At each year end 2021 to 2025 the family trades on what it can see: "
                          "log change = -1.0 x log(1 + the calendar year's USD return, clipped to [-0.6, 1.5]) - 0.02 + "
                          "N(0, 0.08), so it buys after falls and sells into strength; a family whose company lost money over "
                          "the fiscal year (first-published quarterly net income) sells 10% to 30% instead. Stakes are capped "
                          "at 0.85."),
            founders_stepping_down=("Each founder-led company's founder steps down after an exponential time with rate 0.04 a "
                                    "year from 2021 (or listing). For a company that later fails, with probability 0.7 the "
                                    "founder steps down instead 120 to 360 days before the delisting. A step down is published "
                                    "late: in the annual report of the year it happened, or in the delisting notice if the "
                                    "company delists first; a row not published by 2026-10-30 is not in the file."),
            what_is_true_by_construction=[
                "Founder-led companies are more common among technology and healthcare companies, small ones (by revenue), young ones and ones that later fail.",
                "The family stake carries the calendar year's return with a minus sign: a high stake partly means a share that fell last year. In this simulated market prices revert towards fundamentals, so that is the built-in reversal and value effect wearing a founder's clothes.",
                "Nothing about a founder enters any price: screening.db was generated first and is unchanged.",
                "Disclosure: the seed was fixed first; the stake rule's coefficients (how strongly a family trades against the year's return, and the loss rule) were then revised once after the aggregate ordering of the measured ICs was seen (the traps above the clean result, the clean result above zero, the neutralised result near zero). Other seeds were run only to confirm that ordering is robust. The assignment itself uses only characteristics, fate and returns that had already happened.",
                "The year-end stake is true on 31 December and known only when the annual report is published, weeks or months later; a step down is known up to a year after it happened.",
            ],
        ),
        rows=dict(total=len(founders), by_source=founders["source"].value_counts().to_dict(),
                  companies=int(founders["company_id"].nunique()),
                  founder_led_at_first_row=int(first["founder_ceo"].sum()),
                  family_stake_at_first_row=int((first["founder_stake"] > 0).sum()),
                  step_downs=int(((founders["founder_ceo"] == 0) & (founders.groupby("company_id")["founder_ceo"].shift() == 1)).sum())),
        measured=dict(
            note=("Measured by this generator on screening.db, month ends 2021-05-31 to 2026-09-30 (65 formation months), "
                  "USD price returns over the following month with delisting returns (c4_definitions.md section 10), "
                  "unless the row says vendor file. 'raw stake' is the founding family's stake among family companies "
                  "(stake > 0); the IC is the Spearman correlation per date, its t the mean over its standard error; the "
                  "quintile spread is the equal-weighted top fifth minus bottom fifth, annualised x12. 'founder score' and "
                  "'neutralised' follow docs/briefs/c8_definitions.md. A property of this simulated market, not evidence "
                  "about real founders."),
            **result),
    )
    path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(manifest["files"]["founders.csv"])


if __name__ == "__main__":
    main()
