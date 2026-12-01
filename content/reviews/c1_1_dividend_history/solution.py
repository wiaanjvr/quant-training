dividends = {"2022-05-12": 0.48, "2023-05-11": 0.52, "2024-05-16": 0.57, "2025-05-15": 0.21, "2026-05-14": 0.23}


def dividends_in_todays_shares(dividends, ex_date, ratio):
    """A new dict of dividends per share in today's shares."""
    return {day: (amount / ratio if day < ex_date else amount) for day, amount in dividends.items()}


print(dividends_in_todays_shares(dividends, "2024-07-01", 3))
