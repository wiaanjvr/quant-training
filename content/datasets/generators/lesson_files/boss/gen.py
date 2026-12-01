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

# OKF-001
r = good("OKF-001", "ALD", 12000); r[2] = "12,000"; r[5] = "797,160.00"; add(r)
add(good("OKF-001", "NGB", 8500))
add(good("OKF-001", "FNM", 30000))
add(good("OKF-001", "GRB", 150000))
add(good("OKF-001", "DNP", 25000))
add(["OKF-001", "HLX", "10000", "12.50", "USD", "125000.00"])            # unknown ticker
add(good("OKF-001", "KMP", 19000))
add(good("OKF-001", "EMW", 22000))
r = good("OKF-001", "SLP", 14000); r[1] = " slp "; r[4] = " eur"; add(r)
add(good("OKF-001", "CGP", 52000))
add(["OKF-001", "LDR", "15000", "0.00", "USD", "0.00"])                 # non-positive price
# LND-001
add(good("LND-001", "VRC", 9000))
add(good("LND-001", "RVD", 60000))
add(good("LND-001", "ASE", 80000))
add(["LND-001", "", "5000", "10.00", "USD", "50000.00"])                 # missing ticker
add(good("LND-001", "HBR", 220000))
add(good("LND-001", "MSG", 6000))
add(["LND-001", "TMH", "-5000", "39.45", "USD", "-197250.00"])           # non-positive quantity
add(good("LND-001", "IRA", 11000))
add(good("LND-001", "BSA", 13000))
add(["LND-001", "BRE", "100000", "6.23", "GBP", "#N/A"])                # bad market value
r = good("LND-001", "WRH", 7500); r[0] = "lnd-001"; add(r)
add(None)                                                               # blank line
# MFO-001
add(good("MFO-001", "CRA", 5000))
add(good("MFO-001", "CPM", 26000))
add(["MFO-001", "GRB", "40000", "10.80", "USD", "432000.00"])            # currency mismatch
add(good("MFO-001", "SLH", 18000))
add(good("MFO-001", "HRL", 40000))
add(good("MFO-001", "QLN", 4000))
add(["MFO-001", "KGN", "4000", "216.51", "ZAR", "860640.00"])            # market value break (86604.00)
add(good("MFO-001", "PNF", 35000))
add(good("MFO-001", "STC", 90000))
add(["MFO-001", "JNF", "0", "132.57", "USD", "0.00"])                  # non-positive quantity
add(good("MFO-001", "AMM", 7000))
add(good("MFO-001", "ABE", 16000))
# HFO-001
add(good("HFO-001", "MMU", 24000))
add(good("HFO-001", "OKG", 31000))
add(["HFO-001", "KSC", "n/a", "164.90", "USD", "0.00"])                # bad quantity
add(good("HFO-001", "THB", 20000))
add(good("HFO-001", "FEL", 12500))
add(["HFO-001", "ARDM", "3000", "", "USD", "312450.00"])                 # bad price
add(good("HFO-001", "BMH", 27500))
add(good("HFO-001", "LKD", 8000))
add(good("HFO-001", "MDO", 120000))
add(good("HFO-001", "MMU", 24000))                                       # duplicate position
add(good("HFO-001", "GWC", 64000))
add(good("HFO-001", "YRP", 9500))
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
