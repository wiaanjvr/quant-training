import csv
import datetime as dt
import os
import tempfile
from pathlib import Path

import polars as pl
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from qcheck import CheckFailed, check, expect, short

SCHEMA = pa.schema([("date", pa.date32()), ("ticker", pa.string()), ("close", pa.float64()), ("volume", pa.int64())])
_CACHE = {}


def source_rows():
    """The CSV read with the csv module: (date, ticker, close, volume) in file order."""
    if "rows" not in _CACHE:
        with open("prices.csv", encoding="utf-8", newline="") as handle:
            _CACHE["rows"] = [
                (dt.date.fromisoformat(r["date"]), r["ticker"], float(r["close"]), int(r["volume"]))
                for r in csv.DictReader(handle)
            ]
    return _CACHE["rows"]


def source_table():
    """The same rows as a one-chunk Arrow table, built here and not by the player's code."""
    if "table" not in _CACHE:
        rows = source_rows()
        _CACHE["table"] = pa.table([list(column) for column in zip(*rows)], schema=SCHEMA)
    return _CACHE["table"]


def reference_lake():
    """A lake written by the checks themselves, so that read_window is judged on its own."""
    if "lake" not in _CACHE:
        root = Path(os.path.relpath(tempfile.mkdtemp(dir="."))) / "lake"
        table = source_table()
        years = pc.year(table["date"])
        months = pc.strftime(table["date"], format="%Y-%m")
        for year in sorted(set(years.to_pylist())):
            mask = pc.equal(years, year)
            rows, row_months = table.filter(mask), months.filter(mask)
            (root / f"year={year}").mkdir(parents=True)
            with pq.ParquetWriter(root / f"year={year}" / "prices.parquet", SCHEMA, compression="zstd") as writer:
                for month in sorted(set(row_months.to_pylist())):
                    writer.write_table(rows.filter(pc.equal(row_months, month)))
        _CACHE["lake"] = root
    return _CACHE["lake"]


