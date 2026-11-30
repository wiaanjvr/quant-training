# Screener v0, part 2: screen and rank.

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


def passes(record, max_pe, min_roe, min_market_cap_m, max_debt_to_equity, sectors):
    """True if one record meets every criterion that was given (None means not applied)."""
    if max_pe is not None:
        if record["pe"] is None or record["pe"] > max_pe:
            return False
    if min_roe is not None and record["roe"] < min_roe:
        return False
    if min_market_cap_m is not None and record["market_cap_m"] < min_market_cap_m:
        return False
    if max_debt_to_equity is not None and record["debt_to_equity"] > max_debt_to_equity:
        return False
    if sectors is not None and record["sector"] not in sectors:
        return False
    return True


def screen(records, max_pe=None, min_roe=None, min_market_cap_m=None, max_debt_to_equity=None, sectors=None):
    """Return a new list of the records that pass every criterion that was given."""
    return [
        record
        for record in records
        if passes(record, max_pe, min_roe, min_market_cap_m, max_debt_to_equity, sectors)
    ]


def rank(records, field, descending=True, top=None):
    """Return a new list ordered by `field`; ties by ticker, undefined values last."""
    by_ticker = sorted(records, key=lambda record: record["ticker"])
    known = [record for record in by_ticker if record[field] is not None]
    unknown = [record for record in by_ticker if record[field] is None]
    # sorted() is stable: records with equal values keep their ticker order, even when reversed.
    ordered = sorted(known, key=lambda record: record[field], reverse=descending) + unknown
    if top is not None:
        ordered = ordered[:top]
    return ordered


universe = parse_universe(lines)
cheap_utilities = screen(universe, max_pe=13, sectors=["Utilities"])
print([record["ticker"] for record in cheap_utilities])
best_unlevered = rank(screen(universe, max_debt_to_equity=0.5), "roe", top=5)
print([(record["ticker"], record["roe"]) for record in best_unlevered])
