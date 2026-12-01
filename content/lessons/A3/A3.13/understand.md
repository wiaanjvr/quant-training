# Jupyter and reproducible analysis

Last quarter Tobias showed the investment committee a chart: the model portfolio's growth of 100 over the
quarter, ending at 105.8, beside a range of one-year outcomes. This quarter the committee asked how it was
made. He opened the notebook, ran it, and got 104.7. Nothing in the code had changed. Two other things had:
the order in which cells were run, and the input file. A result that cannot be produced again cannot be
checked, and a number that cannot be checked should not have reached a committee.

## Notebooks: cells and a kernel

A Jupyter notebook is a list of **cells** attached to a **kernel**: a running Python process whose namespace
outlives every cell. Running a cell executes its code in that namespace and numbers the execution: `In [7]`
means it was the seventh thing the kernel ran. The notebook file saves the code and the last output of each
cell. It does not save the kernel's state, and it does not record the order in which anything happened.

There is no Jupyter in the workstation, but a kernel is easy to imitate: a dict, and `exec` running each
cell's code in it.

```python
kernel = {}
cells = {1: "closes = [100.0, 125.0, 80.0, 120.0]",
         2: "closes = closes[1:]        # drop the stale first close",
         3: "print(closes[-1] / closes[0])"}
for number in [1, 2, 3]:
    exec(cells[number], kernel)     # 0.96
```

## Three ways a notebook lies

| What happened | What you see | Why it misleads |
|---|---|---|
| A cell was **run twice** | the same code, one output | Cell 2 above, run twice, drops two closes: the result becomes 1.5 |
| Cells were **run out of order** | counts such as `[1] [5] [2] [6]` | A cell used a name defined further down; a fresh run fails, or uses a different value |
| A cell was **edited or deleted** | code that no longer matches its output | Variables made by the old code live on in the kernel |

The danger is a cell that changes something it reads: `closes = closes[1:]`, `df["close"] *= fx`,
`returns[t] = returns[t] * w`. Running it again applies it again. A cell that only defines new names from
old ones is **idempotent**: running it twice changes nothing.

The discipline is **Restart and Run All**: clear the kernel, then run every cell from the top, in order.
If the notebook fails, or its numbers change, it was never reproducible; you were looking at kernel state.
Do it before any number leaves your desk.

## From cells to functions

The cure is to make each step a **function whose result depends only on its arguments**: it reads no
globals, changes none of its inputs, and returns a new object. Then one function runs the steps in order.

```python
def daily_returns(closes):
    """Simple daily returns; the first date, which has no previous close, is dropped."""
    return closes.pct_change().iloc[1:]           # a new frame; closes is untouched

def portfolio_returns(returns, weights):
    """Daily return of a portfolio rebalanced daily to `weights`."""
    return (returns[list(weights)] * pd.Series(weights)).sum(axis=1)
```

Calling such a function twice gives the same answer twice, and calling it with other arguments gives their
answer, not one contaminated by an earlier run. A notebook can still be the place where you look at the
results; the functions are where the results come from. (Lesson A1.5 called this avoiding side effects.)

## Randomness on purpose

A simulation needs random numbers, and a reproducible one needs the *same* random numbers. A seeded
generator gives exactly that (lesson A3.2):

```python
rng = np.random.default_rng(20260930)      # one generator, made from the seed, for this run only
draws = rng.choice(daily, size=(2_000, 252))
```

Three rules. Create the generator from the seed inside the run, never once at the top of a notebook,
where a re-run would continue its sequence. Never use the global `np.random.normal` and friends, whose
state any other code can move. And treat the order and shape of the draws as part of the recipe:
`size=(2_000, 252)` and `size=(252, 2_000)` take the same numbers from the generator and arrange them into
different paths.

## Pinning the inputs

The input file was overwritten. The defence is a **fingerprint**: SHA-256 turns a file's bytes into 64 hex
characters, and changing a single byte changes the fingerprint completely.

```python
import hashlib

def sha256_of(path):
    with open(path, "rb") as handle:               # bytes, not text
        return hashlib.sha256(handle.read()).hexdigest()
```

Record the fingerprint when you run the analysis; before running it again, compare, and **refuse** if it
differs. Hash bytes, never decoded text: the same table saved with Windows line endings (`\r\n`) is a
different file, and a reproduction should know.

## The run manifest

Everything needed to produce a result again fits in a small JSON file written beside the outputs:

```json
{"inputs": {"prices": "9f2c..."},
 "parameters": {"seed": 20260930, "n_paths": 2000, "start": "2025-09-30"},
 "versions": {"python": "3.12.14", "numpy": "2.2.6", "pandas": "2.3.3"},
 "outputs": {"outcomes.csv": "41ab..."}}
```

`importlib.metadata.version("numpy")` and `platform.python_version()` give the versions (lesson A1.8). A
library upgrade can change a result, and the manifest says which versions to pin in a virtual environment
to rebuild the old one. Write it with `sort_keys=True`, and keep timestamps out of anything you compare:
two runs of the same analysis should produce byte-identical files.

## What a professional would add

Reproducible is not the same as correct. A wrong formula, a look-ahead in the data or an unadjusted price
reproduces perfectly, every time. Reproducibility is what lets someone else find those errors. And a seed
makes one simulation repeatable; it does not make that simulation the answer. Another seed gives another
draw, and the difference between them is the uncertainty you should be reporting.
