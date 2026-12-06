models = {
    "compact": {"quality": 0.91, "cost": 0.005},
    "balanced": {"quality": 0.95, "cost": 0.018},
}
threshold = 0.90
eligible = [name for name, m in models.items() if m["quality"] >= threshold]
route = min(eligible, key=lambda name: models[name]["cost"])
print(route)
