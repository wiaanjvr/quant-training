"""Build C1.B1's constructed files for the Rademeyer family (fictional) on top of v1 data."""
import csv, math, statistics, sys, os
from datetime import date, timedelta
V1 = '/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/'
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
START, END = '2025-10-30', '2026-10-30'
prices = {}
for r in csv.DictReader(open(V1 + 'market/prices.csv')):
    prices.setdefault(r['ticker'], {})[r['date']] = (float(r['close']), int(r['volume']))
fx = {}
for r in csv.DictReader(open(V1 + 'market/fx_rates.csv')):
    fx[(r['date'], r['currency'])] = float(r['usd_per_unit'])
fp = {}
for r in csv.DictReader(open(V1 + 'finance/fund_prices.csv')):
    fp[(r['date'], r['fund_id'])] = (float(r['nav']), float(r['market_price']) if r['market_price'] else None)
bonds = {r['bond_id']: r for r in csv.DictReader(open(V1 + 'finance/bonds.csv'))}
yc = {}
for r in csv.DictReader(open(V1 + 'finance/yield_curves.csv')):
    yc[(r['date'], r['currency'], r['tenor'])] = float(r['yield'])

def months_before(day, months):
    d = date.fromisoformat(day); m, y = d.month - months, d.year
    while m < 1: m += 12; y -= 1
    return date(y, m, d.day).isoformat()
def days(a, b): return (date.fromisoformat(b) - date.fromisoformat(a)).days
def schedule(b, settle):
    f = int(b['coupons_per_year']); step = 12 // f; ds = [b['maturity_date']]
    while months_before(ds[-1], step) > settle: ds.append(months_before(ds[-1], step))
    ds = ds[::-1]; prev = months_before(ds[0], step)
    return ds, days(settle, ds[0]) / days(prev, ds[0])
def accrued(b, settle):
    _, w = schedule(b, settle); return 100 * float(b['coupon_rate']) / int(b['coupons_per_year']) * (1 - w)
def dirty(b, y, settle):
    f = int(b['coupons_per_year']); ds, w = schedule(b, settle); c = 100 * float(b['coupon_rate']) / f
    return sum((c + (100 if k == len(ds) - 1 else 0)) / (1 + y / f) ** (w + k) for k in range(len(ds)))
def ytm(b, settle):
    target = float(b['clean_price']) + accrued(b, settle); lo, hi = 0.0, 1.0
    for _ in range(100):
        m = (lo + hi) / 2
        if dirty(b, m, settle) > target: lo = m
        else: hi = m
    return (lo + hi) / 2

