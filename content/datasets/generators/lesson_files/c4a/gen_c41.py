"""C4.1 (Returns done properly): the purpose-built Ferrand Growth Fund and the figures quoted in the lesson's prose.

Writes `ferrand_nav.csv` (daily NAV per unit, GBP, business days from 2020-12-31 to 2025-12-31) and
`rothwell_flows.csv` (the Rothwell family's purchases at the closing NAV) into the master challenge's files/, and
prints every figure the understand.md, dialogue, briefs and debriefs quote, including those from the firm's own
account ACC0009 (Vale Charitable Foundation). Seed 20261201. Run with the sandbox interpreter.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
D = ROOT / "datasets/v1/"
LESSON = ROOT / "lessons/C4/C4.1"

ANNUAL = {2021: 0.28, 2022: -0.16, 2023: 0.24, 2024: -0.05, 2025: 0.19}   # the brochure's five calendar years
FLOWS = {"2020-12-31": 1_000_000.0, "2021-12-31": 750_000.0, "2023-12-29": 750_000.0}   # Rothwell purchases, GBP


def build_nav(seed=20261201):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2020-12-31", "2025-12-31")
    nav = [100.0]
    level = 100.0
    for year, target in ANNUAL.items():
        n = int((days.year == year).sum())
        shocks = rng.standard_t(5, n) / np.sqrt(5 / 3) * 0.19 / np.sqrt(252)
        shocks += (np.log1p(target) - shocks.sum()) / n          # pin the calendar-year return exactly
        path = level * np.exp(np.cumsum(shocks))
        nav.extend(path)
        level = path[-1]
    return pd.Series(np.round(nav, 4), index=days, name="nav")


def mwr(dates, amounts, d0):
    t = np.array([(d - d0).days / 365 for d in dates])
    return brentq(lambda r: np.sum(np.asarray(amounts) / (1 + r) ** t), -0.99, 10.0)


if __name__ == "__main__":
    nav = build_nav()
    year_end = nav.groupby(nav.index.year).last()
    annual = year_end.pct_change().dropna()
    flows = pd.Series(FLOWS)
    flows.index = pd.to_datetime(flows.index)
    units = (flows / nav.loc[flows.index]).sum()
    days = (nav.index[-1] - nav.index[0]).days
    geometric = (nav.iloc[-1] / nav.iloc[0]) ** (365 / days) - 1
    client = mwr(list(flows.index) + [nav.index[-1]], list(-flows.values) + [units * nav.iloc[-1]], nav.index[0])
    print("annual", annual.round(6).to_dict())
    print(f"advertised {annual.mean():.6f}  geometric(ACT/365) {geometric:.6f}  geometric(1/5) {np.prod(1 + annual) ** 0.2 - 1:.6f}")
    print(f"client MWR {client:.6f}  drag {annual.mean() - geometric:.6f}  timing {geometric - client:.6f}")
    print(f"sd annual (ddof=1) {annual.std():.4f}  sigma^2/2 {annual.std() ** 2 / 2:.4f}  invested {flows.sum():,.0f}  final {units * nav.iloc[-1]:,.2f}")
    lr = np.log(nav).diff().dropna()
    print(f"daily vol {nav.pct_change().std() * np.sqrt(252):.4f}  sum of log returns {lr.sum():.6f}  ln(end/start) {np.log(nav.iloc[-1] / nav.iloc[0]):.6f}")
    out = LESSON / "master/files"
    out.mkdir(parents=True, exist_ok=True)
    nav.rename_axis("date").to_csv(out / "ferrand_nav.csv", float_format="%.4f")
    flows.rename("amount").rename_axis("date").to_csv(out / "rothwell_flows.csv", float_format="%.2f")

    # The firm's account ACC0009 (Vale Charitable Foundation, GBP): the Apply challenge's figures.
    tx = pd.read_csv(D / "market/transactions.csv", parse_dates=["date"])
    px = pd.read_csv(D / "market/prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    t = tx[tx.account_id == "ACC0009"]
    dates = px.index[px.index >= t.date.min()]
    cash = t.groupby("date").amount.sum().reindex(dates, fill_value=0).cumsum()
    q = t[t.type.isin(["BUY", "SELL"])].copy()
    q["dq"] = np.where(q.type == "BUY", q.quantity, -q.quantity)
    pos = q.pivot_table(index="date", columns="ticker", values="dq", aggfunc="sum").reindex(dates).fillna(0).cumsum()
    value = cash + (pos * px.loc[dates, pos.columns]).sum(axis=1)
    flow = t[t.type.isin(["DEPOSIT", "WITHDRAWAL"])].groupby("date").amount.sum().reindex(dates, fill_value=0)
    r = ((value - flow) / value.shift(1) - 1).iloc[1:]
    twr = (1 + r).prod() - 1
    days = (dates[-1] - dates[0]).days
    cf = -flow.to_numpy().copy()
    cf[-1] += value.iloc[-1]
    m = mwr(dates, cf, dates[0])
    by_type = t.groupby("type").amount.agg(["count", "sum"])
    print("ACC0009", dates[0].date(), dates[-1].date(), f"V0 {value.iloc[0]:,.2f} VT {value.iloc[-1]:,.2f} growth {value.iloc[-1] / value.iloc[0] - 1:.4f}")
    print(f"  TWR {twr:.4f}  TWR annual ACT/365 {(1 + twr) ** (365 / days) - 1:.4f}  TWR annual 252 {(1 + twr) ** (252 / len(r)) - 1:.4f}  MWR {m:.4f}")
    print(by_type)
    # treating dividends and fees as flows (the classic mistake)
    flow2 = t[t.type.isin(["DEPOSIT", "WITHDRAWAL", "DIVIDEND", "FEE"])].groupby("date").amount.sum().reindex(dates, fill_value=0)
    r2 = ((value - flow2) / value.shift(1) - 1).iloc[1:]
    print(f"  TWR with dividends and fees as flows {(1 + r2).prod() - 1:.4f}")
    # Why the MWR is below the annualised TWR (the Apply debrief): the TWR of each account year, and the grants paid in it.
    for a, b in (("2023-11-03", "2024-10-31"), ("2024-11-01", "2025-10-31"), ("2025-11-01", "2026-10-30")):
        print(f"  {a} to {b}: TWR {(1 + r.loc[a:b]).prod() - 1:.4f}, mean value {value.loc[a:b].mean():,.0f}, "
              f"net flows {flow.loc[a:b].sum():,.0f}")
