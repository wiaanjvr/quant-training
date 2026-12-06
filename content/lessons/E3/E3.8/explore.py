candidates = [
    {"id":"A","text":"FY2025 revenue GBP 128m","tokens":30},
    {"id":"A2","text":"FY2025 revenue GBP 128m","tokens":30},
    {"id":"B","text":"Input costs remain high","tokens":25},
]
selected = []
for row in candidates:
    if not any(old["text"] == row["text"] for old in selected):
        selected.append(row)
budget_used = sum(row["tokens"] for row in selected)
print([row["id"] for row in selected], budget_used)
