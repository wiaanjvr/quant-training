chunks = [
    {"id":"P1", "access":"research", "score":0.91},
    {"id":"C1", "access":"client:VH-14", "score":0.98},
    {"id":"P2", "access":"research", "score":0.82},
]
entitlements = {"research"}
visible = [row for row in chunks if row["access"] in entitlements]
print([row["id"] for row in visible])