HOLD = [  # id, kind, currency, quantity at 30 Oct 2026
    ('AMM', 'share', 'ZAR', 45_000), ('BWS', 'share', 'GBP', 60_000), ('ALD', 'share', 'USD', 15_000), ('CSM', 'share', 'EUR', 80_000),
    ('VHB019', 'bond', 'GBP', 800_000), ('VHB051', 'bond', 'ZAR', 10_000_000), ('VHB045', 'bond', 'USD', 500_000),
    ('MWEI', 'fund', 'USD', 15_000), ('HAEF', 'fund', 'USD', 80_000), ('CPIT', 'fund', 'GBP', 400_000),
    ('CASH-GBP', 'cash', 'GBP', 350_000.00), ('CASH-USD', 'cash', 'USD', 120_000.00), ('CASH-EUR', 'cash', 'EUR', 40_000.00), ('CASH-ZAR', 'cash', 'ZAR', 2_400_000.00),
    ('FYNBOS2', 'private', 'ZAR', 1),
]
with open(OUT + '/rademeyer_holdings.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['id', 'kind', 'currency', 'quantity'])
    for row in HOLD: w.writerow(row)
# Private stake: Fynbos Growth Partners II (fictional), ZAR.
with open(OUT + '/fynbos_statement.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['date', 'nav', 'commitment', 'called', 'management_fee'])
    w.writerow(['2025-06-30', '13200000.00', '20000000.00', '12000000.00', '0.02'])
    w.writerow(['2026-06-30', '16500000.00', '20000000.00', '14000000.00', '0.02'])
# Cash ledger over the year (into cash +, out of cash -).
fund = {(r['ticker'], int(r['fiscal_year'])): r for r in csv.DictReader(open(V1 + 'market/fundamentals.csv'))}
ledger = []
ledger.append(('2025-11-03', 'USD', 'coupon', 'VHB045', round(500_000 * 0.04875 / 2, 2)))
ledger.append(('2025-12-31', 'GBP', 'fee', 'previous manager', -19_750.00))
ledger.append(('2026-03-16', 'GBP', 'coupon', 'VHB019', round(800_000 * 0.035 / 2, 2)))
ledger.append(('2026-03-16', 'ZAR', 'coupon', 'VHB051', round(10_000_000 * 0.0875 / 2, 2)))
ledger.append(('2026-03-16', 'ZAR', 'call', 'FYNBOS2', -2_000_000.00))
ledger.append(('2026-03-31', 'GBP', 'fee', 'previous manager', -19_750.00))
ledger.append(('2026-04-13', 'EUR', 'dividend', 'CSM', round(80_000 * float(fund[('CSM', 2025)]['dividend_per_share']), 2)))
ledger.append(('2026-05-01', 'USD', 'coupon', 'VHB045', round(500_000 * 0.04875 / 2, 2)))
ledger.append(('2026-05-22', 'ZAR', 'dividend', 'AMM', round(45_000 * float(fund[('AMM', 2025)]['dividend_per_share']), 2)))
ledger.append(('2026-06-30', 'GBP', 'fee', 'previous manager', -19_750.00))
ledger.append(('2026-09-15', 'GBP', 'coupon', 'VHB019', round(800_000 * 0.035 / 2, 2)))
ledger.append(('2026-09-15', 'ZAR', 'coupon', 'VHB051', round(10_000_000 * 0.0875 / 2, 2)))
ledger.append(('2026-09-30', 'GBP', 'fee', 'previous manager', -19_750.00))
with open(OUT + '/cash_ledger.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['date', 'currency', 'type', 'id', 'amount'])
    for row in ledger: w.writerow([row[0], row[1], row[2], row[3], f"{row[4]:.2f}"])
# Previous statement at 30 Oct 2025.
prev = []
for id_, kind, ccy, q in HOLD:
    if kind == 'share': value = q * prices[id_][START][0]
    elif kind == 'fund':
        nav, mp = fp[(START, id_)]; value = q * (mp if mp is not None else nav)
    elif kind == 'bond':
        b = bonds[id_]; y = ytm(b, END)
        shift = yc[(START, ccy, '10Y')] - yc[(END, ccy, '10Y')]
        value = q / 100 * dirty(b, y + shift, START)
    elif kind == 'cash':
        value = q - sum(a for d, c, t, i, a in ledger if c == ccy)
    else: value = 13_200_000.00
    prev.append((id_, kind, ccy, q, round(value, 2)))
with open(OUT + '/previous_statement.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['id', 'kind', 'currency', 'quantity', 'value'])
    for row in prev: w.writerow([row[0], row[1], row[2], row[3], f"{row[4]:.2f}"])
# Ingrid's risk system: daily volatility over the year to 30 October 2026.
with open(OUT + '/risk.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['ticker', 'daily_vol'])
    for t in ('AMM', 'BWS', 'ALD', 'CSM'):
        ds = sorted(d for d in prices[t] if START <= d <= END)
        r = [prices[t][b][0] / prices[t][a][0] - 1 for a, b in zip(ds, ds[1:])]
        w.writerow([t, f"{statistics.stdev(r):.4f}"])
# Quotes on 30 Oct 2026: bonds clean, listed funds around the market price.
spreads = {'VHB019': 0.0005, 'VHB051': 0.0040, 'VHB045': 0.0060, 'MWEI': 0.0004}
with open(OUT + '/quotes.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['id', 'bid', 'ask'])
    for i, s in spreads.items():
        mid = float(bonds[i]['clean_price']) if i.startswith('VHB') else fp[(END, i)][1]
        w.writerow([i, f"{mid * (1 - s / 2):.4f}", f"{mid * (1 + s / 2):.4f}"])
# CPIT's order book at 15:00 on 30 October, in feed order: mid 1.2710 = the market price; bids shallow.
BOOK = [('ASK', '1.2748', 45000), ('BID', '1.2620', 70000), ('BID', '1.2672', 60000), ('ASK', '1.2790', 80000),
        ('BID', '1.2550', 50000), ('BID', '1.2650', 80000), ('ASK', '1.2770', 60000), ('BID', '1.2590', 60000),
        ('ASK', '1.2830', 90000)]
with open(OUT + '/cpit_book.csv', 'w', newline='') as h:
    w = csv.writer(h); w.writerow(['side', 'price', 'quantity'])
    for row in BOOK: w.writerow(row)
for row in prev: print(row)
print('accrued', {i: accrued(bonds[i], END) for i in ('VHB019', 'VHB051', 'VHB045')})
