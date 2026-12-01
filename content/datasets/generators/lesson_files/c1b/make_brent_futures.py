"""Build C1.8's fictional Brent futures curves from real v1 spot (commodities.csv) on monthly roll dates."""
import csv
V1 = '/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/'
spot = {r['date']: float(r['price_usd']) for r in csv.DictReader(open(V1 + 'finance/commodities.csv')) if r['commodity'] == 'brent'}
ROLLS = ['2025-04-02', '2025-05-02', '2025-06-02', '2025-07-02', '2025-08-04', '2025-09-02', '2025-10-02',
         '2025-11-03', '2025-12-02', '2026-01-02', '2026-02-02', '2026-03-02', '2026-04-02']
# Monthly contango between the expiring contract and the next: a glut, easing as prices recover.
C1 = [0.024, 0.026, 0.025, 0.022, 0.021, 0.022, 0.020, 0.021, 0.022, 0.019, 0.017, 0.016, 0.015]
C2 = [c - 0.002 for c in C1]   # the slope between the second and third contracts
def month(d, k):
    y, m = int(d[:4]), int(d[5:7]) + k
    y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"
rows = []
for k, d in enumerate(ROLLS):
    s = spot[d]
    p1 = round(s * (1 + C1[k]), 2)
    p2 = round(p1 * (1 + C2[k]), 2)
    rows += [(d, month(d, 0), s), (d, month(d, 1), p1), (d, month(d, 2), p2)]
import sys
out = sys.argv[1] if len(sys.argv) > 1 else None
if out:
    with open(out, 'w', newline='') as h:
        w = csv.writer(h); w.writerow(['date', 'expiry', 'price_usd'])
        for r in rows: w.writerow([r[0], r[1], f"{r[2]:.2f}"])
nav = 25.0
for k in range(len(ROLLS) - 1):
    a, b = ROLLS[k], ROLLS[k + 1]
    held = month(a, 1)
    pa = [r[2] for r in rows if r[0] == a and r[1] == held][0]
    pb = [r[2] for r in rows if r[0] == b and r[1] == held][0]
    nav *= pb / pa
    print(a, b, held, pa, pb, round(nav, 4))
print('spot', spot[ROLLS[0]], spot[ROLLS[-1]], spot[ROLLS[-1]] / spot[ROLLS[0]] - 1, 'fund', nav / 25 - 1)
