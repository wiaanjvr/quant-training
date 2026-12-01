import datetime as dt
import os
import tempfile
from pathlib import Path

import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

from qcheck import CheckFailed, check, expect

CSV_BYTES = 1_317_185
CHUNK = {"date": 3323, "ticker": 674, "close": 133497, "volume": 248208}  # prices.parquet, one row group
TECHNOLOGY = ["ALD", "BWS", "CSM", "HLD", "QLN", "VRC"]
_CACHE = {}


# ---- the checks' own meter, written independently of the reference solution ------------------------------

def _month_end(year, month):
    following = dt.date(year + month // 12, month % 12 + 1, 1)
    return following - dt.timedelta(days=1)


def _possible(lo, hi, start, end):
    if start is not None and hi < start:
        return False
    if end is not None and lo > end:
        return False
    return True


def meter(source, columns, start=None, end=None, tickers=None):
    source = Path(source)
    if source.suffix == ".csv":
        return source.stat().st_size
    files = [source] if source.is_file() else sorted(source.glob("**/*.parquet"))
    wanted = set(columns) | ({"date"} if (start or end) else set()) | ({"ticker"} if tickers is not None else set())
    total = 0
    for path in files:
        parts = dict(p.split("=") for p in path.parent.relative_to(source).parts if "=" in p) if source.is_dir() else {}
        if "year" in parts:
            y = int(parts["year"])
            lo, hi = (dt.date(y, 1, 1), dt.date(y, 12, 31))
            if "month" in parts:
                m = int(parts["month"])
                lo, hi = dt.date(y, m, 1), _month_end(y, m)
            if not _possible(lo, hi, start, end):
                continue
        meta = pq.read_metadata(path)
        for i in range(meta.num_row_groups):
            group = meta.row_group(i)
            chunks = {group.column(j).path_in_schema: group.column(j) for j in range(group.num_columns)}
            dates, names = chunks["date"].statistics, chunks["ticker"].statistics
            # Without statistics nothing can be ruled out.
            if (start or end) and dates is not None and dates.has_min_max and not _possible(dates.min, dates.max, start, end):
                continue
            if tickers is not None and names is not None and names.has_min_max and not [t for t in tickers if names.min <= t <= names.max]:
                continue
            total += sum(chunk.total_compressed_size for name, chunk in chunks.items() if name in wanted)
    return total


# ---- lakes in four layouts, built from prices.parquet ------------------------------------------------------

def _write(path, table, groups, statistics=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    with pq.ParquetWriter(path, table.schema, compression="zstd", write_statistics=statistics) as writer:
        for part in groups:
            writer.write_table(part)


def lakes():
    if "lakes" in _CACHE:
        return _CACHE["lakes"]
    base = Path(os.path.relpath(tempfile.mkdtemp(dir=".")))
    prices = pq.read_table("prices.parquet")
    years, months = pc.year(prices["date"]), pc.month(prices["date"])
    by_date, by_ticker, nested, bare = base / "by_date", base / "by_ticker", base / "nested", base / "bare"
    for year in sorted(set(years.to_pylist())):
        rows = prices.filter(pc.equal(years, year))
        row_months = pc.month(rows["date"])
        month_list = sorted(set(row_months.to_pylist()))
        # 1. year partitions, sorted by date, one row group per month
        _write(by_date / f"year={year}" / "part.parquet", rows, [rows.filter(pc.equal(row_months, m)) for m in month_list])
        # 1b. the same, written without statistics: only the partition folders can rule a file out
        _write(bare / f"year={year}" / "part.parquet", rows, [rows.filter(pc.equal(row_months, m)) for m in month_list], statistics=False)
        # 2. year partitions, sorted by ticker then date, ten tickers per row group
        ordered = rows.sort_by([("ticker", "ascending"), ("date", "ascending")])
        tickers = sorted(set(ordered["ticker"].to_pylist()))
        blocks = [tickers[i:i + 10] for i in range(0, len(tickers), 10)]
        _write(by_ticker / f"year={year}" / "part.parquet", ordered,
               [ordered.filter(pc.is_in(ordered["ticker"], value_set=pa_array(b))) for b in blocks])
        # 3. year and month partitions, one file each
        for m in month_list:
            part = rows.filter(pc.equal(row_months, m))
            _write(nested / f"year={year}" / f"month={m}" / "part.parquet", part, [part])
    _CACHE["lakes"] = {"by_date": by_date, "by_ticker": by_ticker, "nested": nested, "bare": bare}
    return _CACHE["lakes"]


def pa_array(values):
    import pyarrow as pa
    return pa.array(values)


def scanned(s, source, columns, start=None, end=None, tickers=None, label=None):
    what = f"bytes_scanned({label or str(source)!r}, {columns!r}, {start!r}, {end!r}, {tickers!r})"
    value = s.call("bytes_scanned", str(source), list(columns), start, end, None if tickers is None else list(tickers))
    expect.true(isinstance(value, int) and not isinstance(value, bool), f"`{what}` should return a whole number of bytes, not {value!r}.")
    return value


def expect_bytes(s, source, columns, start=None, end=None, tickers=None, label=None):
    got = scanned(s, source, columns, start, end, tickers, label)
    want = meter(source, columns, start, end, tickers)
    if got != want:
        raise CheckFailed(
            f"`bytes_scanned({label or str(source)!r}, {columns!r}, {start}, {end}, {tickers})` gives {got:,}; "
            f"the metadata says {want:,}."
        )


# ---- checks -------------------------------------------------------------------------------------------------

@check("A CSV is read whole, whatever the query", concept="sql.parquet",
       feedback="A CSV has no columns on disk and no statistics: to find any value a reader goes through every byte.")
def csv_whole(s):
    for columns, start, end in ((["close"], dt.date(2025, 3, 1), dt.date(2025, 3, 31)), (["date", "volume"], None, None)):
        got = scanned(s, "prices.csv", columns, start, end)
        expect.true(got == CSV_BYTES, f"`bytes_scanned('prices.csv', {columns}, ...)` gives {got:,}; a CSV is read in full: {CSV_BYTES:,} bytes.")


@check("prices.parquet: only the needed columns, including the one filtered on", concept="sql.parquet",
       feedback="Count `total_compressed_size` of the column chunks the query needs. A column used only in the "
       "filter is still read, and a column both selected and filtered is read once.")
def column_pruning(s):
    cases = [
        (["ticker", "close"], None, None, CHUNK["ticker"] + CHUNK["close"]),
        (["close"], dt.date(2025, 1, 1), dt.date(2025, 12, 31), CHUNK["date"] + CHUNK["close"]),
        (["date", "close"], dt.date(2025, 1, 1), None, CHUNK["date"] + CHUNK["close"]),
    ]
    for columns, start, end, want in cases:
        got = scanned(s, "prices.parquet", columns, start, end)
        expect.true(got == want, f"`bytes_scanned('prices.parquet', {columns}, {start}, {end})` gives {got:,}; it should be {want:,}.")


@check("A window with no prices in it reads nothing from Parquet", category="edge", concept="sql.parquet",
       feedback="When the statistics prove that no row group can hold a matching row, nothing is read; a CSV still "
       "has to be read in full to discover the same thing.")
def nothing_to_read(s):
    start, end = dt.date(2030, 1, 1), dt.date(2030, 12, 31)
    got = scanned(s, "prices.parquet", ["close"], start, end)
    expect.true(got == 0, f"`bytes_scanned('prices.parquet', ['close'], {start}, {end})` gives {got:,}; no row group holds 2030.")
    got = scanned(s, "prices.csv", ["close"], start, end)
    expect.true(got == CSV_BYTES, f"`bytes_scanned('prices.csv', ['close'], {start}, {end})` gives {got:,}; the CSV is still read whole.")


@check("A year lake: monthly row groups outside the window are skipped", concept="sql.parquet")
def row_group_pruning(s):
    expect_bytes(s, lakes()["by_date"], ["close"], dt.date(2025, 3, 10), dt.date(2025, 4, 20), label="year lake")


@check("Hidden check", hidden=True, concept="sql.parquet",
       feedback="A window that crosses a year end touches two partitions. Skip a file only when the dates its "
       "partition can hold lie wholly outside the window, and then judge its row groups one by one.")
def across_year_end(s):
    expect_bytes(s, lakes()["by_date"], ["ticker", "close"], dt.date(2025, 12, 1), dt.date(2026, 1, 31), label="year lake")
    expect_bytes(s, lakes()["by_date"], ["volume"], None, dt.date(2024, 1, 15), label="year lake")


@check("Hidden check", hidden=True, category="edge", concept="sql.parquet",
       feedback="Statistics can rule a row group out only when no requested ticker lies between its minimum and "
       "maximum. In data sorted by date every group runs from the first ticker to the last, so a ticker filter "
       "skips nothing; in data sorted by ticker it skips most groups.")
def ticker_statistics(s):
    expect_bytes(s, lakes()["by_date"], ["close"], None, None, ["ALD"], label="year lake")
    expect_bytes(s, lakes()["by_ticker"], ["close"], None, None, ["ALD"], label="ticker-sorted lake")
    expect_bytes(s, lakes()["by_ticker"], ["date", "close"], dt.date(2026, 1, 1), dt.date(2026, 3, 31), TECHNOLOGY, label="ticker-sorted lake")


@check("Hidden check", hidden=True, category="edge", concept="sql.parquet",
       feedback="A file is ruled out by its partition folders before anything inside it is consulted: some writers "
       "leave no statistics, and then the folders are all a reader has. Partitions can also be nested, "
       "`year=2025/month=3/`; every `key=value` folder on the path narrows the dates the file can hold.")
def partition_folders(s):
    expect_bytes(s, lakes()["bare"], ["close"], dt.date(2025, 3, 10), dt.date(2025, 4, 20), label="year lake without statistics")
    expect_bytes(s, lakes()["nested"], ["close"], dt.date(2025, 2, 20), dt.date(2025, 4, 2), label="year and month lake")
    expect_bytes(s, lakes()["nested"], ["date", "ticker"], dt.date(2026, 10, 1), None, label="year and month lake")


@check("sector_tickers looks the sector up in the security dimension", concept="sql.star_schema",
       feedback="The price fact knows tickers; the sector is an attribute of the security dimension. Read "
       "`securities.csv` and keep the tickers whose sector matches.")
def sector_lookup(s):
    got = s.call("sector_tickers", "securities.csv", "Technology")
    expect.true(list(got) == TECHNOLOGY, f"`sector_tickers('securities.csv', 'Technology')` gives {got!r}; it should be {TECHNOLOGY}.")
    expect.true(list(s.call("sector_tickers", "securities.csv", "Shipping")) == [], "A sector with no securities should give an empty list.")


@check("price_bill: every standard query on every source, with its cost", concept="sql.lake_vs_warehouse",
       feedback="One row per query and source, queries in the order of the brief, sources in the order given. "
       "The cost is bytes divided by 10^12, times the rate per terabyte.")
def bill(s):
    lake = str(lakes()["by_date"])
    sources = ["prices.csv", "prices.parquet", lake]
    got = s.call("price_bill", sources, "securities.csv", 5.0)
    expect.true(isinstance(got, pd.DataFrame), f"`price_bill(...)` should return a pandas DataFrame, not {type(got).__name__}.")
    expect.true(list(got.columns) == ["query", "source", "bytes", "usd"], f"The bill has the columns {list(got.columns)}; it should have ['query', 'source', 'bytes', 'usd'].")
    plan = [
        ("technology_q1_2026", ["date", "ticker", "close"], dt.date(2026, 1, 1), dt.date(2026, 3, 31), TECHNOLOGY),
        ("all_closes_2025", ["date", "ticker", "close"], dt.date(2025, 1, 1), dt.date(2025, 12, 31), None),
        ("ald_volume_history", ["date", "volume"], None, None, ["ALD"]),
    ]
    want = [(name, src, meter(src, cols, a, b, t)) for name, cols, a, b, t in plan for src in sources]
    expect.true(len(got) == len(want), f"The bill has {len(got)} rows; three queries on three sources make {len(want)}.")
    for index, (name, src, size) in enumerate(want):
        row = got.iloc[index]
        expect.true(row["query"] == name and str(row["source"]) == src, f"Row {index} is ({row['query']!r}, {row['source']!r}); it should be ({name!r}, {src!r}).")
        expect.true(int(row["bytes"]) == size, f"Row {index} ({name} on {os.path.basename(src)}) reads {row['bytes']:,} bytes; it should read {size:,}.")
        expect.close(float(row["usd"]), size / 1e12 * 5.0, tol=1e-15, what=f"the usd of row {index}")
