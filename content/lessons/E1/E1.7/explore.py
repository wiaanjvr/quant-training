chunks = [
    {"id": "risk", "tokens": 900},
    {"id": "strategy", "tokens": 700},
    {"id": "accounts", "tokens": 500},
]
context_limit = 1_600
fitted = []
used = 0
for chunk in chunks:
    if used + chunk["tokens"] <= context_limit:
        fitted.append(chunk["id"])
        used += chunk["tokens"]
print(fitted, used)
