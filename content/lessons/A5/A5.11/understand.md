# Warehouses, lakes and columnar formats

Eleanor's list has four kinds of data on it: the transactions and holdings already in `firm.db`, ten years of
daily prices for a universe that may grow to two thousand names, the text of company filings, and broker
research PDFs. Her question is where each should live and what each will cost to query. That is really two
questions. One is about **shape**: how the data is modelled so that analytical questions are easy and safe. The
other is about **bytes**: how the data is laid out on disk, because some query engines charge by the byte
they read.

## Two workloads

`firm.db` is built for *recording*: many small writes, each fact stored once (A5.6), "show me account
ACC0053". Analytics is the opposite: read millions of rows, use a few columns, add them up by year, client
segment or sector.

| | Transactional (OLTP) | Analytical (OLAP) |
|---|---|---|
| Typical work | insert a trade, look up an account | totals over years of history |
| Rows per query | a handful | thousands to billions |
| Model | normalised (3NF) | star schema |
| Storage | rows together | columns together |

## The star schema

A **fact table** records events at a declared **grain**: here, *one row per transaction*. It holds
**measures** (numbers that can be added up: `quantity`, `amount`) and a key for each **dimension**. A
**dimension table** holds the descriptive attributes you filter and group by: the date's year and quarter, the
client's segment, the security's sector. Drawn out, the fact sits in the middle and every dimension is one
join away:

```
dim_date ─┐            ┌─ dim_client
          fact_transaction
dim_account ┘          └─ dim_security
```

```sql
SELECT d.year, c.segment, SUM(f.amount_usd) AS net_cash_usd
FROM fact_transaction AS f
JOIN dim_date   AS d ON d.date_key   = f.date_key
JOIN dim_client AS c ON c.client_key = f.client_key
GROUP BY d.year, c.segment;
```

Four rules make a star trustworthy.

1. **Declare the grain first, and never mix it.** Add an "account value at close" column to a transaction fact
   and every `SUM` repeats it once per transaction that day.
2. **Surrogate keys.** Dimensions are keyed by integers the warehouse assigns, not by the source's ticker or
   client id. Tickers change and sources disagree (A5.6). A surrogate key also lets a dimension keep history:
   when a company moves sector, the warehouse adds a new row with a new key, and old facts keep pointing at
   the sector that was true when they happened. A date dimension is the one exception by convention: its key
   is the date written as an integer, `20260130`.
3. **No NULL keys: use an unknown member.** A deposit has no security. If its `security_key` is NULL, every
   inner join to `dim_security` silently drops it (A5.2). Reserve a dimension row, key `0`, meaning "not
   applicable", and point such facts at it.
4. **Measures in one unit.** Amounts in four currencies cannot be summed. Convert to a reporting currency when
   the fact is loaded and store it as its own measure, `amount_usd`.

A star is deliberately *not* in third normal form. `client_key` sits on the fact although it could be derived
through the account, and `dim_security` repeats each sector name on six rows. Normalisation exists to
prevent update anomalies; facts are appended, never updated, and dimensions change rarely and on purpose. In
exchange, every question is the same shape: join the fact to the dimensions it needs, filter, group.

## Warehouse, lake, lakehouse

| | Warehouse | Lake | Lakehouse |
|---|---|---|---|
| What it stores | tables, schema checked on load | any files: Parquet, CSV, JSON, PDF, text | Parquet files plus a table format (Iceberg, Delta) |
| Schema | on write | on read | on write, over lake files |
| Storage cost | higher | lowest (object storage) | as the lake |
| Query cost | the engine's compute time | bytes the engine reads | bytes read, plus table metadata |

For Eleanor's list: **transactions, holdings, clients and accounts** belong in the warehouse as a star.
**Prices** are a large, append-only table that research reads by date range and ticker: Parquet in the lake,
readable by the warehouse too. **Broker PDFs and filing text** go to the lake's raw zone exactly as they
arrived, because they are evidence (A1.7). The warehouse keeps a catalogue row for each document (ticker,
date, broker, path, checksum) and the figures extracted from it once they have been validated. A PDF has no
columns and no statistics, so any question asked of the files themselves reads every byte.

## Parquet: columns on disk

A CSV stores rows: to read one column you read them all. **Parquet** stores each column together, so a
reader fetches only the columns a query needs (**column pruning**). A file is split into **row groups**
(horizontal slices); inside each, every column is a **column chunk**, encoded (a dictionary stores the 60
tickers once and each row holds a small code; runs of equal values are stored once) and then compressed
(zstd, snappy). The **footer** records the schema, the size of every chunk and its **statistics**: min, max
and null count.

```python
import pyarrow.parquet as pq

meta = pq.read_metadata("prices.parquet")
group = meta.row_group(0)
for j in range(group.num_columns):
    chunk = group.column(j)
    print(chunk.path_in_schema, chunk.total_compressed_size, chunk.statistics.min, chunk.statistics.max)
```

| `prices` | Bytes |
|---|---|
| `prices.csv` | 1,317,185 |
| `prices.parquet` | 386,666 |
| of which `date` / `ticker` / `close` / `volume` | 3,323 / 674 / 133,497 / 248,208 |

Sorted, repetitive columns cost almost nothing; the information is in the closes and volumes.

**Predicate pushdown** uses the statistics: a reader asked for March 2025 skips every row group whose date
range cannot contain March 2025. Two conditions must hold. The file needs several row groups (pyarrow puts up
to about a million rows in one by default, so `prices.parquet` has exactly one), and the data must be sorted by
the column you filter on: in a file sorted by date, every row group runs from ABE to YRP, so a ticker filter
skips nothing. Count the bytes a query reads in compressed chunk sizes, including the columns it only
filters on.

**Partitioning** puts each value of a key in its own directory, `lake/year=2025/prices.parquet` (the "Hive"
style), and the key lives in the path, not in the file. An engine skips whole files by path, but only when
the filter names the partition column: in pyarrow and Polars, a filter on `date` alone opens every year's
file. Add `year` to the filter. Thousands of tiny partitions cost more in file opening than they save.

## Arrow: columns in memory

Parquet is for disk: encoded and compressed. **Apache Arrow** is the in-memory layout: each column is a
contiguous buffer, with a bitmap marking nulls; text is a buffer of bytes plus offsets. pyarrow, Polars
(built on Arrow) and DuckDB all speak it, and pandas can, so a table can pass between them **without being
copied**: the receiver points at the same memory.

```python
table = pq.read_table("prices.parquet")
closes = table["close"].chunk(0).to_numpy(zero_copy_only=True)   # a view, no copy
frame = pl.from_arrow(table)                                       # numeric columns shared
table.to_pandas()                                                  # NumPy-backed pandas: copied
```

Zero-copy has limits. A NumPy view of text is impossible (NumPy needs Python objects), and an integer column
with a null becomes `float64` in NumPy-backed pandas, which is a conversion and a copy. A table is made of
**chunks**, one buffer per chunk; `table["close"].chunk(0)` is the first.

## The caveat

Bytes read is a cost, not a verdict. Before comparing two layouts, check that they return the same rows (as
A3.12 insisted before any timing), then compare bytes, which do not vary from run to run as timings do. And at
47,000 price rows nothing here is slow: the reasons to choose a layout are how the data will grow and how
the engine will bill you.
