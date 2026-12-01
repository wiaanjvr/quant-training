"""Build the custodian position export for A1.B2 (deterministic, hand-specified)."""
import csv, io, json, sys
from pathlib import Path

universe_path = Path(sys.argv[1])
out = Path(sys.argv[2])
prices = {}
for line in universe_path.read_text().splitlines()[1:]:
    if line.strip():
        f = [x.strip() for x in line.split(",")]
        prices[f[0].upper()] = (f[4], f[3])

def good(account, ticker, qty, **fmt):
    price, ccy = prices[ticker]
    mv = f"{qty * float(price):.2f}"
    return [account, ticker, str(qty), price, ccy, mv]

rows = []
def add(row): rows.append(row)

# VH-1001
r = good("VH-1001", "ALD", 12000); r[2] = "12,000"; r[5] = "797,160.00"; add(r)
add(good("VH-1001", "NGB", 8500))
add(good("VH-1001", "FNM", 30000))
add(good("VH-1001", "GRB", 150000))
add(good("VH-1001", "DNP", 25000))
add(["VH-1001", "HLX", "10000", "12.50", "USD", "125000.00"])            # unknown ticker
add(good("VH-1001", "KMP", 19000))
add(good("VH-1001", "EMW", 22000))
r = good("VH-1001", "SLP", 14000); r[1] = " slp "; r[4] = " eur"; add(r)
add(good("VH-1001", "CGP", 52000))
add(["VH-1001", "LDR", "15000", "0.00", "USD", "0.00"])                 # non-positive price
# VH-1003
add(good("VH-1003", "VRC", 9000))
add(good("VH-1003", "RVD", 60000))
add(good("VH-1003", "ASE", 80000))
add(["VH-1003", "", "5000", "10.00", "USD", "50000.00"])                 # missing ticker
add(good("VH-1003", "HBR", 220000))
add(good("VH-1003", "MSG", 6000))
add(["VH-1003", "tmh", "-5000", "39.45", "USD", "-197250.00"])           # non-positive quantity
add(good("VH-1003", "IRA", 11000))
add(good("VH-1003", "BSA", 13000))
add(["VH-1003", "BRE", "100000", "6.23", "GBP", "#N/A"])                # bad market value
r = good("VH-1003", "WRH", 7500); r[0] = "vh-1003"; add(r)
add(None)                                                               # blank line
# VH-1005
add(good("VH-1005", "CRA", 5000))
add(good("VH-1005", "CPM", 26000))
add(["VH-1005", " grb ", "40000", "10.80", "USD", "432000.00"])            # currency mismatch
add(good("VH-1005", "SLH", 18000))
add(good("VH-1005", "HRL", 40000))
add(good("VH-1005", "QLN", 4000))
add(["VH-1005", "KGN", "4000", "216.51", "ZAR", "860640.00"])            # market value break (86604.00)
add(good("VH-1005", "PNF", 35000))
add(good("VH-1005", "STC", 90000))
add(["VH-1005", "JNF", "0", "132.57", "USD", "0.00"])                  # non-positive quantity
add(good("VH-1005", "AMM", 7000))
add(good("VH-1005", "ABE", 16000))
# VH-1004
add(good("VH-1004", "MMU", 24000))
add(good("VH-1004", "OKG", 31000))
add(["VH-1004", "KSC", "n/a", "164.90", "USD", "0.00"])                # bad quantity
add(good("VH-1004", "THB", 20000))
add(good("VH-1004", "FEL", 12500))
add(["VH-1004", "ARDM", "3000", "", "USD", "312450.00"])                 # bad price
add(good("VH-1004", "BMH", 27500))
add(good("VH-1004", "LKD", 8000))
add(good("VH-1004", "MDO", 120000))
add(good("VH-1004", "MMU", 24000))                                       # duplicate position
add(good("VH-1004", "GWC", 64000))
add(good("VH-1004", "YRP", 9500))
add(["", "KSC", "3000", "164.90", "USD", "494700.00"])                   # missing account

buffer = io.StringIO()
writer = csv.writer(buffer, lineterminator="\n")
writer.writerow(["account", "ticker", "quantity", "price", "currency", "market_value"])
count = 0
for row in rows:
    if row is None:
        buffer.write("\n")
    else:
        writer.writerow(row)
        count += 1
writer.writerow(["TRAILER", str(count)])
out.mkdir(parents=True, exist_ok=True)
(out / "positions.csv").write_text(buffer.getvalue(), encoding="utf-8")
fx = {
    "as_of": "2026-11-27",
    "base": "USD",
    "source": "Meridian Rates, end-of-day fixing",
    "note": "US dollars per one unit of the currency",
    "rates": {"USD": 1.0, "GBP": 1.271, "EUR": 1.084, "ZAR": 0.0552},
}
(out / "fx_rates.json").write_text(json.dumps(fx, indent=2) + "\n", encoding="utf-8")
print(count, "data rows")
