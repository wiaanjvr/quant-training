candidates = [
    {"name": "KYC rule check", "mechanism": "rules"},
    {"name": "fee anomaly model", "mechanism": "learned"},
]
allowed = [item["name"] for item in candidates if item["mechanism"] == "learned"]
authority = "research_support"
print(allowed, authority)
