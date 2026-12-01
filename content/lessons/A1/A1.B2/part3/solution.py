# The ingestion script, part 3: load and reconcile.

import csv
import json
import math
from pathlib import Path

from vh.universe import load_universe

# ---- Reference solution to part 1 --------------------------------------------------

COLUMNS = ["account", "ticker", "quantity", "price", "currency", "market_value"]


def read_positions(path):
    """Read the custodian's position export: a list of raw rows, one dict per position.

    Each row holds its line number in the file under "line" and the six fields as text, exactly
    as they arrived. Raises ValueError if the file as a whole cannot be trusted.
    """
    lines = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        for fields in reader:
            if fields:  # a completely empty line arrives as an empty list
                lines.append((reader.line_num, fields))

    if len(lines) < 2:
        raise ValueError("the export needs at least a header and a trailer")
    header = [name.strip().lower() for name in lines[0][1]]
    if header != COLUMNS:
        raise ValueError(f"unexpected header: {lines[0][1]}")

    trailer_line, trailer = lines[-1]
    if len(trailer) != 2 or trailer[0].strip() != "TRAILER":
        raise ValueError(f"line {trailer_line}: no trailer, so the export may be truncated")
    try:
        promised = int(trailer[1])
    except ValueError as error:
        raise ValueError(f"line {trailer_line}: the trailer count is not a whole number: '{trailer[1]}'") from error

    rows = []
    for line_number, fields in lines[1:-1]:
        if len(fields) != len(COLUMNS):
            raise ValueError(f"line {line_number}: expected {len(COLUMNS)} fields, found {len(fields)}")
        row = {"line": line_number}
        for name, value in zip(COLUMNS, fields):
            row[name] = value
        rows.append(row)
    if len(rows) != promised:
        raise ValueError(f"the trailer promises {promised} rows but the export holds {len(rows)}")
    return rows


def load_fx_rates(path):
    """Read the vendor's FX file: a dict of currency code -> US dollars per one unit, as floats."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if "base" not in data or data["base"] != "USD":
        raise ValueError("the FX file must quote its rates against USD")
    if "rates" not in data:
        raise ValueError("the FX file has no rates")
    rates = {}
    for currency, value in data["rates"].items():
        try:
            rate = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"the FX rate for {currency} is not a number: {value}") from error
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError(f"the FX rate for {currency} must be a positive number, got {value}")
        rates[currency.strip().upper()] = rate
    return rates


def load_securities(path):
    """The firm's universe as a lookup: ticker -> listing currency."""
    return {record["ticker"]: record["currency"] for record in load_universe(path)}


# ---- Reference solution to part 2 --------------------------------------------------

def to_number(text, name):
    """Convert text to a finite float, allowing thousands separators. Raises ValueError('bad <name>')."""
    try:
        value = float(text.replace(",", "").strip())
    except ValueError as error:
        raise ValueError(f"bad {name}") from error
    if not math.isfinite(value):  # float() accepts 'nan' and 'inf'; neither is an amount
        raise ValueError(f"bad {name}")
    return value


def clean_position(row, securities, fx_rates):
    """Validate one raw row and return a clean, typed record.

    Raises ValueError whose message is the reason, taken from the first rule that fails.
    """
    account = row["account"].strip().upper()
    ticker = row["ticker"].strip().upper()
    currency = row["currency"].strip().upper()
    if account == "":
        raise ValueError("missing account")
    if ticker == "":
        raise ValueError("missing ticker")
    if ticker not in securities:
        raise ValueError("unknown ticker")
    if currency != securities[ticker]:
        raise ValueError("currency mismatch")
    if currency not in fx_rates:
        raise ValueError("no fx rate")

    quantity = to_number(row["quantity"], "quantity")
    if quantity <= 0:
        raise ValueError("non-positive quantity")
    price = to_number(row["price"], "price")
    if price <= 0:
        raise ValueError("non-positive price")
    market_value = to_number(row["market_value"], "market value")
    if abs(quantity * price - market_value) >= 0.005:  # agreement to the cent, not to the last bit
        raise ValueError("market value break")

    return {
        "account": account,
        "ticker": ticker,
        "quantity": quantity,
        "price": price,
        "currency": currency,
        "market_value": market_value,
        "market_value_usd": market_value * fx_rates[currency],
    }


