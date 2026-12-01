"""Ribble Instruments: a constructed quarterly history for C2.8 master."""
import csv
quarters = ["2023Q4"] + [f"{y}Q{q}" for y in (2024, 2025) for q in (1, 2, 3, 4)] + ["2026Q1", "2026Q2", "2026Q3"]
rows = []
prev_recv = round(80 / 1.019 * 58 / 91.25, 2)
for k, quarter in enumerate(quarters):
    revenue = round(80 * 1.019 ** k, 2)
    dso = 58 if k < 4 else 58 + 1.3 * (k - 3)
    receivables = round(revenue * dso / 91.25, 2)
    ooi = 1.80 if quarter == "2025Q4" else 0.0
    imp = 1.50 if quarter == "2024Q2" else 0.0
    op = round(revenue * 0.11 + ooi - imp, 2)
    ni = round((op - 0.40) * 0.75, 2)
    eps = round(ni / 24.0, 2)
    consensus = round(eps - 0.01, 2) if k >= 3 else round(eps + {0: 0.02, 1: -0.03, 2: 0.01}[k], 2)
    cfo = round(ni + 2.0 - (receivables - prev_recv), 2)
    ta = round(120 + receivables + 1.0 * k, 2)
    rows.append(dict(quarter=quarter, revenue_m=revenue, operating_profit_m=op, other_operating_income_m=ooi, impairment_m=imp,
                     net_income_m=ni, cash_from_operations_m=cfo, receivables_m=receivables, total_assets_m=ta, shares_m=24.0,
                     consensus_eps=consensus, eps=eps))
    prev_recv = receivables
with open("/Users/wiaanjvr/Documents/quant-training/content/lessons/C2/C2.8/master/files/ribble_quarters.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
