from hashlib import sha256
files = [
    {"path": "note.txt", "raw": "Margin pressure", "date": "2024-03-12", "access": "research"},
    {"path": "note.txt", "raw": "Margin pressure", "date": "2024-03-12", "access": "research"},
]
manifest = [{**row, "hash": sha256(row["raw"].encode()).hexdigest()} for row in files]
print(len(manifest))