def ingest(rows, securities, fx_rates):
    """Validate every row. Returns (holdings, rejects): each row ends in exactly one of the two lists."""
    holdings = []
    rejects = []
    accepted_keys = set()
    for row in rows:
        try:
            record = clean_position(row, securities, fx_rates)
            key = (record["account"], record["ticker"])
            if key in accepted_keys:
                raise ValueError("duplicate position")
        except ValueError as error:
            reject = dict(row)
            reject["reason"] = str(error)
            rejects.append(reject)
        else:
            accepted_keys.add(key)
            holdings.append(record)
    return holdings, rejects


# ---- Part 3 ---------------------------------------------------------------------------

HOLDING_COLUMNS = ["account", "ticker", "quantity", "price", "currency", "market_value_usd", "weight"]
REJECT_COLUMNS = ["line", "account", "ticker", "quantity", "price", "currency", "market_value", "reason"]


def account_totals(holdings):
    """Total market value in US dollars of the holdings in each account."""
    totals = {}
    for record in holdings:
        totals[record["account"]] = totals.get(record["account"], 0.0) + record["market_value_usd"]
    return totals


def add_weights(holdings):
    """Return new records with a "weight": each holding's share of its own account, as a decimal."""
    totals = account_totals(holdings)
    weighted = []
    for record in holdings:
        with_weight = dict(record)
        with_weight["weight"] = record["market_value_usd"] / totals[record["account"]]
        weighted.append(with_weight)
    return weighted


def reconcile(rows, holdings, rejects):
    """The reconciliation summary: what was read, what became of it, and what the accepted book is worth."""
    reasons = {}
    for reject in rejects:
        reasons[reject["reason"]] = reasons.get(reject["reason"], 0) + 1
    total = sum(record["market_value_usd"] for record in holdings)
    return {
        "rows_read": len(rows),
        "accepted": len(holdings),
        "rejected": len(rejects),
        "balanced": len(holdings) + len(rejects) == len(rows),
        "reasons": reasons,
        "accounts": {account: round(value, 2) for account, value in account_totals(holdings).items()},
        "total_market_value_usd": round(total, 2),
    }


def write_holdings(weighted, path):
    """Write the clean holdings file, ordered by account and then ticker."""
    ordered = sorted(weighted, key=lambda record: (record["account"], record["ticker"]))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=HOLDING_COLUMNS)
        writer.writeheader()
        for record in ordered:
            line = {column: record[column] for column in HOLDING_COLUMNS}
            line["market_value_usd"] = f"{record['market_value_usd']:.2f}"
            line["weight"] = f"{record['weight']:.6f}"
            writer.writerow(line)


def write_rejects(rejects, path):
    """Write the rejects file: every rejected row as it arrived, with its line number and the reason."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REJECT_COLUMNS)
        writer.writeheader()
        for reject in rejects:
            writer.writerow(reject)


def run_ingestion(positions_path, universe_path, fx_path, out_dir):
    """Run the morning load and return its summary.

    Reads and validates everything first; only then writes holdings.csv, rejects.csv and
    summary.json into `out_dir`. If an input cannot be trusted the error is raised and nothing is written.
    """
    rows = read_positions(positions_path)
    securities = load_securities(universe_path)
    fx_rates = load_fx_rates(fx_path)
    holdings, rejects = ingest(rows, securities, fx_rates)
    summary = reconcile(rows, holdings, rejects)

    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    write_holdings(add_weights(holdings), folder / "holdings.csv")
    write_rejects(rejects, folder / "rejects.csv")
    with open(folder / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    return summary


if __name__ == "__main__":
    result = run_ingestion("positions.csv", "universe.csv", "fx_rates.json", "output")
    print(f"{result['rows_read']} rows read: {result['accepted']} accepted, {result['rejected']} rejected")
    print("Balanced:", result["balanced"])
    for account, value in result["accounts"].items():
        print(f"  {account}  USD {value:>15,.2f}")
    print(f"  Total    USD {result['total_market_value_usd']:>15,.2f}")
    print(Path("output/holdings.csv").read_text().splitlines()[1])
