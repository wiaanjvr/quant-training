# Files: the custodian's exports

Every morning the custodian sends a file of the firm's positions, and every morning Dev retypes it into a
spreadsheet. He used to paste it, until the custodian swapped two columns one night and the sheet read
prices as quantities without a murmur. A file is a boundary: somebody else's decisions enter the firm
through it. This lesson is about reading one so that a change is noticed, and writing one that the next
reader can rely on.

Three modules of Python's standard library do the work. `import` makes a module's tools available under
its name; lesson A1.8 explains the machinery.

```python
import csv
import json
from pathlib import Path
```

## Opening a file

```python
with open("positions.csv", encoding="utf-8") as handle:
    for line in handle:            # one line at a time
        print(line.strip())        # each line still ends with "\n"
```

`with` is a **context manager**. It closes the file when the block ends, including when the block ends
with an exception: it is `try` and `finally` written for you. `handle.read()` returns the whole file as one
string, and `handle.write(text)` writes exactly the text it is given, adding no newline.

| Mode | Meaning |
|---|---|
| `"r"` | read (the default). A missing file raises `FileNotFoundError`. |
| `"w"` | write. **Empties the file the moment it is opened**, or creates it. |
| `"a"` | append to the end. |

A file holds bytes. The **encoding** is the rule that turns them into text, and you should state it every
time. Read UTF-8 bytes as `cp1252` and nothing fails: a client called Zoë becomes `ZoÃ«`. Files saved from a
spreadsheet often begin with an invisible byte-order mark, which glues itself to the first column heading;
`encoding="utf-8-sig"` removes it and reads ordinary UTF-8 as well.

## CSV: never split on commas

```text
account,client,ticker,quantity,price
VH-1002,"Adeyemi, F. and K.",BWS,"1,500",10.59
```

`line.split(",")` cuts that row into seven pieces. The `csv` module knows the quoting rules:

```python
with open("positions.csv", encoding="utf-8", newline="") as handle:
    for row in csv.reader(handle):         # each row is a list of text
        print(row[2], row[3])              # by position

with open("positions.csv", encoding="utf-8", newline="") as handle:
    reader = csv.DictReader(handle)        # the first row supplies the keys
    print(reader.fieldnames)               # ['account', 'client', 'ticker', 'quantity', 'price']
    for row in reader:                     # each row is a dict of text
        print(row["ticker"], row["quantity"])   # by name
```

Reading by position trusts the layout. Reading by name survives a moved column and raises `KeyError` on a
missing one. Better still, test `reader.fieldnames` before the first row and raise a `ValueError` that
names the missing column: a fault in the header is a fault in the whole file, and the right response is to
stop (A1.6). Read the rows inside the `with` block, while the file is still open.

Every value arrives as text, `"1,500"` included. Converting and validating it, row by row, is your job,
exactly as in A1.6.

Writing is the mirror image, and the writer adds quotes wherever a value needs them:

```python
with open("clean.csv", "w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=["ticker", "quantity"])
    writer.writeheader()
    writer.writerow({"ticker": "BWS", "quantity": 1500})
```

Pass `newline=""` whenever a file is handed to `csv`, which manages line endings itself.

## JSON: structure and types survive

CSV is a grid of text. JSON holds nested dicts and lists, and remembers which values are numbers:

```python
summary = {"as_of": "2026-01-13", "USD": 50287.3, "accounts": ["VH-1001", "VH-1002"], "pe": None}

with open("summary.json", "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2)     # indent makes the file readable

with open("summary.json", encoding="utf-8") as handle:
    loaded = json.load(handle)               # 50287.3 is a float again, None is None
```

| Python | JSON | Comes back as |
|---|---|---|
| `dict` | object | `dict`, with every key as text |
| `list`, `tuple` | array | `list` |
| `int`, `float`, `str` | number, number, string | the same |
| `True`, `False`, `None` | `true`, `false`, `null` | the same |

`json.dumps(value)` and `json.loads(text)` do the same to and from a string. Text that is not valid JSON
raises `json.JSONDecodeError`, which is a kind of `ValueError`. A number that arrives as a number is still
not a number you can trust: `int("12.5")` raises, but `int(12.5)` is `12`, without a word.

## Paths

A `Path` knows how to join itself to other names and how to take itself apart:

```python
folder = Path("exports")
path = folder / "positions_2026-01-13.csv"    # / joins
path.name        # 'positions_2026-01-13.csv'
path.stem        # 'positions_2026-01-13'
path.suffix      # '.csv'
path.exists()    # True or False
sorted(folder.glob("positions_*.csv"))        # every match, as Paths
path.read_text(encoding="utf-8")              # the whole file as one string
```

`glob` promises no particular order, so sort the result. Dates written year first sort correctly as text,
which is why the latest export is simply the last name in the sorted list. `open()` accepts a `Path`
wherever it accepts a string.

## The rules of the boundary

- Read by name, check the header, and stop if it is wrong.
- Reject a bad row with its reason, and write the rejects to a file as well: it is what goes back to the
  custodian.
- Never write over the file you were sent. The raw export is the evidence, and `"w"` destroys its target
  before your code has produced anything to replace it.

One caution a professional would add. A file that parses is not a file that is complete. Nothing in the
rows that arrived can tell you that forty others did not. That is why the custodian's cover note states a
row count and a control total, and why somebody compares them before trusting anything else.
