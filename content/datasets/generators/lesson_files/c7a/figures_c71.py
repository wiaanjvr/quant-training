"""Every figure in C7.1's prose, questions and dialogue (run from the repository root, sandbox python)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import *  # noqa
from make_c71_files import accrued, ACCOUNTS


def newton(clean, c, f, m, settle, start=None):
    t, cf, w, a = bond_flows(c, f, m, settle)
    target = clean + a
    y = c if start is None else start
    for k in range(1, 60):
        disc = (1 + y / f) ** (-f * t)
        p = (cf * disc).sum()
        d = -(t * cf * disc).sum() / (1 + y / f)
        step = (p - target) / d
        y -= step
        if abs(step) < 1e-14:
            return y, k
    raise RuntimeError


b = load_bonds().set_index("bond_id")
tab = bond_table().set_index("bond_id")
print("VHB045 accrued ACT/ACT, 30/360, ACT/365:", [round(accrued(0.04875, 2, "2031-11-01", SETTLE, cv), 6) for cv in ("ACT/ACT", "30/360", "ACT/365")])
print("VHB045 30/360 days", __import__("make_c71_files").thirty360("2026-05-01", SETTLE), "ACT days", days("2026-05-01", SETTLE), "period", days("2026-05-01", "2026-11-01"))
print("VHB045 30/360 minus ACT/ACT on USD 1.75m face:", round((accrued(0.04875, 2, "2031-11-01", SETTLE, "30/360") - accrued(0.04875, 2, "2031-11-01", SETTLE)) * 17_500, 4),
      "(the custodian file, accrued rounded to 6 dp and value to the cent, differs from the firm by 226.66)")
for bid in ("VHB029", "VHB063", "VHB021", "VHB045"):
    x = b.loc[bid]
    t, cf, w, a = bond_flows(x.coupon_rate, x.coupons_per_year, x.maturity_date, SETTLE)
    y = tab.loc[bid, "ytm"]
    t2, cf2, w2, a2 = bond_flows(x.coupon_rate, x.coupons_per_year, x.maturity_date, "2026-11-02")
    d2 = dirty_from_yield(y, t2, cf2, x.coupons_per_year)
    print(bid, "w", round(w, 6), "acc", round(a, 6), "dirty", round(a + x.clean_price, 4), "ytm", round(y, 6),
          "| 2 Nov: acc", round(a2, 6), "dirty", round(d2, 4), "clean", round(d2 - a2, 4), "newton steps", newton(x.clean_price, x.coupon_rate, x.coupons_per_year, x.maturity_date, SETTLE)[1])
steps = [newton(r.clean_price, r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE)[1] for r in b.itertuples()]
print("newton steps over 64 bonds: max", max(steps), "min", min(steps))
# Newton path for VHB021 from its coupon
x = b.loc["VHB021"]; t, cf, w, a = bond_flows(x.coupon_rate, 2, x.maturity_date, SETTLE)
y = x.coupon_rate
for k in range(6):
    disc = (1 + y / 2) ** (-2 * t); p = (cf * disc).sum(); d = -(t * cf * disc).sum() / (1 + y / 2)
    print("VHB021 newton", k, round(y, 10), "price err", p - (x.clean_price + a))
    y -= (p - x.clean_price - a) / d
# Newton started far from the answer (explore e2): slope at 30% and where the first tangent lands; steps from 20%
for start in (0.30, 0.20):
    disc = (1 + start / 2) ** (-2 * t); p = (cf * disc).sum(); d = -(t * cf * disc).sum() / (1 + start / 2)
    print("VHB021 from", start, "slope", round(d, 3), "first step lands at", round(start - (p - x.clean_price - a) / d, 4))
# account yields against value-weighted averages for every family (C7.1 master debrief)
for cid, name, cur, holding in ACCOUNTS:
    f = int(b.loc[next(iter(holding)), "coupons_per_year"])
    parts = [(face / 100, *bond_flows(b.loc[k].coupon_rate, f, b.loc[k].maturity_date, SETTLE)) for k, face in holding.items()]
    value = sum(face / 100 * tab.loc[k, "dirty"] for k, face in holding.items())
    acct = brentq(lambda yy: sum(sc * dirty_from_yield(yy, tt, cc, f) for sc, tt, cc, ww, aa in parts) - value, -0.9 * f, 5.0, xtol=1e-15)
    avg = sum(face / 100 * tab.loc[k, "dirty"] * tab.loc[k, "ytm"] for k, face in holding.items()) / value
    print(cid, name, "account", round(acct, 6), "average", round(avg, 6), "average minus account bp", round((avg - acct) * 1e4, 2))
# zero coupon EUR at 101.20 maturing 2028-06-15, negative yield
t, cf, w, a = bond_flows(0.0, 1, "2028-06-15", SETTLE)
print("zero 2028 at 101.20 ytm", ytm_from_dirty(101.20, t, cf, 1), "t", t)
print("newton zero", newton(101.20, 0.0, 1, "2028-06-15", SETTLE))
# distressed: VHB041-like at 41
x = b.loc["VHB041"]; print("VHB041 at 41:", newton(41.0, x.coupon_rate, 2, x.maturity_date, SETTLE))
# annual effective
for bid in ("VHB063", "VHB011", "VHB045"):
    y = tab.loc[bid, "ytm"]; f = b.loc[bid, "coupons_per_year"]
    print(bid, "ytm", round(y, 6), "annual eff", round((1 + y / f) ** f - 1, 6))
# vectorised price VHB017 at several yields
x = b.loc["VHB017"]; t, cf, w, a = bond_flows(x.coupon_rate, 2, x.maturity_date, SETTLE)
ys = np.array([0.02, 0.03, 0.04])
print("VHB017 t", t, "cf", cf, "w", w)
print("VHB017 dirty at", ys, (cf[None, :] * (1 + ys[:, None] / 2) ** (-2 * t[None, :])).sum(axis=1))
