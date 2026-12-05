"""Every figure in C7.3's prose, questions and dialogue (run from the repository root, sandbox python)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import *  # noqa

CURVES = pd.read_csv(f"{ROOT}/finance/yield_curves.csv")
b = load_bonds().set_index("bond_id")
tab = bond_table().set_index("bond_id")


def quotes_on(cur, day):
    c = CURVES[(CURVES.currency == cur) & (CURVES.date == day)]
    return dict(zip(c.tenor, c["yield"]))


def curve_price(ts, dfs, bid, settle=SETTLE):
    x = b.loc[bid]
    t, cf, w, a = bond_flows(x.coupon_rate, x.coupons_per_year, x.maturity_date, settle)
    return float((cf * discount(ts, dfs, t)).sum())


def krd(bid, q, cur, settle=SETTLE, h=1e-4):
    out = {}
    ts, dfs = bootstrap(q, cur)
    p = curve_price(ts, dfs, bid, settle)
    for k in q:
        up = dict(q); up[k] += h
        dn = dict(q); dn[k] -= h
        pu = curve_price(*bootstrap(up, cur), bid, settle)
        pd_ = curve_price(*bootstrap(dn, cur), bid, settle)
        out[k] = -(pu - pd_) / (2 * h * p)
    return out


if __name__ == "__main__":
    for cur in ("USD", "GBP", "EUR", "ZAR"):
        q = quotes_on(cur, SETTLE); ts, dfs = bootstrap(q, cur)
        z = zero_rates(ts, dfs)
        fwd = lambda t1, t2: float(np.log(discount(ts, dfs, t1) / discount(ts, dfs, t2)) / (t2 - t1))
        print(cur, "rows", len(ts), "slope 10Y-3M bp", round((q["10Y"] - q["3M"]) * 1e4, 1),
              "z2", round(float(-np.log(discount(ts, dfs, 2)) / 2), 6), "z10", round(float(-np.log(discount(ts, dfs, 10)) / 10), 6),
              "1y1y", round(fwd(1, 2), 6), "5y5y", round(fwd(5, 10), 6), "10y20y", round(fwd(10, 30), 6))
        govs = [i for i in b.index if b.loc[i, "currency"] == cur and b.loc[i, "kind"] == "government"]
        for g in govs:
            model = curve_price(ts, dfs, g); market = tab.loc[g, "dirty"]
            x = b.loc[g]; t, cf, w, a = bond_flows(x.coupon_rate, x.coupons_per_year, x.maturity_date, SETTLE)
            ym = ytm_from_dirty(model, t, cf, x.coupons_per_year)
            print("   ", g, x.maturity_date, "market", round(market, 4), "model", round(model, 4), "diff", round(market - model, 4),
                  "yield gap bp", round((tab.loc[g, "ytm"] - ym) * 1e4, 2))
    # forwards around pillars, USD
    q = quotes_on("USD", SETTLE); ts, dfs = bootstrap(q, "USD")
    for a_, b_ in [(4.5, 5.0), (5.0, 5.5), (9.5, 10.0), (10.0, 10.5), (1.5, 2.0), (2.0, 2.5)]:
        print("USD fwd", a_, b_, round(float(np.log(discount(ts, dfs, a_) / discount(ts, dfs, b_)) / (b_ - a_)), 6))
    # shapes by date
    for day in ("2023-12-29", "2024-06-28", "2025-06-30", "2026-10-30"):
        for cur in ("USD", "GBP", "EUR", "ZAR"):
            q = quotes_on(cur, day)
            if q:
                s = (q["10Y"] - q["3M"]) * 1e4
                print(day, cur, round(s, 1), "normal" if s > 25 else "inverted" if s < -25 else "flat")
    # the rand slope over the whole history: not steep throughout (flat in January 2024)
    zq = CURVES[CURVES.currency == "ZAR"].pivot(index="date", columns="tenor", values="yield")
    zs = (zq["10Y"] - zq["3M"]) * 1e4
    print("ZAR slope bp: min", round(zs.min(), 1), "on", zs.idxmin(), "max", round(zs.max(), 1), "end 2023", round(zs["2023-12-29"], 1))
    # KRD of bullet and barbell
    q = quotes_on("USD", SETTLE)
    for bid in ("VHB033", "VHB035", "VHB038", "VHB036", "VHB037", "VHB034"):
        k = krd(bid, q, "USD")
        print(bid, {kk: round(v, 4) for kk, v in k.items()}, "sum", round(sum(k.values()), 4), "own mod", round(tab.loc[bid, "mod"], 4))