def player_lake(s, runs=1):
    """The player's write_lake run on the checks' table into a fresh folder."""
    root = Path(os.path.relpath(tempfile.mkdtemp(dir="."))) / "lake"
    for _ in range(runs):
        try:
            s.call("write_lake", source_table(), str(root))
        except CheckFailed as failure:
            text = str(failure)
            if " raised " in text:
                raise CheckFailed("`write_lake(table, root)` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
            raise
    expect.true(root.exists(), "`write_lake(table, root)` did not create the folder `root`.")
    return root


def year_files(root):
    expected = sorted({d.year for d, *_ in source_rows()})
    folders = sorted(p.name for p in root.iterdir() if p.is_dir())
    want = [f"year={y}" for y in expected]
    if folders != want:
        raise CheckFailed(f"The lake should contain the folders {want}; it contains {folders}.")
    files = {}
    for year in expected:
        found = sorted(p.name for p in (root / f"year={year}").iterdir())
        if found != ["prices.parquet"]:
            raise CheckFailed(f"`year={year}` should hold exactly one file, `prices.parquet`; it holds {found}.")
        files[year] = root / f"year={year}" / "prices.parquet"
    return files


def window_rows(start, end, columns):
    names = ["date", "ticker", "close", "volume"]
    picked = sorted(r for r in source_rows() if start <= r[0] <= end)
    return [tuple(r[names.index(c)] for c in columns) for r in picked]


def read(s, root, start, end, columns, what=None):
    what = what or f"read_window(root, {start!r}, {end!r}, {columns!r})"
    try:
        result = s.call("read_window", str(root), start, end, list(columns))
    except CheckFailed as failure:
        text = str(failure)
        if "year=2026" in text:
            raise CheckFailed(
                f"`{what}` opened `year=2026/prices.parquet`, which the window does not touch (the checks damaged "
                "that file to find out). A filter on `date` does not let pyarrow or Polars skip a partition: only "
                "a filter on the partition column, `year`, does.",
                raised=failure.raised,
            ) from None
        raise
    expect.true(isinstance(result, pa.Table), f"`{what}` should return a pyarrow Table, not {type(result).__name__}.")
    expect.true(result.column_names == list(columns), f"`{what}` has the columns {result.column_names}; it should have {list(columns)}.")
    return [tuple(row[c] for c in columns) for row in result.to_pylist()]


def same_rows(got, want, what):
    if len(got) != len(want):
        raise CheckFailed(f"`{what}` returned {len(got)} rows; the window holds {len(want)}.")
    for index, (a, b) in enumerate(zip(got, want)):
        if a != b:
            raise CheckFailed(f"Row {index} of `{what}` is {short(a)}; it should be {short(b)}. Rows are sorted by date, then ticker.")


@check("load_prices gives the exact schema", concept="sql.arrow",
       feedback="A date read by pandas with `parse_dates` becomes `timestamp[ns]`, and one read as text stays `string`. "
       "Give the reader the column types, or cast the table to the schema, so that `date` is `date32`.")
def schema(s):
    table = s.call("load_prices", "prices.csv")
    expect.true(isinstance(table, pa.Table), f"`load_prices(\"prices.csv\")` should return a pyarrow Table, not {type(table).__name__}.")
    got = [(f.name, str(f.type)) for f in table.schema]
    want = [(f.name, str(f.type)) for f in SCHEMA]
    expect.true(got == want, f"The schema is {got}; it should be {want}.")


@check("load_prices keeps every row and value, in file order", concept="sql.arrow")
def values(s):
    table = s.call("load_prices", "prices.csv")
    expect.true(isinstance(table, pa.Table), "`load_prices` should return a pyarrow Table.")
    expect.true(table.num_rows == len(source_rows()), f"The table has {table.num_rows} rows; the CSV has {len(source_rows())}.")
    names = table.column_names
    for index in (0, 1, 23_456, len(source_rows()) - 1):
        row = table.slice(index, 1).to_pylist()[0]
        got = tuple(row.get(n) for n in ("date", "ticker", "close", "volume"))
        expect.true(got == source_rows()[index], f"Row {index} is {short(got)}; the CSV says {short(source_rows()[index])}.")
    expect.true(names[:4] == SCHEMA.names, f"The columns are {names}.")


@check("write_lake: one prices.parquet per year, without a year column", concept="sql.parquet")
def layout(s):
    files = year_files(player_lake(s))
    for year, path in files.items():
        file_schema = pq.read_schema(path)
        expect.true(file_schema.names == SCHEMA.names, f"`year={year}/prices.parquet` has the columns {file_schema.names}; it should have {SCHEMA.names}. The year lives in the path.")
        want = sum(1 for r in source_rows() if r[0].year == year)
        got = pq.read_metadata(path).num_rows
        expect.true(got == want, f"`year={year}/prices.parquet` holds {got} rows; {year} has {want} prices.")


@check("write_lake: one row group per calendar month, compressed with zstd", concept="sql.parquet",
       feedback="Each call to `ParquetWriter.write_table` starts a new row group, so write a year's rows one month "
       "at a time. A single `write_table` of the whole year makes one group, whose statistics span the year.")
def row_groups(s):
    files = year_files(player_lake(s))
    for year, path in files.items():
        meta = pq.read_metadata(path)
        months = sorted({(d.year, d.month) for d, *_ in source_rows() if d.year == year})
        groups = f"{meta.num_row_groups} row group{'s' if meta.num_row_groups != 1 else ''}"
        expect.true(meta.num_row_groups == len(months), f"`year={year}/prices.parquet` has {groups}; {year} has prices in {len(months)} months.")
        for index in range(meta.num_row_groups):
            group = meta.row_group(index)
            stats = group.column(0).statistics
            expect.true(stats is not None and stats.has_min_max, f"Row group {index} of {year} has no date statistics.")
            span = ((stats.min.year, stats.min.month), (stats.max.year, stats.max.month))
            expect.true(span == (months[index], months[index]), f"Row group {index} of {year} runs from {stats.min} to {stats.max}; it should hold exactly {months[index][0]}-{months[index][1]:02d}.")
            codecs = {group.column(j).compression for j in range(group.num_columns)}
            expect.true(codecs == {"ZSTD"}, f"Row group {index} of {year} is compressed with {sorted(codecs)}; the specification asks for zstd.")


@check("write_lake: rows sorted by date, then ticker", concept="sql.parquet")
def sorted_rows(s):
    files = year_files(player_lake(s))
    for year, path in files.items():
        keys = list(zip(*(pq.read_table(path, columns=["date", "ticker"]).column(c).to_pylist() for c in ("date", "ticker"))))
        expect.true(keys == sorted(keys), f"The rows of `year={year}/prices.parquet` are not sorted by date and then ticker. Statistics only let a reader skip a row group when the data is ordered by the column it filters on.")


@check("write_lake run twice leaves every price in the lake once", category="edge", concept="sql.parquet",
       feedback="Write each year to a fixed file name, so that a second run replaces the file. A generated name "
       "(or appending) leaves the first run's file beside the second's, and every reader double counts.")
def rerun(s):
    files = year_files(player_lake(s, runs=2))
    total = sum(pq.read_metadata(p).num_rows for p in files.values())
    expect.true(total == len(source_rows()), f"After two runs the lake holds {total} rows; it should hold {len(source_rows())}.")


@check("read_window: a window across a year end, with only the named columns", concept="sql.parquet")
def window(s):
    root = reference_lake()
    start, end, columns = dt.date(2024, 12, 16), dt.date(2025, 1, 10), ["ticker", "close"]
    same_rows(read(s, root, start, end, columns), window_rows(start, end, columns), "read_window(root, 2024-12-16, 2025-01-10, ['ticker', 'close'])")


@check("read_window opens no file outside the window's years", category="edge", concept="sql.parquet",
       feedback="Filter on the partition column as well as on the date: `year` between the window's first and last "
       "year. Only then can the reader skip a file by its path without opening it.")
def prunes_partitions(s):
    root = reference_lake()
    damaged = Path(str(root) + "_damaged")
    if not damaged.exists():
        import shutil
        shutil.copytree(root, damaged)
        (damaged / "year=2026" / "prices.parquet").write_bytes(b"being rewritten: not a Parquet file yet")
    for start, end in ((dt.date(2024, 3, 1), dt.date(2024, 3, 31)), (dt.date(2024, 12, 20), dt.date(2025, 2, 5))):
        columns = ["date", "ticker", "volume"]
        same_rows(read(s, damaged, start, end, columns), window_rows(start, end, columns), f"read_window(root, {start}, {end}, {columns})")


@check("read_window: a window with no prices gives an empty table with the columns", category="edge", concept="sql.parquet")
def empty_window(s):
    root = reference_lake()
    for start, end in ((dt.date(2022, 1, 1), dt.date(2022, 12, 31)), (dt.date(2025, 3, 8), dt.date(2025, 3, 9))):
        got = read(s, root, start, end, ["date", "close"])
        expect.true(got == [], f"`read_window(root, {start}, {end}, ['date', 'close'])` returned {len(got)} rows; there are no prices in that window.")


@check("to_polars shares the numeric buffers instead of copying them", concept="sql.arrow",
       feedback="Polars is built on Arrow, so `pl.from_arrow` can point at the table's own buffers. Going through "
       "pandas or Python lists builds new ones.")
def zero_copy(s):
    # One chunk per column: a table with several chunks would have to be joined up, which is itself a copy.
    table = pq.read_table(next(iter(year_files(reference_lake()).values()))).combine_chunks()
    frame = s.fn("to_polars")(table)
    expect.true(isinstance(frame, pl.DataFrame), f"`to_polars(table)` should return a Polars DataFrame, not {type(frame).__name__}.")
    expect.true(frame.columns == table.column_names, f"The DataFrame has the columns {frame.columns}; the table has {table.column_names}.")
    expect.true(frame.to_arrow().to_pylist() == table.to_pylist(), "The DataFrame's values differ from the table's.")
    for name in ("date", "close", "volume"):
        theirs = frame[name].to_arrow().buffers()[1].address
        ours = table[name].chunk(0).buffers()[1].address
        expect.true(theirs == ours, f"The `{name}` column of the DataFrame lives at a different address from the table's: it was copied.")
