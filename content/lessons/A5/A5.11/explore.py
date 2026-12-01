# Explore: change the code, run, read the output. Nothing here is graded.
import os

import pyarrow.parquet as pq

print("prices.csv:    ", f"{os.path.getsize('prices.csv'):>10,} bytes")
print("prices.parquet:", f"{os.path.getsize('prices.parquet'):>10,} bytes")

# The footer: read without decompressing a single value.
meta = pq.read_metadata("prices.parquet")
print(meta.num_rows, "rows in", meta.num_row_groups, "row group(s)")

group = meta.row_group(0)
for j in range(group.num_columns):
    chunk = group.column(j)
    stats = chunk.statistics
    print(
        f"{chunk.path_in_schema:<8}{chunk.compression:<6}{chunk.total_compressed_size:>9,} bytes"
        f"   min {stats.min}   max {stats.max}"
    )

# The data itself, as an Arrow table in memory.
table = pq.read_table("prices.parquet")
print(table.schema)
print("in memory:", f"{table.nbytes:,} bytes")
