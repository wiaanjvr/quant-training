from collections import Counter


def honest_adjusted(reported, adjustments, recurring=3):
    """Operating profit adjusted only for items that appear in fewer than `recurring` years."""
    years_per_item = Counter(item for items in adjustments.values() for item in items)
    adjusted = {}
    for year, profit in reported.items():
        items = adjustments.get(year, {})
        adjusted[year] = profit + sum(amount for item, amount in items.items() if years_per_item[item] < recurring)
    return adjusted


reported = {2022: 41.0, 2023: 38.5, 2024: 35.2, 2025: 44.9}
adjustments = {
    2022: {"restructuring": 6.0},
    2023: {"restructuring": 7.5, "impairment": 4.0},
    2024: {"restructuring": 8.1},
    2025: {"restructuring": 6.4, "disposal gain": -9.3},
}
print(honest_adjusted(reported, adjustments))
