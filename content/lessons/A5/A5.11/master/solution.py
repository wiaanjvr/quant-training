import calendar
import csv
import datetime as dt
import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

QUERIES = [
    # (name, columns, start, end, sector or tickers)
    ("technology_q1_2026", ["date", "ticker", "close"], dt.date(2026, 1, 1), dt.date(2026, 3, 31), "Technology"),
    ("all_closes_2025", ["date", "ticker", "close"], dt.date(2025, 1, 1), dt.date(2025, 12, 31), None),
    ("ald_volume_history", ["date", "volume"], None, None, ["ALD"]),
]


def overlaps(low, high, start, end):
    """True unless the range low..high lies wholly before start or wholly after end."""
    return not ((start is not None and high < start) or (end is not None and low > end))


def group_can_match(group, names, start, end, tickers):
    """False only when a row group's statistics prove that none of its rows can match."""
    if start is not None or end is not None:
        stats = group.column(names.index("date")).statistics
        if stats is not None and stats.has_min_max and not overlaps(stats.min, stats.max, start, end):
            return False
    if tickers is not None:
        stats = group.column(names.index("ticker")).statistics
        if stats is not None and stats.has_min_max and not any(stats.min <= t <= stats.max for t in tickers):
            return False
    return True


def file_bytes(path, columns, start, end, tickers):
    """Compressed bytes of the needed column chunks in the row groups the statistics cannot rule out."""
    needed = set(columns)
    if start is not None or end is not None:
        needed.add("date")
    if tickers is not None:
        needed.add("ticker")
    meta = pq.read_metadata(path)
    names = [meta.schema.column(j).name for j in range(meta.num_columns)]
    total = 0
    for i in range(meta.num_row_groups):
        group = meta.row_group(i)
        if group_can_match(group, names, start, end, tickers):
            total += sum(group.column(j).total_compressed_size for j, name in enumerate(names) if name in needed)
    return total


def partition_range(path, root):
    """The dates a file can hold, from its key=value folders: a year, or a year and a month."""
    keys = dict(part.split("=", 1) for part in path.relative_to(root).parts[:-1] if "=" in part)
    if "year" not in keys:
        return None, None
    year = int(keys["year"])
    if "month" in keys:
        month = int(keys["month"])
        return dt.date(year, month, 1), dt.date(year, month, calendar.monthrange(year, month)[1])
    return dt.date(year, 1, 1), dt.date(year, 12, 31)


def bytes_scanned(source, columns, start=None, end=None, tickers=None):
    """Bytes a reader must fetch for a query on prices, from file sizes and Parquet metadata alone.

    A CSV is read whole. A Parquet file is read column chunk by column chunk, skipping the row groups
    whose statistics rule them out. A folder is a Hive-partitioned lake: files whose partition values
    rule them out are skipped without being opened.
    """
    source = Path(source)
    if source.is_dir():
        total = 0
        for path in sorted(source.rglob("*.parquet")):
            low, high = partition_range(path, source)
            if low is None or overlaps(low, high, start, end):
                total += file_bytes(path, columns, start, end, tickers)
        return total
    if source.suffix == ".csv":
        return os.path.getsize(source)
    return file_bytes(source, columns, start, end, tickers)


def sector_tickers(securities_path, sector):
    """The tickers of one sector, from the security dimension, sorted."""
    with open(securities_path, encoding="utf-8", newline="") as handle:
        return sorted(row["ticker"] for row in csv.DictReader(handle) if row["sector"] == sector)


def price_bill(sources, securities_path, usd_per_tb):
    """Bytes and cost of each standard query on each source, as a table Eleanor can read."""
    rows = []
    for name, columns, start, end, who in QUERIES:
        tickers = sector_tickers(securities_path, who) if isinstance(who, str) else who
        for source in sources:
            scanned = bytes_scanned(source, columns, start, end, tickers)
            rows.append({"query": name, "source": str(source), "bytes": scanned, "usd": scanned / 1e12 * usd_per_tb})
    return pd.DataFrame(rows, columns=["query", "source", "bytes", "usd"])


if __name__ == "__main__":
    print(price_bill(["prices.csv", "prices.parquet"], "securities.csv", 5.0))
