# dbt concepts: transformations as tested code

The exposure report is built by nine SQL scripts. Each one creates a table from the tables before it, and the
order they must run in lives in Dev's head. Run them alphabetically and the third fails; leave one out and the
report is built from last week's data without a word; and nothing checks the result. Three things are
missing: the order written down, a way to build the steps, and tests that say when the data is wrong.

**dbt** (data build tool) is the open-source tool most data teams use for exactly this, and its ideas are
small enough to build yourself. dbt is not installed in the workstation, so in this lesson you build its core
in Python over SQLite, and the concept checks set out where the real tool differs.

## A model is a SELECT in a file

```sql
-- models/fct_positions.sql
{{ config(materialized='table') }}
with holdings as (
    select * from {{ ref('stg_holdings') }}
),
accounts as (
    select * from {{ ref('stg_accounts') }}
)
select h.account_id, a.client_id, h.ticker, h.market_value
from holdings as h
join accounts as a on a.account_id = h.account_id
```

The file name is the model's name. A model never says `CREATE TABLE`; it is only the `SELECT`, and the tool
decides how to store the result. `{{ ref('stg_holdings') }}` means "this model reads the model
`stg_holdings`": it is how a dependency is declared, and compiling the model replaces it with the table's
name. `{{ source('firm', 'holdings') }}` names a raw table that something else loads, here the A5.9
pipeline. The CTEs at the top act as a model's imports: anyone can see what it reads before reading how.

Projects are layered: **staging** models (one per source table, renaming and tidying), then **marts** (the
facts and dimensions of A5.11), then the reports built on them.

A regular expression finds every `ref` in a file. `\{\{` matches the two braces literally, `\s*` any spaces,
and the brackets `(\w+)` capture the name:

```python
import re

REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")
REF.findall(sql)                  # ['stg_holdings', 'stg_accounts']
REF.sub(lambda m: m.group(1), sql) # every {{ ref('x') }} replaced by x
```

## The dependency graph and the run order

Every `ref` is an edge: `fct_positions` depends on `stg_holdings`. The models and their edges form a
**directed acyclic graph** (DAG), and a valid run order, a **topological order**, builds every model after
everything it depends on. Kahn's algorithm finds one: repeatedly pick a model whose dependencies are all
built, build it, and mark it done. When several are ready, a fixed rule (alphabetical, say) makes the order
the same every time, which makes logs comparable between days.

| Step | Ready | Built |
|---|---|---|
| 1 | `stg_accounts`, `stg_holdings` | `stg_accounts` |
| 2 | `stg_holdings` | `stg_holdings` |
| 3 | `fct_positions` (both inputs done) | `fct_positions` |

Two failures must be loud. A `ref` to a model that does not exist is a typo or a deleted file. And if at some
step nothing is ready although models remain, the remaining models depend on each other in a **cycle**, and
no order exists. Python's standard library has `graphlib.TopologicalSorter` for the same job; writing it once
yourself shows what it checks.

## Materialisation: view or table

| | View | Table |
|---|---|---|
| What is stored | the query | the rows |
| Reading it | runs the query every time | reads stored rows |
| Freshness | always current | as of the last build |
| Built before its input | SQLite accepts it; the error comes when someone queries it | fails at once |

The view entry in the last row is SQLite's behaviour. PostgreSQL checks a view's tables when the view is created, so it
fails at once, and it refuses to drop a table that a view depends on unless you add `CASCADE`, which drops the
view too. Production tools therefore build the new version under a temporary name and swap it in.

dbt's default is a view; heavy models and the ones people query often are tables. dbt also has
**incremental** models (add only the new rows, as in A5.9) and **ephemeral** ones (never created; inlined into
the models that use them as a CTE). Building must be repeatable: drop whatever already has the model's name
first. SQLite refuses `DROP TABLE` on a view and `DROP VIEW` on a table, so look the name up in
`sqlite_master`, whose `type` column says which it is.

## Tests are queries that return failing rows

A data test is a `SELECT` that returns the rows that break a rule: **no rows means it passes**. That is the
A5.10 quality check in a form a tool can run after every build. dbt ships four generic tests:

| Test | Returns |
|---|---|
| `unique` | one row per value that appears more than once |
| `not_null` | one row per row where the column is NULL |
| `accepted_values` | one row per value outside the list |
| `relationships` | one row per row whose value has no match in the parent column |

```sql
-- relationships: fct_positions.client_id must exist in dim_client.client_id (an anti-join, A5.2)
select child.client_id
from fct_positions as child
left join dim_client as parent on child.client_id = parent.client_id
where child.client_id is not null and parent.client_id is null
```

Each test checks one thing. `unique`, `accepted_values` and `relationships` ignore NULLs, because a missing
value is `not_null`'s business: declare both when both matter. Tests are declared next to the models, with a
description of every model and column, so the documentation lives in the same file as the rules and changes
with the code:

```json
{"models": [{"name": "dim_client", "description": "One row per client.",
  "columns": [{"name": "client_id", "description": "The client's key.", "tests": ["unique", "not_null"]},
              {"name": "segment", "tests": [{"accepted_values": {"values": ["HNW", "UHNW"]}}]}]}]}
```

A data test checks the data each time it is built; a **unit test** (A3.8) checks your code once, on inputs
you chose. The runner itself is code, so it gets unit tests; the models' output gets data tests.

## Lineage

The same graph read backwards is **lineage**. Upstream of `exposure_report` is everything it is built from;
downstream of `stg_fx_latest` is everything a bad exchange rate can reach. dbt selects with it: `model+` is a
model and everything downstream, `+model` everything upstream. `dbt build` runs each model and then its tests,
and skips everything downstream of a failure, so a broken input never flows into a report.

## The caveat

Passing tests mean the rules you wrote hold, not that the numbers are right. No generic test knows that a
client's sector weights should add up to one, or that a price is nine days old; those need tests of their
own. And a skipped model is not deleted: yesterday's report is still there, looking exactly like today's.
