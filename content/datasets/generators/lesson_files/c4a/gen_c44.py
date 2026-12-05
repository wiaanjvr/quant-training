"""C4.4 (Diversification): the Venter family's 45 Johannesburg shares and the firm's ZAR market index, extracted from
v1/screening/screening.db, and every figure the lesson quotes.

Files (written to the lesson's files/ and to each challenge's files/):
  venter_holdings.csv   ticker, name, sector, value_zar: the family's 45 holdings, valued at the close on 2026-10-30.
                        30 are Financials (banks, insurers, building societies) or Materials (miners, metals, cement),
                        all listed in rand; 15 are rand-listed companies in other sectors. Values are purpose-built
                        (lognormal, seed 20261201), heavier in the banks and miners.
  zar_monthly_closes.csv  date, then one column per holding: the close (ZAR) on the last date with prices in each
                        calendar month, 2021-01-29 to 2026-10-30 (70 month ends).
  zar_market.csv        date, market: the firm's rand market index return for the month ending on that date, the
                        equal-weighted average of the monthly price returns of every rand-listed company with a close
                        on both month ends (69 months, 2021-02-26 to 2026-10-30). Price returns, gross, no dividends.
Run with the sandbox interpreter.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
LESSON = ROOT / "lessons/C4/C4.4"
DB = ROOT / "datasets/v1/screening/screening.db"


def month_end_closes(con):
    px = pd.read_sql("select c.ticker, p.date, p.close from prices p join companies c using (company_id) "
                     "where c.listing_currency = 'ZAR'", con, parse_dates=["date"])
    wide = px.pivot(index="date", columns="ticker", values="close")
    ends = wide.index.to_series().groupby([wide.index.year, wide.index.month]).max()
    return wide.loc[ends.to_numpy()]


def build(seed=20261201):
    con = sqlite3.connect(DB)
    co = pd.read_sql("select * from companies where listing_currency = 'ZAR'", con)
    alive = co[(co.listed_on < "2021-01-01") & co.delisted_on.isna()].sort_values("ticker")
    rng = np.random.default_rng(seed)
    fin = alive[alive.sector == "Financials"].sample(15, random_state=11)
    mat = alive[alive.sector == "Materials"].sample(15, random_state=12)
    rest = alive[~alive.sector.isin(["Financials", "Materials"])]
    other = rest.groupby("sector", group_keys=False).apply(lambda g: g.sample(min(2, len(g)), random_state=13))
    other = other.sample(15, random_state=14)
    chosen = pd.concat([fin, mat, other]).sort_values("ticker")
    heavy = chosen.sector.isin(["Financials", "Materials"]).to_numpy()
    values = np.round(rng.lognormal(np.where(heavy, 15.0, 14.0), 0.6) / 1000) * 1000
    holdings = pd.DataFrame({"ticker": chosen.ticker, "name": chosen.name, "sector": chosen.sector, "value_zar": values})
    closes = month_end_closes(con)
    market = closes.pct_change(fill_method=None).iloc[1:].mean(axis=1, skipna=True).rename("market")   # both month ends present
    return holdings, closes[list(holdings.ticker)], market


def eq_decomp(cov):
    n = len(cov)
    avg_var = np.trace(cov) / n
    avg_cov = (cov.sum() - np.trace(cov)) / (n * (n - 1))
    return avg_var, avg_cov


def n_bets(w, cov):
    lam, vec = np.linalg.eigh(cov)
    p = lam * (vec.T @ w) ** 2 / (w @ cov @ w)
    return 1 / np.sum(p**2), p


if __name__ == "__main__":
    holdings, closes, market = build()
    for folder in (LESSON / "files", LESSON / "implement/files", LESSON / "apply/files", LESSON / "master/files"):
        folder.mkdir(parents=True, exist_ok=True)
        holdings.to_csv(folder / "venter_holdings.csv", index=False, float_format="%.2f")
        closes.rename_axis("date").to_csv(folder / "zar_monthly_closes.csv", float_format="%.4f")
        market.rename_axis("date").to_csv(folder / "zar_market.csv", float_format="%.8f")
    w = (holdings.set_index("ticker").value_zar / holdings.value_zar.sum())
    r = closes.pct_change().iloc[1:]
    cov = r.cov().to_numpy() * 12
    sec = holdings.set_index("ticker").sector
    bm = sec.isin(["Financials", "Materials"])
    print("months", len(r), "holdings", len(w), "banks and miners share of value", round(w[bm].sum(), 4))
    print("sectors", sec.value_counts().to_dict())
    port = r @ w.reindex(r.columns)
    print("family vol", round(float(np.sqrt(w @ cov @ w)), 4), "equal-weight vol", round(float(np.sqrt(np.ones(45) @ cov @ np.ones(45))) / 45, 4))
    print("N_eff holdings", round(1 / (w**2).sum(), 2), "N_bets", round(n_bets(w.to_numpy(), cov)[0], 2),
          "equal weight N_bets", round(n_bets(np.ones(45) / 45, cov)[0], 2))
    lam = np.linalg.eigvalsh(cov)[::-1]
    print("eigen shares top 5", (lam[:5] / lam.sum()).round(3))
    p = n_bets(w.to_numpy(), cov)[1][::-1]
    print("family variance shares on top 3 components", p[:3].round(3))
    for name, mask in (("all 45", np.ones(45, bool)), ("banks and miners", bm.reindex(r.columns).to_numpy()),
                       ("other 15", ~bm.reindex(r.columns).to_numpy())):
        sub = r.loc[:, mask].cov().to_numpy() * 12
        v, c = eq_decomp(sub)
        print(f"{name}: n {mask.sum()} avg vol {np.sqrt(v):.4f} avg cov {c:.5f} limit vol {np.sqrt(c):.4f} "
              f"avg corr {(c / v):.3f}  eq-wt vol {np.sqrt(v / mask.sum() + (1 - 1 / mask.sum()) * c):.4f}")
        for n in (1, 5, 10, 20, 45):
            print(f"     n={n}: {np.sqrt(v / n + (1 - 1 / n) * c):.4f}")
    # single-index model: family portfolio and a few shares
    m = market.reindex(r.index)
    X = np.column_stack([np.ones(len(m)), m])
    for label, y in (("family", port),) + tuple((t, r[t]) for t in w.sort_values().index[-3:]):
        coef, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
        resid = y - X @ coef
        r2 = coef[1] ** 2 * m.var() / y.var()
        print(f"{label}: beta {coef[1]:.3f} R2 {r2:.3f} systematic vol {abs(coef[1]) * m.std() * np.sqrt(12):.4f} "
              f"idio vol {resid.std() * np.sqrt(12):.4f} total {y.std() * np.sqrt(12):.4f}")
    rs = []
    for t in r.columns:
        coef, *_ = np.linalg.lstsq(X, r[t].to_numpy(), rcond=None)
        rs.append(coef[1] ** 2 * m.var() / r[t].var())
    rs = pd.Series(rs, index=r.columns)
    print("median single-share R2", round(rs.median(), 3), "banks and miners", round(rs[bm.reindex(rs.index)].median(), 3),
          "others", round(rs[~bm.reindex(rs.index)].median(), 3))
    print("market vol", round(m.std() * np.sqrt(12), 4), "largest holding", w.idxmax(), round(w.max(), 4))
    # The whole rand universe (companies listed throughout), for the diversification curve's limit.
    con = sqlite3.connect(DB)
    every = month_end_closes(con)
    co = pd.read_sql("select ticker, sector, listed_on, delisted_on from companies where listing_currency = 'ZAR'", con).set_index("ticker")
    alive = co[(co.listed_on < "2021-01-01") & co.delisted_on.isna()].index
    U = every[alive].pct_change().iloc[1:].cov().to_numpy() * 12
    v, c = eq_decomp(U)
    print(f"universe: {len(alive)} companies, avg vol {np.sqrt(v):.4f} avg cov {c:.5f} avg corr {c / v:.3f} limit {np.sqrt(c):.4f}")
    for n in (1, 10, 45, 217):
        print(f"     n={n}: {np.sqrt(v / n + (1 - 1 / n) * c):.4f}")
    Rall = every[alive].pct_change().iloc[1:]
    sector = co.sector.reindex(alive)
    broad = sector.groupby(sector).apply(lambda g: list(g.index[:5])).sum()[:45]
    pb = Rall[broad].mean(axis=1)
    coef, *_ = np.linalg.lstsq(X, pb.to_numpy(), rcond=None)
    res = pb - X @ coef
    print(f"broad 45 (up to five per sector, equal weights): R2 {coef[1] ** 2 * m.var() / pb.var():.3f} idio {res.std() * np.sqrt(12):.4f} total {pb.std() * np.sqrt(12):.4f}")
    pe = r.mean(axis=1)
    coef, *_ = np.linalg.lstsq(X, pe.to_numpy(), rcond=None)
    res = pe - X @ coef
    print(f"family's 45 equally weighted: R2 {coef[1] ** 2 * m.var() / pe.var():.3f} idio {res.std() * np.sqrt(12):.4f} total {pe.std() * np.sqrt(12):.4f} N_bets {n_bets(np.ones(45) / 45, cov)[0]:.3f}")
    print("value by sector", (w.groupby(sec).sum()).round(4).sort_values().to_dict())
    # Effective bets near one is not a law (review): ten rand shares picked at random, with Dirichlet(1) weights.
    C = Rall.cov().to_numpy() * 12
    C_all = Rall.corr().to_numpy()
    print(f"universe: mean pairwise correlation {(C_all.sum() - len(C_all)) / (len(C_all) * (len(C_all) - 1)):.3f}, "
          f"mean volatility {np.sqrt(np.diag(C)).mean():.4f}, root mean variance {np.sqrt(np.diag(C).mean()):.4f}")
    draw = np.random.default_rng(0)
    bets = []
    for _ in range(400):
        pick = draw.choice(len(alive), 10, replace=False)
        bets.append(n_bets(draw.dirichlet(np.ones(10)), C[np.ix_(pick, pick)])[0])
    print(f"ten random shares, random weights: N_bets 10th to 90th percentile {np.quantile(bets, 0.1):.2f} to "
          f"{np.quantile(bets, 0.9):.2f}, median {np.median(bets):.2f}")
    # Within- and cross-sector average correlations across the 217 companies (understand.md and q4).
    Cm = Rall.corr().to_numpy()
    s_ = sector.to_numpy()

    def mean_corr(mask_a, mask_b):
        block = Cm[np.ix_(mask_a, mask_b)]
        if (mask_a == mask_b).all():
            k = int(mask_a.sum())
            return (block.sum() - k) / (k * (k - 1))
        return block.mean()

    fin_, mat_ = s_ == "Financials", s_ == "Materials"
    rest_ = ~(fin_ | mat_)
    same_ = s_[:, None] == s_[None, :]
    print(f"sector correlations: financials {mean_corr(fin_, fin_):.3f}, materials {mean_corr(mat_, mat_):.3f}, "
          f"financial with other sectors {mean_corr(fin_, rest_):.3f}, materials with other sectors {mean_corr(mat_, rest_):.3f}, "
          f"all pairs in different sectors {Cm[~same_].mean():.3f}")
