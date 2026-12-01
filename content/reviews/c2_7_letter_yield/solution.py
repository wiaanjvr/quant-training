def letter_yield(dividends, close, letter_date):
    """Dividend yield on the latest dividend known on `letter_date` (FY t known from 1 March of t + 1)."""
    year, month, day = (int(part) for part in letter_date.split("-"))
    known = year - 1 if (month, day) >= (3, 1) else year - 2
    dividend = dividends.get(known)
    if dividend is None:
        return float("nan")
    return dividend / close


oakhaven = {2022: 1.38, 2023: 1.45, 2024: 1.52, 2025: 1.60}
print(letter_yield(oakhaven, 56.10, "2026-02-16"))
