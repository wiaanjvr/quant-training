"""Every figure in C7.2's prose, questions and dialogue (run from the repository root, sandbox python)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ref import *  # noqa
from make_c71_files import ACCOUNTS

b = load_bonds().set_index("bond_id")
tab = bond_table().set_index("bond_id")
mk = pd.read_csv(f"{ROOT}/environments/rate_shock_market.csv").set_index("date")
START, END = "2024-08-07", "2024-11-06"
moves = {c: (mk.loc[END, f"yield_{c.lower()}_2y"] - mk.loc[START, f"yield_{c.lower()}_2y"],
             mk.loc[END, f"yield_{c.lower()}_10y"] - mk.loc[START, f"yield_{c.lower()}_10y"]) for c in ("USD", "GBP", "EUR", "ZAR")}
print("moves bp", {c: (round(a * 1e4, 1), round(d * 1e4, 1)) for c, (a, d) in moves.items()})


def shift_for(currency, T):
    a, d = moves[currency]
    return float(np.interp(T, [2.0, 10.0], [a, d]))


def account_figures(holding, shock):
    V = dv01 = wd = wc = 0.0
    rep = first = second = 0.0
    for bid, face in holding.items():
        x = b.loc[bid]; f = x.coupons_per_year
        t, cf, w, a = bond_flows(x.coupon_rate, f, x.maturity_date, SETTLE)
        y = tab.loc[bid, "ytm"]
        p, mac, mod, conv = risk(y, t, cf, f)
        v = face / 100 * p
        dy = shock(x.currency, t[-1])
        newp = dirty_from_yield(y + dy, t, cf, f)
        V += v; dv01 += mod * v * 1e-4; wd += v * mod; wc += v * conv
        rep += face / 100 * (newp - p)
        first += -mod * dy * v
        second += (-mod * dy + 0.5 * conv * dy * dy) * v
    return V, dv01, wd / V, wc / V, rep, first, second


print("\nWhitcombe ladder by holding (Understand table): dirty value, Macaulay, modified")
for bid, face in ACCOUNTS[0][3].items():
    print(f"  {bid} {face / 100 * tab.loc[bid, 'dirty']:,.2f} {tab.loc[bid, 'mac']:.2f} {tab.loc[bid, 'mod']:.2f}")
print("\n+100bp parallel")
for cid, name, cur, h in ACCOUNTS:
    V, dv01, D, C, rep, fo, so = account_figures(h, lambda c, T: 0.01)
    print(f"{cid} {name:24s} {cur} V={V:,.2f} DV01={dv01:,.2f} D={D:.4f} C={C:.3f} rep={rep:,.2f} ({rep/V:.4%}) first={fo:,.2f} second={so:,.2f}")
print("\nrate shock")
for cid, name, cur, h in ACCOUNTS:
    V, dv01, D, C, rep, fo, so = account_figures(h, shift_for)
    print(f"{cid} {name:24s} {cur} V={V:,.2f} rep={rep:,.2f} ({rep/V:.4%}) first={fo:,.2f} ({fo/V:.4%}) second={so:,.2f} ({so/V:.4%}) err1={(fo-rep)/V:.4%} err2={(so-rep)/V:.4%}")

# closed-form example: 10-year 4% semi-annual at 5%
i, n, cf = 0.025, 20, 0.02
Dp = (1 + i) / i - (1 + i + n * (cf - i)) / (cf * ((1 + i) ** n - 1) + i)
print("\n10y 4% at 5%: periods", Dp, "years", Dp / 2)
t = np.arange(1, 21) / 2; c = np.full(20, 2.0); c[-1] += 100
print("check sum", risk(0.05, t, c, 2))
# q1: two payments, annual 5% bond at 5% yield, 2 years
pv = np.array([5 / 1.05, 105 / 1.05 ** 2]); print("q1 mac", (pv * [1, 2]).sum() / pv.sum())
print("q4", -7.5 * 0.01 + 0.5 * 70 * 0.0001)
for bid in ("VHB021", "VHB017", "VHB022"):
    print(bid, {k: round(float(tab.loc[bid, k]), 4) for k in ("ytm", "mac", "mod", "conv")}, "years to maturity", round(bond_flows(b.loc[bid].coupon_rate, 2, b.loc[bid].maturity_date, SETTLE)[0][-1], 4))
# zero-coupon 30 years at 4% semi: mac 30, conv
t = np.array([30.0]); c = np.array([100.0]); print("zero30", risk(0.04, t, c, 2))
# a year later for VHB021 at same yield
x = b.loc["VHB021"]
t, cf, w, a = bond_flows(x.coupon_rate, 2, x.maturity_date, "2027-10-29")
print("VHB021 a year on", risk(tab.loc["VHB021", "ytm"], t, cf, 2))
