"""Purpose-built files for C7.1 and C7.2 (and their drills).

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c7a/make_c71_files.py <out dir>

Writes:
  bond_accounts.csv     six families' bond accounts (client_id, client, currency, bond_id, face), each in the
                        family's base currency. Used by C7.1 master and C7.2.
  custodian_bonds.csv   the custodian's month-end valuation of every bond on the firm's list, 30 October 2026:
                        bond_id, face, clean_price (3 dp), accrued (per 100, 6 dp), market_value (2 dp).

Planted in the custodian file (the C7.1 apply's reconciliation finds them):
  * USD corporates VHB039 to VHB048: accrued on 30/360 (US bond basis) instead of ACT/ACT ("day count");
  * every ZAR bond (VHB049 to VHB064) and VHB029: valued for settlement on Monday 2 November 2026 at the
    yield implied by the firm's clean price ("settlement date"); VHB029 pays its coupon on Sunday 1 November,
    so its custodian value is ex-coupon;
  * VHB008, VHB012, VHB031: the dirty price written in the clean column ("accrued in price");
  * VHB010, VHB025, VHB036: a different clean price from the custodian's vendor ("price");
  * everything else agrees with the firm to the cent.

The C7.1 apply's rules compare clean prices within 0.0006 (they are rounded to 3 dp here; the largest rounding of a
"settlement date" row is 0.00048) and values within 0.05. Accrued interest is rounded to 6 dp per 100, so on a very
large face (ZAR 20 million and up) rounding alone approaches 0.05 in value: do not plant an "agrees" row there.
"""
from __future__ import annotations

import csv
import sys
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from ref import SETTLE, bond_flows, dirty_from_yield, load_bonds, schedule, ytm_from_dirty  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
T_PLUS_1 = "2026-11-02"

ACCOUNTS = [
    ("C036", "Whitcombe Family", "GBP", {"VHB017": 600_000, "VHB023": 400_000, "VHB027": 300_000, "VHB029": 250_000, "VHB018": 250_000}),
    ("C011", "Sinclair Trust", "GBP", {"VHB019": 175_000, "VHB020": 300_000, "VHB021": 300_000, "VHB022": 225_000}),
    ("C005", "Thackeray Trust", "USD", {"VHB033": 1_000_000, "VHB035": 800_000, "VHB037": 600_000, "VHB045": 500_000, "VHB047": 400_000}),
    ("C022", "Chen-Whitfield Family", "USD", {"VHB039": 600_000, "VHB041": 400_000, "VHB044": 500_000, "VHB038": 1_000_000}),
    ("C009", "Brandt Family Trust", "EUR", {"VHB001": 1_500_000, "VHB003": 1_000_000, "VHB005": 800_000, "VHB011": 600_000, "VHB013": 500_000}),
    ("C013", "Kruger Family", "ZAR", {"VHB049": 15_000_000, "VHB051": 12_000_000, "VHB053": 8_000_000, "VHB063": 10_000_000}),
]


def thirty360(d1: str, d2: str) -> int:
    a, b = date.fromisoformat(d1), date.fromisoformat(d2)
    day1, day2 = min(a.day, 30), b.day
    if day1 == 30 and day2 == 31:
        day2 = 30
    return 360 * (b.year - a.year) + 30 * (b.month - a.month) + (day2 - day1)


def accrued(coupon, f, maturity, settle, convention="ACT/ACT"):
    dates, prev = schedule(maturity, settle, f)
    nxt = dates[0]
    act = (date.fromisoformat(settle) - date.fromisoformat(prev)).days
    if convention == "ACT/ACT":
        period = (date.fromisoformat(nxt) - date.fromisoformat(prev)).days
        return 100 * coupon / f * act / period
    if convention == "30/360":
        return 100 * coupon / f * thirty360(prev, settle) / (360 / f)
    if convention == "ACT/365":
        return 100 * coupon * act / 365
    raise ValueError(convention)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    bonds = load_bonds()
    with open(OUT / "bond_accounts.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["client_id", "client", "currency", "bond_id", "face"])
        for cid, name, cur, holding in ACCOUNTS:
            for bid, face in holding.items():
                assert bonds.loc[bonds.bond_id == bid, "currency"].item() == cur
                w.writerow([cid, name, cur, bid, face])

    rng = np.random.default_rng(20261130)
    day_count = {f"VHB0{n}" for n in range(39, 49)}
    settlement = {f"VHB0{n}" for n in range(49, 65)} | {"VHB029"}
    in_price = {"VHB008", "VHB012", "VHB031"}
    vendor = {"VHB010": -0.300, "VHB025": 0.250, "VHB036": -0.050}
    rows = []
    for r in bonds.itertuples():
        scale = 10 if r.currency == "ZAR" else 1
        face = int(rng.integers(5, 41)) * 50_000 * scale
        clean, acc = r.clean_price, accrued(r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE)
        if r.bond_id in day_count:
            acc = accrued(r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE, "30/360")
        elif r.bond_id in settlement:
            t, cf, w0, a0 = bond_flows(r.coupon_rate, r.coupons_per_year, r.maturity_date, SETTLE)
            y = ytm_from_dirty(r.clean_price + a0, t, cf, r.coupons_per_year)
            t2, cf2, w2, a2 = bond_flows(r.coupon_rate, r.coupons_per_year, r.maturity_date, T_PLUS_1)
            clean = round(dirty_from_yield(y, t2, cf2, r.coupons_per_year) - a2, 3)
            acc = a2
        elif r.bond_id in in_price:
            clean = round(r.clean_price + acc, 3)
        elif r.bond_id in vendor:
            clean = round(r.clean_price + vendor[r.bond_id], 3)
        acc = round(acc, 6)
        value = round(face / 100 * (clean + acc), 2)
        rows.append([r.bond_id, face, f"{clean:.3f}", f"{acc:.6f}", f"{value:.2f}"])
    with open(OUT / "custodian_bonds.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["bond_id", "face", "clean_price", "accrued", "market_value"])
        w.writerows(rows)
    print("wrote", OUT / "bond_accounts.csv", OUT / "custodian_bonds.csv")


if __name__ == "__main__":
    main()
