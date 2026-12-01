"""Build the A5.9 daily position exports from transactions.csv and prices.csv (deterministic)."""
import csv
from pathlib import Path

import pandas as pd

M = Path("/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market")
L = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/A5/A5.9")

tx = pd.read_csv(M / "transactions.csv", dtype={"transaction_id": str})
prices = pd.read_csv(M / "prices.csv")
sec = pd.read_csv(M / "securities.csv")
trades = tx[tx.type.isin(["BUY", "SELL"])].copy()
trades["signed"] = trades.quantity.where(trades.type == "BUY", -trades.quantity)


def snapshot(day):
    t = trades[trades.date <= day]
    q = t.groupby(["account_id", "ticker"]).signed.sum()
    q = q[q != 0].astype(int).rename("quantity").reset_index()
    p = prices[prices.date == day][["ticker", "close"]]
    q = q.merge(p, on="ticker", how="left").merge(sec[["ticker", "currency"]], on="ticker")
    q["market_value"] = (q.quantity * q.close).round(2)
    return q.sort_values(["account_id", "ticker"]).reset_index(drop=True)


DAYS = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
SNAP = {d: snapshot(d) for d in DAYS}
hold = pd.read_csv(M / "holdings.csv")
chk = SNAP["2026-10-30"].merge(hold, on=["account_id", "ticker"], suffixes=("", "_h"))
assert len(chk) == 607 and (chk.quantity == chk.quantity_h).all() and ((chk.market_value - chk.market_value_h).abs() < 0.005).all()


def write(path, header, rows, trailer=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
        if trailer:
            w.writerow(trailer)


def dated_rows(day):
    s = SNAP[day]
    return [[day, r.account_id, r.ticker, int(r.quantity), f"{r.market_value:.2f}", r.currency] for r in s.itertuples()]


HEADER_DATED = ["as_of", "account_id", "ticker", "quantity", "market_value", "currency"]

# ---- Explore and Implement: one file per day, the date on every row --------------------------
for folder in [L / "files", L / "implement" / "files" / "exports"]:
    for day in ["2026-10-27", "2026-10-28"]:
        write(folder / f"positions_{day}.csv", HEADER_DATED, dated_rows(day))

damaged = dated_rows("2026-10-29")
DAMAGED_INDEX = 302  # data row 303, line 304 of the file
damaged[DAMAGED_INDEX] = list(damaged[DAMAGED_INDEX])
print("damaged row", damaged[DAMAGED_INDEX])
damaged[DAMAGED_INDEX][3] = "#VALUE!"
write(L / "implement" / "files" / "exports" / "positions_2026-10-29.csv", HEADER_DATED, damaged)
write(L / "implement" / "files" / "resent" / "positions_2026-10-29.csv", HEADER_DATED, dated_rows("2026-10-29"))

# ---- Master: the custodian's inbox, date in the file name, trailer with control totals ------
HEADER = ["account_id", "ticker", "quantity", "market_value", "currency"]


def plain_rows(day):
    s = SNAP[day]
    return [[r.account_id, r.ticker, str(int(r.quantity)), f"{r.market_value:.2f}", r.currency] for r in s.itertuples()]


def with_trailer(rows):
    return ["TRAILER", str(len(rows)), str(sum(int(r[2]) for r in rows))]


inbox = L / "master" / "files" / "inbox"
resent = L / "master" / "files" / "resent"
MASTER = {}
for day in DAYS:
    rows = plain_rows(day)
    if day == "2026-10-27":
        # a security the firm does not cover, inserted among ACC0012's positions
        at = next(i for i, r in enumerate(rows) if r[0] == "ACC0012" and r[1] > "HLX")
        rows.insert(at, ["ACC0012", "HLX", "10000", "125000.00", "EUR"])
    if day == "2026-10-29":
        # an account the firm does not have, after ACC0072's last position
        rows.append(["ACC0099", "ALD", "500", f"{500 * 65.0:.2f}", "USD"])
    MASTER[day] = rows
    if day == "2026-10-28":
        write(resent / f"positions_{day}.csv", HEADER, rows, with_trailer(rows))
        write(inbox / f"positions_{day}.csv", HEADER, rows[:300])  # the transfer stopped: no trailer
    else:
        write(inbox / f"positions_{day}.csv", HEADER, rows, with_trailer(rows))
for day, rows in MASTER.items():
    print(day, len(rows), sum(int(r[2]) for r in rows))
