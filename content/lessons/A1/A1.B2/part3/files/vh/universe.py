"""The firm's company universe: the Screener v0 parser, packaged so that every tool reads it the same way."""


def parse_optional_number(text):
    """Convert numeric text to a float, or to None when the export says n/a."""
    if text.lower() == "n/a":
        return None
    return float(text)


def parse_line(line):
    """Turn one data line of the universe export into a record: a dict of clean, typed fields."""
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


def load_universe(path):
    """Read the universe export at `path` and return its records: one dict per company, tickers clean."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    return parse_universe(lines)
