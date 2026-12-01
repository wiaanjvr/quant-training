"""Build the A5.P1 week of deliveries from the frozen v1 data.

Writes inbox/<date>/{securities,prices,positions}.csv + manifest.json for 26-30 October 2026,
and redelivery/2026-10-29/ (delivery 2), into each part's files/ folder.
"""
import csv
import io
import json
import shutil
import sqlite3
from pathlib import Path

ROOT = Path("/Users/wiaanjvr/Documents/quant-training")
DB = ROOT / "content/datasets/v1/firm.db"
LESSON = ROOT / "content/lessons/A5/A5.P1"
DAYS = ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"]
RENAME_ON = "2026-10-28"
OLD, NEW = ("LDR", "Lindisfarne Retail"), ("LFG", "Lindisfarne Group")
STALE = ("PNF", "2026-10-27", "2026-10-26")  # ticker, date delivered stale, date whose close is repeated
DUPLICATE = ("ACC0049", "HBR")  # 29th, delivery 1: sent twice, before and after Tuesday's purchase
MESSY = {  # (account, ticker) -> as the custodian writes it (from the frozen month-end statement)
    ("ACC0034", "BMH"): "bmh",
    ("ACC0048", "YRP"): " YRP",
    ("ACC0057", "YRP"): "YRP ",
    ("ACC0061", "CGP"): "Cgp",
    ("ACC0063", "MMU"): "  mmu ",
    ("ACC0070", "HRL"): " Hrl",
}

con = sqlite3.connect(DB)
securities = con.execute("SELECT ticker, name, currency, listed FROM securities ORDER BY listed, ticker").fetchall()
security_id = {t: f"SEC{i:04d}" for i, (t, *_rest) in enumerate(securities, start=1)}
currency = {t: c for t, _n, c, _l in securities}
closes = {(d, t): c for d, t, c in con.execute("SELECT date, ticker, close FROM prices WHERE date >= '2026-10-01'")}
trades = con.execute(
    "SELECT date, account_id, ticker, type, quantity FROM transactions WHERE type IN ('BUY','SELL') ORDER BY transaction_id"
).fetchall()
holdings = {(a, t): q for a, t, q in con.execute("SELECT account_id, ticker, quantity FROM holdings")}


def ticker_on(ticker, day):
    return NEW[0] if ticker == OLD[0] and day >= RENAME_ON else ticker


def positions_on(day):
    book = {}
    for date, account, ticker, kind, quantity in trades:
        if date > day:
            break
        book[(account, ticker)] = book.get((account, ticker), 0) + (quantity if kind == "BUY" else -quantity)
    return {k: v for k, v in sorted(book.items()) if v != 0}


assert positions_on("2026-10-30") == dict(sorted(holdings.items())), "replay does not reproduce holdings"


def qty_text(q):
    return f"{q:,}"


def csv_text(header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()


def cents(x):
    return round(x * 100)


def build_day(day, delivery):
    # securities: the vendor's reference file, full universe, sorted by ticker as of the day
    sec_rows = []
    for t, name, ccy, _listed in securities:
        tk = ticker_on(t, day)
        nm = NEW[1] if tk == NEW[0] else name
        sec_rows.append((security_id[t], tk, nm, ccy))
    sec_rows.sort(key=lambda r: r[1])

    # prices: every close for the day, by ticker; PNF stale on the 27th; the 29th carries the correction
    price_rows = []
    for t, *_rest in securities:
        close = closes[(day, t)]
        if (t, day) == (STALE[0], STALE[1]):
            close = closes[(STALE[2], t)]
        price_rows.append((day, ticker_on(t, day), f"{close:.2f}"))
    price_rows.sort(key=lambda r: r[1])
    if day == "2026-10-29":
        price_rows.append((STALE[1], STALE[0], f"{closes[(STALE[1], STALE[0])]:.2f}"))

    # positions: the custodian's book at the close
    book = positions_on(day)
    pos = []
    for (account, t), q in book.items():
        tk = ticker_on(t, day)
        written = MESSY.get((account, t), tk)
        pos.append((account, tk, written, q, t))
    pos.sort(key=lambda r: (r[0], r[1]))
    rows = [(a, w, qty_text(q)) for a, _tk, w, q, _t in pos]
    control_rows = [(a, t, q) for a, _tk, _w, q, t in pos]
    if day == "2026-10-29" and delivery == 1:
        account, t = DUPLICATE
        before = book[(account, t)] - 1200  # the purchase of 1,200 on the 27th
        index = next(i for i, r in enumerate(rows) if r[0] == account and r[1] == t)
        rows.insert(index + 1, (account, t, qty_text(before)))
        control_rows.append((account, t, before))

    mv = {}
    for account, t, q in control_rows:
        mv[currency[t]] = mv.get(currency[t], 0) + q * cents(closes[(day, t)])
    manifest = {
        "business_date": day,
        "delivery": delivery,
        "files": {"securities.csv": len(sec_rows), "prices.csv": len(price_rows), "positions.csv": len(rows)},
        "controls": {
            "positions.quantity": sum(q for _a, _t, q in control_rows),
            **{f"market_value.{c}": mv[c] / 100 for c in sorted(mv)},
        },
    }
    return {
        "securities.csv": csv_text(["security_id", "ticker", "name", "currency"], sec_rows),
        "prices.csv": csv_text(["price_date", "ticker", "close"], price_rows),
        "positions.csv": csv_text(["account_id", "ticker", "quantity"], rows),
        "manifest.json": json.dumps(manifest, indent=2) + "\n",
    }


def write(folder, files):
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")


for part in ["part1", "part2", "part3"]:
    files = LESSON / part / "files"
    for sub in ["inbox", "redelivery"]:
        shutil.rmtree(files / sub, ignore_errors=True)
    for day in DAYS:
        write(files / "inbox" / day, build_day(day, 1))
    write(files / "redelivery" / "2026-10-29", build_day("2026-10-29", 2))

# a summary for the author
for day in DAYS:
    m = json.loads(build_day(day, 1)["manifest.json"])
    print(day, m["files"], m["controls"])
m = json.loads(build_day("2026-10-29", 2)["manifest.json"])
print("29/2", m["files"], m["controls"])
print("PNF stale", closes[("2026-10-26", "PNF")], "true", closes[("2026-10-27", "PNF")])
q27 = sum(q for (a, t), q in positions_on("2026-10-27").items() if t == "PNF")
print("PNF shares on 27th", q27, "MV diff", round(q27 * (closes[("2026-10-26", "PNF")] - closes[("2026-10-27", "PNF")]), 2))
print("security ids", security_id["LDR"], security_id["PNF"], security_id["HBR"])
