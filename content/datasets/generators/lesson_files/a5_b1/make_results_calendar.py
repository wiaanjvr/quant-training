import json, datetime as dt, hashlib
m = json.load(open('/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/manifest.json'))
cal = m['dividend_calendar']
out = {}
for t, mmdd in sorted(cal.items()):
    h = int(hashlib.sha256(t.encode()).hexdigest(), 16)
    offset = 30 + h % 24   # results 30..53 days before the dividend
    d = dt.date(2025, int(mmdd[:2]), int(mmdd[3:])) - dt.timedelta(days=offset)
    out[t] = d.strftime('%m-%d')
print(json.dumps(out))
print(sorted(out.values()))
