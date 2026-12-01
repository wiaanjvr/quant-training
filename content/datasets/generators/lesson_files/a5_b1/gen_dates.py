import json, datetime as dt
cal = json.load(open('cal.json'))
cal['KMP'] = '03-20'
def received(t, fy):
    if t == 'GRB':   # second Thursday of March, as in the archive Tobias showed in A5.6
        d = dt.date(fy + 1, 3, 8)
        while d.weekday() != 3: d += dt.timedelta(1)
        return d + dt.timedelta(0)
    if t == 'KMP':   # third Thursday of March
        d = dt.date(fy + 1, 3, 15)
        while d.weekday() != 3: d += dt.timedelta(1)
        return d
    mm, dd = cal[t].split('-'); d = dt.date(fy + 1, int(mm), int(dd))
    if d.weekday() == 5: d += dt.timedelta(2)
    if d.weekday() == 6: d += dt.timedelta(1)
    return d
lines = []
for t in sorted(cal):
    row = ", ".join(f"('{t}', {fy}, '{received(t, fy).isoformat()}')" for fy in range(2021, 2026))
    lines.append("    " + row)
print(",\n".join(lines) + ";")
for t in ['GRB','KMP','ARDM','FNM']:
    print(t, [received(t, fy).isoformat() for fy in range(2021, 2026)])
