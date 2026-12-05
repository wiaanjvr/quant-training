# Content authoring guide

Curriculum content is data. Adding a lesson, a challenge or a review drill means adding files under
`content/`; no application code changes. `content/lessons/A1/A1.1/` is the reference example: read it before
writing anything.

```bash
cd backend && uv run pytest tests/test_content.py -q     # must pass before content is considered done
```

That suite proves, for every challenge: the reference solution passes every check, the starter does not,
hidden checks carry concept-level feedback, hints are progressive, and every lesson has all five stages.

## The standard

1. **Every task has a reason to exist at the firm.** A colleague needs it. No arbitrary exercises.
2. **Teach before testing.** Nothing is assessed that the lesson (or an earlier, declared `revisits`) has not
   prepared. Equally, do not hand-hold: a challenge that can be passed by copying the Understand text is too easy.
3. **Finance must be right and must be private-wealth relevant.** State units. Prefer realistic magnitudes.
   Companies, tickers and clients are fictional. Never imply that a historical number predicts a future one.
4. **Failure teaches.** Check messages say what was called, what was expected and what came back. Hidden
   checks give concept-level `feedback`, never their inputs.
5. **Independence rises.** Implement is `guided` (exact task and signature). Apply is `scaffolded` (interface
   given, method not). Master is `specified` (a colleague's specification, no method), at Apprentice tier.
   Higher tiers shift every stage one or two steps up the ladder in `content/curriculum/meta.yaml`.
6. British spelling. No em dashes in player-facing text. Second person, plain, specific.

## Lesson folder

```
content/lessons/<module>/<lesson>/
  lesson.yaml          ticket, concept checks, explore experiments, capability, debrief
  understand.md        the explanation (Markdown, KaTeX maths with $...$ and $$...$$)
  explore.py           playground starter code
  explore_checks.py    one check per experiment; the function name is the experiment id
  implement/ apply/ master/
    challenge.yaml  starter.py  solution.py  checks.py
```

### lesson.yaml

```yaml
id: A1.1                      # must exist in content/curriculum/track_*.yaml
title: Numbers, variables and returns
npc: dev                      # cast id from meta.yaml who hands over the ticket
location: quant_lab
estimated_minutes: 50
ticket:
  subject: Month-end returns are off by a cent
  summary: One or two sentences shown on the ticket card.
  dialog:                     # 4 to 6 lines; who is a cast id or "player"
    - {who: dev, text: "..."}
questions:                    # 3 to 6 concept checks, gate the Understand stage
  - id: q1
    type: predict             # predict (type the exact output) | mcq | numeric
    concept: py.numeric_types
    prompt: "..."
    code: |                   # optional; shown above the prompt's answer box
      print(7 / 2, 7 // 2, 7 % 2)
    answer: "3.5 3 1"         # predict: text; mcq: zero-based option index; numeric: number (+ tolerance)
    explain: "Why the answer is what it is, and why the tempting wrong answers are wrong."
explore:
  intro: Markdown. What to notice.
  widget: compound_growth     # optional; see Widgets
  widget_params: {start: 1000000, rate: 0.08, years: 20}
  experiments:                # 3 or 4, each auto-detected when the player runs matching code
    - id: e1
      prompt: "An instruction that requires the player to change and run code."
      insight: "Shown once detected: what the experiment demonstrates."
capability:                   # what mastering the lesson gives the firm; shown in the office
  id: returns_toolkit
  name: Returns toolkit
  description: One or two sentences. End with the visible change in the office.
debrief:                      # 2 or 3 lines from the colleague once the lesson is mastered
  - {who: dev, text: "..."}
```

### understand.md

700 to 1,100 words. Lead with the firm's problem, then the ideas in the order the challenges need them.
For each idea: what it is, a minimal runnable example, why it matters here. For maths: the formula, every
symbol named, then the Python. Tables for comparisons. End with the caveat a professional would add.

**Maths and money in Markdown.** Inline maths is `$...$`; display maths goes between `$$` lines on their own:

```
$$
\text{FCF} = \text{CFO} - \text{capex}
$$
```

A `$` always starts maths, so never write money with a dollar sign ("$100 and $200" becomes one broken
formula). Write the currency code: USD 1,250, GBP 3.2 million, ZAR 40 million. KaTeX handles `bmatrix`,
`aligned`, `\sum`, `\mathbb{E}`, `\operatorname{Var}`, `\binom` and `\text`. Run
`cd backend && uv run python ../tools/check_maths.py <your lesson ids>` before you finish: it typesets every
brief, hint, question and explanation as the client does and reports formulas that fail or read like prose.

### Explore

`explore.py` must run cleanly as shipped and must not already satisfy any experiment. Experiment checks run even when the player's code raised, so an experiment can ask the player to provoke an error: detect it with `s.error` (`None`, or a dict with `type`, `message` and `line`). Experiments ask the
player to *change something and observe*: a prediction they can verify, a failure they can provoke, a
surprising result. `explore_checks.py` detects each one from the namespace, the output (`s.stdout`) or the
source; keep detection tolerant about names only where the prompt does not fix them.

### Widgets

Interactive demonstrations rendered above the playground. Available:

| `widget` | `widget_params` | Shows |
|---|---|---|
| `compound_growth` | `start`, `rate`, `years` | growth curve with rate, horizon and compounding-frequency sliders |
| `format_lab` | `value` (number), `specs` (list of format specs to offer) | live result of `format(value, spec)` from real Python |
| `weights_bar` | `holdings` (mapping ticker to market value) | editable position values with weights that always sum to one |
| `drawdown_stepper` | `prices` (list), `label` | steps a loop through a price path showing running peak and drawdown |
| `distribution_explorer` | see below | pdf/pmf and cdf of six distributions, tail probability at a threshold, moments, normal overlay |
| `clt_sampler` | see below | histograms of sample means from skewed or fat-tailed parents against N(mu, sigma^2/n) |
| `matrix_transform` | see below | a 2x2 matrix acting on the plane: determinant, eigenvectors, covariance ellipses |
| `gradient_descent` | see below | contour plot of a loss with the path of gradient descent, learning rate and momentum |
| `discount_sensitivity` | see below | DCF value against the discount rate, terminal-value share, a 3x3 sensitivity grid |

Parameters of the Milestone 3 widgets (every one is optional; rates are decimals):

| `widget` | `widget_params` and defaults |
|---|---|
| `distribution_explorer` | `distributions`: any of `normal`, `t`, `lognormal`, `uniform`, `binomial`, `poisson` (default all); `initial` (default the first offered); `threshold` in x-axis units, applied to the initial distribution (`-0.02` is a 2% daily loss for `normal` and `t`) |
| `clt_sampler` | `parents`: any of `uniform`, `exponential`, `t`, `bernoulli` (default all); `n` 5, snapped to the nearest of 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200; `samples` 1000 (200 to 5,000); `seed` 1 |
| `matrix_transform` | `matrix` `[[1, 0], [0, 1]]`; `presets`: any of `identity`, `rotation`, `shear`, `scaling`, `reflection`, `singular`, `covariance` (default all); `covariance` false (start in covariance mode, sigma1 1.5, sigma2 0.8, rho 0.6) |
| `gradient_descent` | `surface`: `round` (default), `elongated` or `line_fit`; `learning_rate` (default 0.1, 0.085 or 0.1 by surface; 0.001 to 1.2) and `start` `[w1, w2]`, both for the initial surface only; `momentum` false |
| `discount_sensitivity` | `cash_flow` 100, `currency` "GBP", `units` "m", `growth` 0.05, `terminal_growth` 0.02, `rate` 0.08, `years` 5 |

Omit `widget` when none fits; the playground and experiments are sufficient. New widgets are React
components in `frontend/src/ui/widgets/` registered by name.

## Challenge folder

### challenge.yaml

```yaml
id: A1.1.implement            # <lesson>.<stage>
title: Two returns the firm can trust
type: mathematical            # programming_puzzle | data | mathematical | research | ml | architecture | debugging | production | boss | review
brief_mode: guided            # guided | scaffolded | specified | open | defended
npc: dev                      # who is asking
concepts: [py.variables, fin.simple_return]   # concepts this challenge gives evidence for
revisits: [fin.simple_return]                 # earlier concepts deliberately re-tested (optional)
brief: |
  Markdown. The business problem first, then exactly what to build at this independence level.
acceptance:                   # 3 to 5 bullets the player can check their work against
  - "`simple_return(100.0, 110.0)` returns `0.10`"
hints:                        # exactly 5 for implement/apply; exactly 3 for master, boss parts and reviews
  - "1 conceptual nudge: a question that points at the idea"
  - "2 name the technique or tool"
  - "3 explain the approach in prose"
  - "4 partial pseudocode (fenced block, not Python)"
  - "5 partial implementation: one function or the key line, never the whole solution"
understanding:                # required for master; optional elsewhere. Same schema as lesson questions.
  - {id: u1, type: mcq, prompt: "...", options: ["..."], answer: 0, explain: "...", concept: fin.compounding}
debrief: What a professional would notice about the finished work. Shown after a pass.
xp: 40                        # optional override of the stage default in meta.yaml
datasets: [v1/universe.csv]   # optional; copied into the workspace
quality: {docstrings: true}   # optional review rules: docstrings, required
limits: {run_s: 6, check_s: 2, memory_mb: 768}   # optional overrides
check_after_error: true      # optional: grade even when the player's code or SQL raised (read s.error);
                             # for challenges where a failure part-way is the scenario (transactions)
```

Understanding questions must test *interpretation*: what a result means, what it does not mean, what a
client should be told. At least one per Master challenge should guard against over-reading a number.

### starter.py, solution.py

`starter.py`: for `guided`, function signatures with docstrings and a placeholder body; for `scaffolded`,
signatures with `...`; for `specified`, a comment naming the task and nothing else. It must run without a
syntax error and must fail the checks. `solution.py` is the reference implementation the player sees after
passing: idiomatic, documented, using only what has been taught so far.

### checks.py

```python
from qcheck import check, expect

@check("A rise from 100 to 110 is a return of 0.10", concept="fin.simple_return",
       feedback="Shown under the specific failure: the idea to revisit, not the answer.")
def gain(s):
    s.expect_call("simple_return", 100.0, 110.0, returns=0.10)

@check("Hidden check", hidden=True, category="edge", concept="fin.simple_return",
       feedback="Required for hidden checks. Describe the *kind* of case, never the inputs.")
def odd_prices(s):
    s.expect_call("simple_return", 0.84, 0.63, returns=-0.25)
```

`@check(title, *, category="correctness", hidden=False, concept=None, feedback=None, points=1)`

Categories: `correctness`, `edge`, `numerical`, `efficiency`, `quality`. Aim for 6 to 10 checks per
challenge, at least one `edge`, and for Master at least two hidden checks that probe what the brief implies
but the visible checks do not show. Function names are the check ids and must be unique within the file.

The submission object `s`:

| Member | Purpose |
|---|---|
| `s.expect_call(name, *args, returns=value, tol=1e-9, **kwargs)` | call and compare; floats and lists of floats use the tolerance, everything else is exact |
| `s.call(name, *args, **kwargs)` | call the player's function (arguments are deep-copied where they can be; modules, files and connections are passed as they are); errors become readable failures |
| `s.call_with_output(name, *args)` | returns `(result, printed_text)` |
| `s.fn(name)(*args)` | call without copying, when the check needs object identity (is the same object returned? was the caller's list mutated?) |
| `s.expect_no_mutation(name, *args)` | fails if the function modified its arguments |
| `s.fn(name)`, `s.var(name)`, `s.has(name)` | look up names with helpful messages when missing |
| `s.stdout`, `s.source`, `s.ns` | output of the player's top-level code, their source text, their namespace |
| `s.seconds(name, *args)` | best-of-three wall time, for efficiency checks |
| `s.uses_loop(within=None)`, `s.uses_comprehension(within=None)`, `s.uses_call("sum", within=None)`, `s.imports("math")`, `s.has_docstring(name)`, `s.function_node(name)` | static analysis of the source |

`expect` works with NumPy arrays and pandas objects as well as plain values (NaN equals NaN in `equal`; `from qcheck import same` gives the same comparison for your own logic, and `short(value)` a readable rendering). `expect`: `equal(actual, expected, what=)`, `close(actual, expected, tol=, rel=, what=)`,
`seq_close(actual, expected_list, tol=, what=)`, `is_type(actual, type, what=)`, `true(condition, message)`,
`raises(ExceptionType, fn, *args)`.

Write messages for a learner. `what` should be the expression as the player would type it. Use static
analysis sparingly and only when the *way* something is done is the learning objective.

## Independence by tier

The module's `tier` in the curriculum map sets how much each stage tells the player.

| Module tier | Implement | Apply | Master |
|---|---|---|---|
| 1 Apprentice | `guided` | `scaffolded` | `specified` |
| 2 Junior Analyst | `scaffolded` | `specified` | `specified`, stated as a business problem with an acceptance specification |
| 3 Quantitative Analyst | `specified` | `specified` | `open`: the player chooses the design; checks assess behaviour, not structure |
| 4 and 5 | `specified` | `open` | `open` or `defended` |

Implement and Apply always carry five hints; Master, boss parts and drills carry three.

## Rules that keep the curriculum coherent

- **Predict-the-output questions run for real.** The test suite executes the `code` of every `predict`
  question as plain Python and compares what it prints with the answer key. The code must therefore be
  self-contained, run as a single file (no datasets, no workspace files, no other modules), and may import
  only installed libraries. Ask for output a
  person can type exactly: a single value or one short line. Never ask the player to retype a DataFrame or
  array as printed; use `mcq` or `numeric` about it instead. There are no predict questions for SQL: use
  `mcq` or `numeric`. A `numeric` question whose code runs on its own and prints one number is checked the
  same way. When code is only illustrative (it reads files the test cannot see, or calls the player's own
  functions), add `runnable: false` to the question.
- **Unique names when several authors work at once.** Prefix review drill folders and ids with the lesson,
  for example `content/reviews/a3_6_fill_forward/` with `id: R.a3_6_fill_forward`, so that two authors can
  never write to the same folder. Capability ids must be unique across the curriculum (a test enforces it).

- **Use the curriculum map.** A lesson's id, name, concepts introduced, `revisits` and firm context are fixed
  in `content/curriculum/track_*.yaml`. Use exactly those concept ids in `concepts`, and re-test the listed
  `revisits` on purpose. Do not invent concept ids.
- **Only what has been taught.** A challenge may require a construct only if this lesson teaches it or an
  earlier lesson did: earlier in the same module, or anywhere in a module this one (transitively) requires.
  Read the earlier lessons' concept lists in the map before writing.
- **Who hands over the ticket.** `npc` in `lesson.yaml` must be a colleague present in the office:
  `dev`, `tobias` or `eleanor`. Other cast members (`naledi`, `ingrid`, `camille`) may be the requester named
  inside a challenge (`npc` in `challenge.yaml`) or in the dialogue.
- **Capabilities.** Every lesson declares one: a unique snake_case `id`, a `name`, and one or two sentences on
  what the firm can now do. Do not promise a visible change in the office unless the lesson's brief says an
  object exists for it.
- **One drill per lesson.** Each lesson ships at least one review drill (see below) for its most important
  concept or two, set in a context the lesson did not use.
- **Datasets.** Use the catalogue below or small files of your own under the challenge's `files/`. Never
  download anything; the sandbox has no network.

## Challenge variants

### Support files and multi-file work

Anything under `<challenge>/files/` is copied into the run workspace beside the player's code, keeping its
relative path. Use it for custodian exports the player must read, for a small package the player imports
(`files/vh/returns.py` is importable as `vh.returns`), or for a module with a planted defect. For a lesson's
Explore stage, put the files in `<lesson>/files/`. The workspace is writable, so player code can create files
and checks can read them back; it is deleted after every run, so nothing persists between runs.

Player code can import modules that sit in the workspace, but the workspace comes last on the import path: a file named like a standard-library or installed module (`random.py`, `csv.py`) does not replace it.

### Datasets

`datasets: [v1/universe.csv]` copies files from `content/datasets/` into the workspace by base name.
For Explore, declare them under `explore.datasets` in `lesson.yaml`. `validate_content.py` fails on a path
that does not exist (the run itself would skip it silently).

A lesson file that several stages share and that is larger than about 300 KB goes once in
`content/datasets/lessons/<module>/` and is declared with `datasets:` by every stage that needs it, instead of a
copy under each `files/` folder. Its generator stays in `generators/lesson_files/`.

| File | Contents |
|---|---|
| `v1/universe.csv` | 60 fictional companies as a custodian exports them: fundamentals with deliberate defects (see `v1/manifest.json`) |
| `v1/market/*` | Clean and as-exported market data: securities, daily prices with market regimes, annual fundamentals, clients, accounts, holdings, transactions (see `v1/market/manifest.json`) |
| `v1/firm.db` | The same market data as a SQLite database, for SQL challenges |
| `v1/environments/*` | Alternative histories of the v1 market (same 60 companies, calendar and starting closes): `calm_bull`, `bear`, `high_volatility`, `regime_change`, `rate_shock` (with 2Y and 10Y yields), `liquidity_crisis` (volume collapse, spreads widen). Each is `<name>_prices.parquet` (date, ticker, close, volume, spread_bps) and `<name>_market.csv` (date, regime, index in USD). For checks that re-run a solution on markets it never saw. See `v1/environments/manifest.json` |
| `v1/screening/screening.db` | 2,000 fictional companies: month-end closes (each company's own month end), every quarterly filing with its publication date and every restatement, delistings, four currencies (CAP01) |
| `v1/research/*` | The screening universe as a careless vendor sells it: `vendor_prices.csv` without the 142 delisted companies (survivorship bias) and `vendor_fundamentals.csv` stamped at period end with the final restated figures (look-ahead bias). `manifest.json` measures both traps |
| `v1/finance/*` | Income statements, balance sheets (FY2020 opening to FY2025) and cash flow statements for the 60 companies, tied exactly to `fundamentals.csv`; daily government yield curves and policy-rate decisions for USD, GBP, EUR and ZAR; monthly CPI and unemployment, quarterly GDP; daily gold and Brent; six funds with NAVs and market prices; 64 bonds with clean prices. Read `v1/finance/manifest.json` (conventions, identities, planted stories) before using any of it. |

### SQL challenges

Set `language: sql` in `challenge.yaml` and list the database under `datasets` (or put a small one under `files/`). A `setup.sql` file in the challenge folder is executed against the database before the player's script runs, and before the untouched reference copy is taken: use it to create the tables and rows a challenge needs, on its own or on top of `v1/firm.db`. A lesson's playground uses `explore_setup.sql` the same way. `setup.sql` applies to SQL challenges only: a Python challenge that drives SQLite ships its database under `files/`, or its checks build one. The player's file is
`starter.sql` / `solution.sql`; checks are still `checks.py`. The player's script is executed statement by
statement against a fresh copy of the database; the rows of its last query are the result.

```python
from qcheck import check, expect

REFERENCE = """
SELECT s.sector, COUNT(*) AS companies
FROM securities AS s
GROUP BY s.sector
ORDER BY companies DESC, s.sector
"""

@check("One row per sector with its company count", concept="sql.group_by",
       feedback="Each sector should appear once. A count per group needs GROUP BY.")
def per_sector(s):
    s.expect_result(REFERENCE, ordered=True)
```

| Member | Purpose |
|---|---|
| `s.expect_result(reference_sql, ordered=False, check_names=True, tol=1e-6)` | compare the player's result set with a reference query run on an untouched copy of the database; reports wrong columns, wrong row count, or the first differing row. Pass `fresh=False` when the reference must see tables or rows the player's statements created (design and DDL challenges) |
| (foreign keys) | `PRAGMA foreign_keys = ON` is set for the player's connection, so schema challenges can rely on foreign-key enforcement |
| `s.expect_result(rows=[...], columns=[...])` | compare with literal rows. Prefer this for at least one check per challenge, with rows you have verified by hand |
| `s.result` | the player's `ResultSet` (`.columns`, `.rows`, `.column("name")`, `len()`), or `None` |
| `s.query(sql, fresh=False)` | run SQL for the check: on the database as the player's statements left it, or `fresh=True` on the untouched copy |
| `s.plan()` | SQLite's `EXPLAIN QUERY PLAN` for the player's last `SELECT`, for index and scan checks |
| `s.sql_uses("group by", "having")` | keywords present in the player's SQL, ignoring comments, strings and case |
| `s.statements` | the player's statements, in order |
| `s.query(sql, committed=True)` | run SQL through a second connection that sees only what the player committed |
| `s.in_transaction` | True if the player opened a transaction with BEGIN and never closed it |
| `s.rerun(changes_sql)` | run the player's statements again on a fresh copy with `changes_sql` applied first; returns their last result |
| `s.expect_rerun(changes_sql, reference_sql, ordered=False, seconds=1.5)` | the player's query, re-run on changed data, must match the reference run on the same changed data. Use it in hidden checks to catch answers hard-coded to today's data |

Transactions behave exactly as in the `sqlite3` shell: each statement commits on its own unless the script
opens a transaction with `BEGIN`, which then lasts until `COMMIT` or `ROLLBACK`. A transaction left open
stays open for the checks. Up to 250,000 rows of the last query are kept for assessment; the Result tab
shows the first 200. Several statements may share a line.

For a SQL lesson's playground set `explore.language: sql`, list the database under `explore.datasets`, and
name the files `explore.sql` and `explore_checks.py`. State in the brief whether row order and column names
matter; when the brief asks for a sort, check with `ordered=True`. SQLite is the dialect: say so wherever it
differs from the SQL standard or from PostgreSQL.

### Challenges where the player writes tests

Give the function under test in the starter and ask for `test_*` functions. Assess them by running them
against the correct implementation and against deliberately faulty ones:

```python
@check("Your tests pass against the correct implementation")
def sound(s):
    s.expect_tests_pass()

@check("Your tests notice a percentage where a decimal belongs", concept="se.unit_tests",
       feedback="Assert on a specific expected value, not only on the sign or the type.")
def catches_percent(s):
    s.expect_tests_catch("simple_return", lambda a, b: (b - a) / a * 100, "returns a percentage")
```

`s.tests()` lists the player's test functions and `s.run_tests(replace={name: faulty})` returns
`(name, passed, message)` for each. `pytest` is installed in the sandbox and can be run in-process with
`pytest.main(["-q", "-p", "no:cacheprovider", "test_file.py"])` when a lesson is about the tool itself.

### Debugging challenges

`type: debugging`: the starter is working-looking code with planted defects and a brief that describes the
symptom, not the cause. Checks assert the corrected behaviour. State how many defects there are.

### Efficiency

`s.seconds(name, *args)` gives the best of three timings. Set the budget at least five times the reference
solution's time on the same input, and prefer a comparison the player controls (a vectorised function must
beat a provided loop by a stated factor) over an absolute number.

### Charts

matplotlib figures are captured automatically in the house style. Plotly figures are captured when the code
calls `fig.show()` or leaves a figure in a top-level variable; they render interactively in the Plots tab.
Checks can inspect either: matplotlib figures stay open while checks run (`plt.gcf()`, `plt.get_fignums()`, `fig.axes[0].lines`), and Plotly figures are objects in `s.ns`. The house style left-aligns titles, so read a title with `from qcheck import chart_title; chart_title(ax)` rather than `ax.get_title()`.

### Processes

`sandbox: {processes: true}` in `challenge.yaml` (or under `explore` in `lesson.yaml`) permits `fork` inside
the sandbox for multiprocessing lessons. Functions sent to worker processes must be picklable: define them in a module under `files/`, not in `checks.py`. A player thread that deadlocks inside a check cannot be interrupted by the per-check time limit; the run's overall time limit stops it instead, and the submission is reported as timed out, so design concurrency checks with timeouts the player's code must honour. Use `multiprocessing.get_context("fork")`; the spawn start method
cannot import the player's code. Threads and `asyncio` need no option.

### Numbers: tolerances, randomness and cross-checks

Assess what the mathematics fixes, never the presentation, and allow only the error a correct method makes.
`expect.close(actual, expected, kind=...)` applies the house policy (`qcheck.TOLERANCES`):

| `kind` | Allows | Use for |
|---|---|---|
| `closed_form` | relative 1e-9 | a formula evaluated directly |
| `numerical` | relative 1e-6 | root-finding (a yield), numerical derivatives and integrals, optimiser output |
| `money` | 0.005 absolute | amounts reported to the cent (or to the hundredth of a million in statements) |
| `rate` | 5e-7 absolute | yields and returns as decimals, to a hundredth of a basis point |

Every formula the player implements is cross-checked against an independent computation in `checks.py`: a
closed form, a library (`numpy`, `scipy.stats`, `scipy.optimize`) or a hand-verified value, never the
player-facing solution.

**Randomness.** A function that draws random numbers takes `rng`, a `numpy.random.Generator` made with
`np.random.default_rng(seed)` (as A3 taught), and draws only from it. State this in the brief and the
signature. Checks then use:

- `s.expect_reproducible("simulate", ..., n=1000)`: the same seed gives the same result and another seed a
  different one (the helper passes `rng=` itself);
- `s.uses_global_random(within="simulate")`: true if the code draws from hidden global state
  (`np.random.normal`, `random.random`);
- `expect.estimate(value, truth, se, z=4.0, what=...)`: a sampled estimate is within `z` standard errors of the
  true value. Compute `se` from the sample size the check itself chose. At z = 4 a correct simulation fails
  about once in 16,000 runs.

Never compare a player's random draws with yours exactly unless the brief fixes the generator, the seed and
the order of every draw. `scipy.stats` draws take the generator as `random_state=rng`; `.rvs(...)` without it
counts as global randomness. With `rel=`, `expect.close` keeps an absolute floor of `1e-9` unless you pass
`tol=0`: set it explicitly when the expected values are themselves tiny.

### Structured findings

Research-style challenges end with the player's findings as a dictionary their code builds, so that
conclusions are assessed as well as numbers:

```python
found = s.findings({"sharpe": "number", "significant": "bool",
                    "verdict": ("skill", "luck", "cannot tell"), "limitations": "text"})
expect.close(found["sharpe"], reference_sharpe, kind="numerical", what="FINDINGS['sharpe']")
expect.true(found["verdict"] == "cannot tell", "...")
```

`s.findings(fields, variable="FINDINGS", min_words=12)` checks that the dict exists with exactly those keys
and kinds (`"number"`, `"bool"`, `"text"` of at least `min_words` words, or a tuple of allowed strings) and
returns it. The brief names the variable and every key. Judge the content in further checks: reported figures
must reproduce from the player's own computation and from yours, and a choice must follow from the evidence.
Free text is checked for presence and length only; say so in the brief, and never claim to have assessed it.

### Research work: look-ahead, backtests and reports

Strategy, factor and risk lessons are assessed on method, never on performance. A check never awards marks for
a higher return, a better Sharpe ratio or a tighter fit.

- **Look-ahead.** `s.expect_no_lookahead("signal", prices, 20)` calls the player's function on the full
  history and on the history cut off at several dates, and fails if any date's value changes when later rows are
  added. It works for any signal that returns a Series or DataFrame indexed by date (or pass `date_column=` for
  long tables). Every further dated argument is cut too; name others with `cut={0: "published_on"}`. Probe
  dates are the dates the output reports. Use it on every signal, factor and feature the player computes from a
  time series.
- **Reference backtest.** `from qcheck import backtest, walk_forward_splits`. `backtest(weights, returns,
  cost_bps, lag=1, risk_free=None)` is the firm's reference: target weights indexed by decision date (daily or
  only on rebalance dates) earn the first return dated after the decision; holdings drift between rebalances;
  costs are basis points on one-way turnover (target minus drifted weights) when the new weights take effect;
  leftover weight is cash earning `risk_free`. It returns gross and net series, turnover, the held weights and
  metrics (the Sharpe ratio is on excess returns when `risk_free` is given). `docs/briefs/c4_definitions.md`
  section 8 has the details. Compare the player's figures with it on the same data, including on out-of-sample
  windows and on environments the player never saw. `walk_forward_splits(dates, train, test, step, expanding)`
  gives the same windows the brief describes.
- **Net or gross.** Every return series in a brief is labelled net or gross of fees and costs. A fund's NAV
  return is already net of its charge: never subtract the charge again.
- **Reports.** A research deliverable is a Markdown file the player's code writes (`report.md`) together with a
  `FINDINGS` dictionary. The run returns the file and the workstation shows it in a Report tab.
  `s.report(["Hypothesis", "Method", "Results", "Limitations"], min_words=30)` checks the sections exist (a
  heading containing the name; a heading that is exactly the name, or a sub-heading, wins over a title that
  merely contains it), and `s.expect_figures_reported({"Sharpe ratio": value, ...})` checks that each figure
  appears in the text to the precision shown, as a decimal, a percentage, with thousands separators or in
  scientific notation (`1.2e-05`, `1.2 × 10^-5`; `figure_appears` underneath).
- **Processor time.** A run, its checks included, may use 10 seconds of processor time (`Limits.cpu_s`) unless the
  challenge raises it with `limits:` (the screening-database challenges allow 120 to 200). A check that re-runs a
  solution on several environments multiplies its cost; raise the limit only for work that is slow by nature, and
  say in the brief how long a reasonable solution takes; an overrun now reports
  `TimeLimitExceeded` instead of a bare exit status.
  The brief must name the file, the sections and the figures. Every strategy or research report has a
  Limitations section. Prose is checked for presence and length only, and the game never claims to have
  assessed it.

### Libraries

Player code can import: `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `plotly`, `polars`, `pyarrow`,
`pydantic`, `pytest`, `cvxpy` (from Milestone 4; solvers Clarabel, OSQP, SCS and SciPy; dual values are
available on constraints), and the standard library (including `sqlite3`, `dataclasses`, `asyncio`, `cProfile`,
`tracemalloc`). Nothing else is installed. Check an optimiser's answer against a closed form or an
independent formulation (minimum variance is proportional to $\boldsymbol\Sigma^{-1}\mathbf{1}$), never
against cvxpy itself.

## Review drills

`content/reviews/<slug>/` holds one challenge folder (`challenge.yaml`, `starter.py`, `solution.py`,
`checks.py`) with `id: R.<slug>`, `type: review`, one or two `concepts`, an `npc`, exactly three hints and
no `understanding`. A drill is a five-minute favour for a colleague that re-tests a mastered concept **in a
context different from the lesson that taught it**. Write at least two drills per important concept so that
consecutive reviews differ.

## Capstones

A capstone from `curriculum/projects.yaml` is authored as a lesson in `content/lessons/CAP/<id>/` with
`kind: capstone`, the same shape as a boss (a briefing in `understand.md`, then `parts`). It opens when every
module in its `requires` list is mastered, and its parts share `rules.xp.capstone`. Its brief is the
capstone's own: a problem, constraints and acceptance criteria at the capstone's independence level, nothing
about method. Rank gates name capstones, so a capstone is never optional.

## Boss lessons

`lesson.yaml` with `kind: boss`, a ticket, an `understand.md` briefing (the business problem, the
acceptance specification, the constraints; no method), no `questions`, no `explore`, and:

```yaml
parts:
  - {id: part1, label: Parse}
  - {id: part2, label: Screen}
  - {id: part3, label: Report}
```

Each part is a challenge folder assessed under Master rules (three hints, hidden checks, no reveal). Parts
build on each other: later starters may include the reference solution of earlier parts so that a player is
never blocked by their own earlier design, and `understanding` questions belong on the final part.
