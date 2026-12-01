# Data manipulation: filter, group and join

Eleanor wants to see, for every client family, where its money sits: by sector and by currency, as
shares of the family's wealth. No single table holds that answer. `holdings.csv` has accounts, tickers and
market values; the sector and listing currency are in `securities.csv`; the family that owns each account
is in `accounts.csv`; each family's base currency is in `clients.csv`; and the exchange rates are in
`fx_rates.csv`. The work is four operations: **filter** the rows you need, **join** the tables, **group**
and add up, **sort** for the reader. The hard part is not the syntax. It is knowing, before you run a join,
how many rows it should return.

## Filtering

A comparison on a column gives a boolean mask, as in A3.1, and the mask selects rows:

```python
big = holdings.loc[holdings["market_value"] > 1_000_000]
gbp_or_eur = securities.loc[securities["currency"].isin(["GBP", "EUR"])]
rates = fx_rates.loc[(fx_rates["date"] == "2026-10-30") & (fx_rates["currency"] != "ZAR")]
limit = 0.40
heavy = weights.query("weight > @limit")          # the same idea as text; @ reads a Python variable
```

Combine masks with `&` (and), `|` (or) and `~` (not), and put each comparison in brackets: `&` binds more
tightly than `==`. Python's own `and` raises an error on a Series, because a whole column of answers is
neither true nor false.

## Joining with merge

```python
book = holdings.merge(
    securities[["ticker", "sector", "currency"]], on="ticker", how="left", validate="many_to_one"
)
```

Each row on the left is repeated **once for every matching row on the right**. That one rule predicts every
row count:

| Keys | Name | Rows |
|---|---|---|
| unique on both sides | one-to-one | at most the larger table |
| repeated on the left, unique on the right | many-to-one | the left table's rows, never more |
| repeated on both sides | many-to-many | the product, per key: usually an accident |

A holding joined to the security master is many-to-one: many holdings of ALD, one row for ALD. Join the
holdings to `fx_rates` on `currency` alone and each GBP holding meets every GBP rate on every date in the
file: 783 copies of each holding, with no error. **`validate="many_to_one"`** turns that into a
`MergeError` (a kind of `ValueError`) the moment the right-hand keys repeat.

`how` decides what happens to keys without a partner:

| `how` | keeps |
|---|---|
| `"inner"` (the default) | only keys on both sides; the rest vanish silently |
| `"left"` | every left row; missing right-hand columns become `NaN` |
| `"outer"` | everything from both sides |

`fx_rates.csv` has no USD rows, because a dollar is always one dollar. An inner join of the holdings to the
rates would drop every US holding without a word. **`indicator=True`** adds a column `_merge` saying
`"both"`, `"left_only"` or `"right_only"` for each row, which is how you find what did not match. After a
left or outer join you decide what a missing value means: a sector a family does not hold has a weight of
`0.0`, so `.fillna(0.0)` is right there; a missing exchange rate means nothing of the kind.

Two more tools. When both tables have a column with the same name that is not a key (`currency` is in
`securities` and in `accounts`), merge renames them `currency_x` and `currency_y`; select the columns you
need before merging and the problem never arises. And a one-column lookup is a join too:
`book["currency"].map(rates)`, with `rates` a dict or a Series keyed by currency, gives each row its rate,
and `NaN` where there is none.

## Grouping: split, apply, combine

```python
book.groupby("account_id")["market_value"].sum()              # one row per account
by_sector = book.groupby(["account_id", "sector"], as_index=False)["market_value"].sum()
summary = book.groupby("account_id").agg(
    value=("market_value", "sum"), positions=("ticker", "size"), sectors=("sector", "nunique")
)
```

`groupby` splits the rows by the key, applies a function to each group and combines the results, one row
per group. `as_index=False` keeps the keys as ordinary columns. `size` counts rows; `nunique` counts distinct values, which is what you want when one thing (a family) appears on several rows (its accounts). `transform` applies the same function but
returns one value **per original row**, which is what a weight needs:

```python
by_sector["weight"] = by_sector["market_value"] / by_sector.groupby("account_id")["market_value"].transform("sum")
```

Now the weights within each account sum to one (A1.3). Divide by `by_sector["market_value"].sum()` instead
and they sum to one across the whole firm, which is a different question. Group by an identifier
(`client_id`), not by a name that two families could share.

## Sorting

```python
by_sector.sort_values(["account_id", "weight"], ascending=[True, False], ignore_index=True)
active.sort_values(key=abs, ascending=False)          # by size, sign ignored (A1.5's key functions)
by_sector.groupby("account_id").head(1)               # after sorting: the largest sector per account
by_sector["rank"] = by_sector.groupby("account_id")["weight"].rank(ascending=False)
```

`key` receives the whole column and returns the values to sort by. `ignore_index=True` numbers the rows
afresh.

## The habit that matters

A join that runs without an error can still be wrong. Before each one, write down how many rows you expect;
after it, check. At the end, reconcile: the total market value in each currency after all the joins must
equal the same total computed from `holdings.csv` on its own. A lost row or a duplicated one shows up
there, and almost nowhere else. And never add money in different currencies until it has been converted
to one.
