"""Every figure in C7.4's prose, questions and dialogue (run from the repository root, sandbox python)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import *  # noqa
from figures_c73 import quotes_on, CURVES

b = load_bonds().set_index("bond_id")
tab = bond_table().set_index("bond_id")
R = 0.40
HIST = {"A": 0.0005, "BBB": 0.002, "BB": 0.008, "B": 0.033}


def zspread(dirty, t, cf, ts, dfs):
    d = discount(ts, dfs, t)
    return brentq(lambda s: float((cf * d * np.exp(-s * t)).sum()) - dirty, -0.5, 1.0, xtol=1e-15)


def risky(t, cf, ts, dfs, lam, rec=R):
    d = discount(ts, dfs, t)
    S = np.exp(-lam * t)
    prev = np.concatenate([[1.0], S[:-1]])
    return float((cf * d * S).sum() + (rec * 100 * d * (prev - S)).sum())


def implied_lambda(dirty, t, cf, ts, dfs, rec=R):
    return brentq(lambda l: risky(t, cf, ts, dfs, l, rec) - dirty, 0.0, 5.0, xtol=1e-15)


if __name__ == "__main__":
    curves = {c: bootstrap(quotes_on(c, SETTLE), c) for c in ("USD", "GBP", "EUR", "ZAR")}
    rows = []
    for bid in b.index:
        x = b.loc[bid]
        if x.kind == "government":
            continue
        t, cf, w, a = bond_flows(x.coupon_rate, x.coupons_per_year, x.maturity_date, SETTLE)
        ts, dfs = curves[x.currency]
        dirty = tab.loc[bid, "dirty"]
        z = zspread(dirty, t, cf, ts, dfs)
        d = discount(ts, dfs, t) * np.exp(-z * t) * cf
        sd = float((t * d).sum() / d.sum())
        lam_tri = z / (1 - R)
        lam = implied_lambda(dirty, t, cf, ts, dfs)
        rows.append(dict(bond_id=bid, cur=x.currency, rating=x.rating, mat=x.maturity_date, ytm=tab.loc[bid, "ytm"], z_bp=z * 1e4, sdur=sd,
                         lam_tri=lam_tri, lam=lam, pd5=1 - np.exp(-lam_tri * 5), T=t[-1]))
    df = pd.DataFrame(rows).set_index("bond_id")
    pd.set_option("display.width", 200)
    print(df.round(4).to_string())
    print(df.groupby("rating")[["z_bp", "lam_tri", "pd5"]].median().round(4))
    print(df.groupby(["cur", "rating"])["z_bp"].median().round(1))
