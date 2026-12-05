"""Purpose-built files for C7.6 to C7.10, C7.P1 and C7.B1 (deterministic; no random draws unless seeded).

    backend/sandbox/.venv/bin/python content/datasets/generators/lesson_files/c7b/make_files.py

Writes into the lesson folders. Every quote sheet is generated from a stated smile and checked here for static
arbitrage (calls decreasing and convex in strike, every price inside its no-arbitrage bounds) apart from the rows
planted on purpose, which are listed below.

bank_quotes.csv (C7.6 master, C7.7 apply)
    The bank's indicative mid prices on Monday 10 August 2026 for two-year European options on Halcyon Data (HLD),
    expiring Thursday 10 August 2028: strike, call, put, EUR per share, 2 dp. Spot 38.07 (prices.csv). Rate: the
    EUR zero at T = 731/365 off C7.3's curve (2.5135%). The bank prices with a stock-borrow charge of 1.0% a year
    (an income yield q = 0.01 in Black-Scholes-Merton) and the smile vol(k) = 0.50 - 0.10 k + 0.06 k^2,
    k = ln(K / F), F = S exp((r - q) T). Planted: the 44.00 call is typed 8.06 instead of 8.60 (transposed
    digits), so that strike violates put-call parity.
term_sheet.csv (C7.6 apply)
    Three structures the bank offered on Isobel Penrose's 1,500,000 shares, legs at the bank's own prices.
index_quotes_2025.csv, index_quotes_2026.csv (C7.9)
    The bank's one-year OTC options on the v1 universe index (market/index.csv, USD): out-of-the-money puts below
    spot and calls at and above, strikes 70% to 130% of spot in steps of 5% (rounded to whole points), prices in
    index points, 2 dp. 30 October 2025 (expiry 30 October 2026, T = 1) and 30 October 2026 (expiry 29 October 2027,
    T = 364/365); r is the USD zero at T; q = 0. Smiles in k = ln(K / F): 2025 vol = a - 0.25 k + 0.10 k^2,
    2026 vol = a - 0.35 k + 0.15 k^2, with a solved so that the 90% put costs exactly 3.00% and 6.00% of spot.
index_quotes_dirty.csv (C7.9 master): the 2026 sheet with three planted bad rows: the 75% put at 0.00 (on its lower
    bound), the 130% call at spot + 5 (above its upper bound, the index itself) and an extra 60% call quoted 15 points
    below its lower bound S - K exp(-rT).
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("c7b_ref", HERE / "ref.py")
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)

LESSONS = Path("content/lessons/C7")


def write(df: pd.DataFrame, *targets: str) -> None:
    for target in targets:
        path = LESSONS / target
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)


def check_sheet(strikes, calls, puts, S, T, r, q, skip=()):
    """Static no-arbitrage on a sheet: bounds, calls decreasing and convex in strike."""
    keep = [i for i in range(len(strikes)) if strikes[i] not in skip]
    K = np.array([strikes[i] for i in keep])
    C = np.array([calls[i] for i in keep]) if calls is not None else None
    for i in keep:
        if calls is not None:
            lo, hi = ref.bounds("call", S, strikes[i], T, r, q)
            assert lo < calls[i] < hi, ("call bounds", strikes[i])
        if puts is not None:
            lo, hi = ref.bounds("put", S, strikes[i], T, r, q)
            assert lo < puts[i] < hi, ("put bounds", strikes[i])
    if C is not None:
        assert np.all(np.diff(C) < 0), "calls must fall with strike"
        slopes = np.diff(C) / np.diff(K)
        assert np.all(np.diff(slopes) > -1e-9), "calls must be convex in strike"


# ---------------------------------------------------------------- HLD, 10 August 2026
OFFER, EXPIRY = "2026-08-10", "2028-08-10"
S0 = 38.07
T0 = ref.year_fraction(OFFER, EXPIRY)
R0 = ref.zero_rate("EUR", OFFER, T0)
BORROW = 0.01
F0 = S0 * math.exp((R0 - BORROW) * T0)


def bank_vol(K, F=F0):
    k = math.log(K / F)
    return 0.50 - 0.10 * k + 0.06 * k * k


strikes = [float(k) for k in range(20, 66, 2)]
calls = [round(ref.bs("call", S0, K, T0, R0, bank_vol(K), BORROW), 2) for K in strikes]
puts = [round(ref.bs("put", S0, K, T0, R0, bank_vol(K), BORROW), 2) for K in strikes]
check_sheet(strikes, calls, puts, S0, T0, R0, BORROW)
TYPO = 44.0
i = strikes.index(TYPO)
assert calls[i] == 8.60
calls[i] = 8.06                                           # 8.60 with its digits transposed
bank = pd.DataFrame({"strike": strikes, "call": calls, "put": puts})
write(bank, "C7.6/master/files/bank_quotes.csv", "C7.7/apply/files/bank_quotes.csv")

price = {(row.strike, "call"): row.call for row in bank.itertuples()} | {(row.strike, "put"): row.put for row in bank.itertuples()}
legs = [
    ("protective put", "put", 32.0, 1),
    ("collar", "put", 32.0, 1), ("collar", "call", 48.0, -1),
    ("seagull", "put", 32.0, 1), ("seagull", "put", 24.0, -1), ("seagull", "call", 48.0, -1),
]
term = pd.DataFrame([{"structure": s, "kind": k, "strike": K, "quantity": q, "premium": price[(K, k)]} for s, k, K, q in legs])
write(term, "C7.6/apply/files/term_sheet.csv")

# ---------------------------------------------------------------- index, 30 October 2025 and 2026
lv = ref.index_levels()
SHEETS = {}
for day, expiry, b, c, target in (("2025-10-30", "2026-10-30", -0.25, 0.10, 0.03), ("2026-10-30", "2027-10-29", -0.35, 0.15, 0.06)):
    S = float(lv[day])
    T = ref.year_fraction(day, expiry)
    r = ref.zero_rate("USD", day, T)
    F = S * math.exp(r * T)
    vol = lambda K, a: a + b * math.log(K / F) + c * math.log(K / F) ** 2  # noqa: E731
    K90 = round(0.9 * S)
    a = brentq(lambda a: ref.bs("put", S, K90, T, r, vol(K90, a)) - target * S, 0.01, 1.0, xtol=1e-14)
    rows = []
    for pct in range(70, 131, 5):
        K = float(round(pct / 100 * S))
        kind = "put" if K < S else "call"
        rows.append({"strike": K, "kind": kind, "price": round(ref.bs(kind, S, K, T, r, vol(K, a)), 2)})
    sheet = pd.DataFrame(rows)
    calls_all = [round(ref.bs("call", S, K, T, r, vol(K, a)), 6) for K in sheet.strike]
    check_sheet(list(sheet.strike), calls_all, None, S, T, r, 0.0)
    for row in sheet.itertuples():
        lo, hi = ref.bounds(row.kind, S, row.strike, T, r)
        assert lo < row.price < hi
    SHEETS[day] = (sheet, S, T, r, a)
    print(day, "S", S, "T", round(T, 6), "r", round(r, 6), "a", round(a, 6), "90% strike", K90)

write(SHEETS["2025-10-30"][0], "C7.9/apply/files/index_quotes_2025.csv", "C7.9/files/index_quotes_2025.csv")
write(SHEETS["2026-10-30"][0], "C7.9/apply/files/index_quotes_2026.csv", "C7.9/files/index_quotes_2026.csv")

# the dirty sheet for the master: three planted rows
dirty, S, T, r, _ = SHEETS["2026-10-30"]
dirty = dirty.copy()
dirty.loc[dirty.strike == round(0.75 * S), "price"] = 0.00              # a zero price: no quote, below every bound
dirty.loc[dirty.strike == round(1.30 * S), "price"] = round(S + 5, 2)  # a call above the share price: a stray fat finger
# a deep in-the-money call quoted below its lower bound, S - K exp(-rT)
dirty = pd.concat([dirty, pd.DataFrame([{"strike": float(round(0.60 * S)), "kind": "call", "price": round(S - 0.60 * S * math.exp(-r * T) - 15, 2)}])], ignore_index=True)
dirty = dirty.sort_values("strike").reset_index(drop=True)
write(dirty, "C7.9/master/files/index_quotes_dirty.csv")

if __name__ == "__main__":
    print("HLD offer: S", S0, "T", T0, "r", round(R0, 6), "F(bank)", round(F0, 4))
    print(bank.to_string())
    print(term.to_string())
    print(dirty.to_string())


# ---------------------------------------------------------------- C7.B1: the founder's family on 30 October 2026
# hld_quotes_2027.csv, hld_quotes_2028.csv: the bank's out-of-the-money mid prices (puts below spot, calls at and above)
#   for European Halcyon options expiring 29 October 2027 (T = 364/365) and 10 August 2028 (T = 650/365); spot 46.14;
#   r the EUR zero at T; the bank's borrow charge q = 0.01; smile vol(k) = 0.47 - 0.10 k + 0.06 k^2, k = ln(K / F).
# penrose.json: the family's shares, collar, gilt ladder, liabilities and euro income (all invented for the lesson).
import json  # noqa: E402

TODAY, S1, Q1 = "2026-10-30", 46.14, 0.01
for expiry, name in (("2027-10-29", "hld_quotes_2027.csv"), ("2028-08-10", "hld_quotes_2028.csv")):
    T = ref.year_fraction(TODAY, expiry)
    r = ref.zero_rate("EUR", TODAY, T)
    F = S1 * math.exp((r - Q1) * T)
    rows = []
    for K in [float(k) for k in range(24, 72, 2)]:
        kind = "put" if K < S1 else "call"
        vol = 0.47 - 0.10 * math.log(K / F) + 0.06 * math.log(K / F) ** 2
        rows.append({"strike": K, "kind": kind, "price": round(ref.bs(kind, S1, K, T, r, vol, Q1), 2)})
    sheet = pd.DataFrame(rows)
    check_sheet(list(sheet.strike), [ref.bs("call", S1, K, T, r, 0.47 - 0.10 * math.log(K / F) + 0.06 * math.log(K / F) ** 2, Q1)
                                     for K in sheet.strike], None, S1, T, r, Q1)
    for row in sheet.itertuples():
        lo, hi = ref.bounds(row.kind, S1, row.strike, T, r, Q1)
        assert lo < row.price < hi, row
    for part in ("part1", "part2", "part3"):
        write(sheet, f"C7.B1/{part}/files/{name}")

penrose = {
    "client": "The Penrose family",
    "base_currency": "GBP",
    "valuation_date": TODAY,
    "shares": {"ticker": "HLD", "currency": "EUR", "quantity": 1500000},
    "collar": {"expiry": "2028-08-10", "put_strike": 32.0, "call_strike": 50.0, "quantity": 1500000,
               "note": "bought 32 puts and sold 50 calls on 10 August 2026 at no premium; lock-up to 10 August 2028"},
    "ladder": [{"bond_id": "VHB017", "face": 400000}, {"bond_id": "VHB023", "face": 300000}, {"bond_id": "VHB018", "face": 450000},
               {"bond_id": "VHB024", "face": 250000}, {"bond_id": "VHB019", "face": 400000}],
    "liabilities": ([{"date": f"{y}-09-01", "amount": 96000, "purpose": "school fees"} for y in range(2027, 2034)]
                    + [{"date": f"{y}-03-01", "amount": 150000, "purpose": "care home"} for y in range(2027, 2033)]),
    "euro_income": [{"date": d, "amount": 300000} for d in ("2027-01-29", "2027-04-30", "2027-07-30", "2027-10-29")],
}
penrose["liabilities"].sort(key=lambda x: x["date"])
for part in ("part1", "part2", "part3"):
    path = LESSONS / f"C7.B1/{part}/files/penrose.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(penrose, indent=2) + "\n")
