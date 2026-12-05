import pandas as pd

from qcheck import check, expect

P = pd.read_parquet("research_panel.parquet")
F = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])


def state(on):
    rows = []
    for d in sorted(P["date"].unique()):
        known = F[F[on] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        rows.append(known.assign(date=d)[["date", "company_id", "founder_ceo", "founder_stake"]])
    return P.merge(pd.concat(rows), on=["date", "company_id"], how="left")


def mean_ic(frame):
    fam = frame[frame["founder_stake"] > 0]
    return fam.groupby("date").apply(lambda g: g["founder_stake"].rank().corr(g["next_return"].rank()), include_groups=False).mean()


PUB, EFF = state("published_on"), state("effective_on")
F2 = F.sort_values(["company_id", "effective_on"])
STEP = F2[(F2["founder_ceo"] == 0) & (F2.groupby("company_id")["founder_ceo"].shift() == 1)]


@check("ic_effective computed")
def e1(s):
    expect.close(s.var("ic_effective"), mean_ic(EFF), tol=2e-4, what="ic_effective")


@check("ic_survivors computed")
def e2(s):
    expect.close(s.var("ic_survivors"), mean_ic(PUB[PUB["survivor"]]), tol=2e-4, what="ic_survivors")


def early_days():
    import sqlite3
    con = sqlite3.connect("screening.db")
    first = pd.read_sql("SELECT c.ticker, f.fiscal_year, f.fiscal_quarter, MIN(f.published_on) AS first_published "
                        "FROM filings AS f JOIN companies AS c ON c.company_id = f.company_id "
                        "GROUP BY c.ticker, f.fiscal_year, f.fiscal_quarter", con, parse_dates=["first_published"])
    con.close()
    vendor = pd.read_csv("vendor_fundamentals.csv", parse_dates=["period_end"])
    both = vendor.merge(first, on=["ticker", "fiscal_year", "fiscal_quarter"])
    return (both["first_published"] - both["period_end"]).dt.days.median()


@check("vendor_early_days computed")
def e3(s):
    expect.close(s.var("vendor_early_days"), early_days(), tol=0.5, what="vendor_early_days")


@check("step_down_lag computed")
def e4(s):
    expect.close(s.var("step_down_lag"), (STEP["published_on"] - STEP["effective_on"]).dt.days.median(), tol=0.5, what="step_down_lag")
