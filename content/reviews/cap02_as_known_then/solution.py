def as_known(versions, date):
    """{fiscal_year: value} as known on `date`: the latest version of each year published by then."""
    known = sorted((v for v in versions if v["published"] <= date), key=lambda v: v["published"])
    result = {}
    for version in known:
        result[version["fiscal_year"]] = version["value"]
    return result


versions = [
    {"published": "2025-03-01", "fiscal_year": 2024, "value": 303.31},
    {"published": "2024-03-01", "fiscal_year": 2023, "value": 328.34},
    {"published": "2025-03-01", "fiscal_year": 2023, "value": 328.34},
    {"published": "2026-03-01", "fiscal_year": 2024, "value": 288.10},
    {"published": "2026-03-01", "fiscal_year": 2025, "value": 276.60},
]
print(as_known(versions, "2025-05-14"))
