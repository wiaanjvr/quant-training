"""Build C1.9's fictional Kingsbridge Growth Partners III statements (GBP), quarterly then annual, consistent."""
import csv, random, statistics, math, sys
def brentq(f, a, b):
    fa = f(a)
    for _ in range(200):
        m = (a + b) / 2
        if (f(m) > 0) == (fa > 0): a, fa = m, f(m)
        else: b = m
    return (a + b) / 2
V1 = '/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/'
idx = {r['date']: float(r['level']) for r in csv.DictReader(open(V1 + 'market/index.csv'))}
Q = ['2023-12-29', '2024-03-29', '2024-06-28', '2024-09-30', '2024-12-31', '2025-03-31', '2025-06-30',
     '2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30', '2026-09-30']
q = [idx[b] / idx[a] - 1 for a, b in zip(Q, Q[1:])]
rng = random.Random(20261201)
mean_q = sum(q) / len(q)
true = [0.033 + 1.0 * (x - mean_q) + rng.gauss(0, 0.01) for x in q]
alpha = 0.2
rep, prev = [], 0.033
for r in true:
    prev = alpha * r + (1 - alpha) * prev
    rep.append(prev)
# Quarterly flows (GBP): distributions mostly, a last small call.
D = [600_000, 0, 900_000, 0, 1_500_000, 0, 700_000, 1_000_000, 0, 800_000, 0]
C = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
nav0 = 8_400_000
navs = [nav0]
for k, r in enumerate(rep):
    navs.append(round(navs[-1] * (1 + r) - D[k] + C[k]))
rows = [(Q[0], 0, 0, navs[0])] + [(Q[k + 1], C[k], D[k], navs[k + 1]) for k in range(len(rep))]
reported = [(rows[k][3] + rows[k][2] - rows[k][1]) / rows[k - 1][3] - 1 for k in range(1, len(rows))]
prevs = [0.033] + reported[:-1]; uns = [(r - (1 - alpha) * p) / alpha for r, p in zip(reported, prevs)]
print('q', [round(x, 4) for x in q])
print('reported', [round(x, 4) for x in reported])
print('annual reported', math.prod(1 + x for x in reported) ** (4 / len(reported)) - 1)
print('vol rep', statistics.stdev(reported) * 2, 'uns', statistics.stdev(uns) * 2, 'listed', statistics.stdev(q) * 2, 'listed(same)', statistics.stdev(q[1:]) * 2)
print('navs', navs)
# Annual statement 2018-2025 ending consistently with the quarterly at 2023, 2024, 2025 year-ends.
y2024 = dict(called=0, distributed=sum(D[0:4]), nav=navs[4])
y2025 = dict(called=0, distributed=sum(D[4:8]), nav=navs[8])
annual = [
    (2018, 2_500_000, 0, 2_150_000),
    (2019, 2_000_000, 0, 4_400_000),
    (2020, 2_000_000, 300_000, 6_900_000),
    (2021, 1_500_000, 1_100_000, 8_800_000),
    (2022, 1_000_000, 1_800_000, 9_300_000),
    (2023, 500_000, 2_600_000, nav0),
    (2024, y2024['called'], y2024['distributed'], y2024['nav']),
    (2025, y2025['called'], y2025['distributed'], y2025['nav']),
]
for k in range(len(annual)):
    flows = [d - c for _, c, d, _ in annual[:k + 1]]
    flows[-1] += annual[k][3]
    irr = brentq(lambda r: sum(f / (1 + r) ** t for t, f in enumerate(flows)), -0.99, 10) if k else None
    paid = sum(c for _, c, _, _ in annual[:k + 1]); dist = sum(d for _, _, d, _ in annual[:k + 1])
    cum = dist - paid
    print(annual[k], 'irr', irr, 'tvpi', (dist + annual[k][3]) / paid, 'dpi', dist / paid, 'cum', cum)
if len(sys.argv) > 2:
    with open(sys.argv[1], 'w', newline='') as h:
        w = csv.writer(h); w.writerow(['quarter_end', 'called', 'distributed', 'nav'])
        for r in rows: w.writerow(r)
    with open(sys.argv[2], 'w', newline='') as h:
        w = csv.writer(h); w.writerow(['year', 'called', 'distributed', 'nav'])
        for r in annual: w.writerow(r)
