# Screener v0, part 2: screen and rank.
# Write screen and rank to Tobias's specification, below the reference solution to part 1.

# Provided scaffolding. Reading files is taught in lesson A1.7; until then this line
# gives you the export as a list of text lines, exactly as the custodian sent it.
lines = open("universe.csv").read().splitlines()


def parse_optional_number(text):
    """Convert numeric text to a float, or to None when the export says n/a."""
    if text.lower() == "n/a":
        return None
    return float(text)


def parse_line(line):
    """Turn one data line of the export into a record: a dict of clean, typed fields."""
    fields = [field.strip() for field in line.split(",")]
    return {
        "ticker": fields[0].upper(),
        "name": fields[1],
        "sector": fields[2],
        "currency": fields[3],
        "price": float(fields[4]),
        "market_cap_m": float(fields[5]),
        "eps": float(fields[6]),
        "pe": parse_optional_number(fields[7]),
        "pb": float(fields[8]),
        "roe": float(fields[9]),
        "dividend_yield": float(fields[10]),
        "debt_to_equity": float(fields[11]),
        "one_year_return": float(fields[12]),
    }


def parse_universe(lines):
    """Parse the whole export: skip the header and blank lines, keep each company once."""
    records = []
    seen_tickers = set()
    for line in lines[1:]:
        if line.strip() != "":
            record = parse_line(line)
            if record["ticker"] not in seen_tickers:
                seen_tickers.add(record["ticker"])
                records.append(record)
    return records


universe = parse_universe(lines)
print(len(universe), "companies in the universe")

# ---- Part 2: your work starts here -------------------------------------------------
