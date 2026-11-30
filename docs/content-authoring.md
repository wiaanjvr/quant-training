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

600 to 1,000 words. Lead with the firm's problem, then the ideas in the order the challenges need them.
For each idea: what it is, a minimal runnable example, why it matters here. For maths: the formula, every
symbol named, then the Python. Tables for comparisons. End with the caveat a professional would add.

### Explore

`explore.py` must run cleanly as shipped and must not already satisfy any experiment. Experiments ask the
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
| `s.call(name, *args, **kwargs)` | call the player's function (arguments are deep-copied); errors become readable failures |
| `s.call_with_output(name, *args)` | returns `(result, printed_text)` |
| `s.expect_no_mutation(name, *args)` | fails if the function modified its arguments |
| `s.fn(name)`, `s.var(name)`, `s.has(name)` | look up names with helpful messages when missing |
| `s.stdout`, `s.source`, `s.ns` | output of the player's top-level code, their source text, their namespace |
| `s.seconds(name, *args)` | best-of-three wall time, for efficiency checks |
| `s.uses_loop(within=None)`, `s.uses_comprehension(within=None)`, `s.uses_call("sum", within=None)`, `s.imports("math")`, `s.has_docstring(name)`, `s.function_node(name)` | static analysis of the source |

`expect`: `equal(actual, expected, what=)`, `close(actual, expected, tol=, rel=, what=)`,
`seq_close(actual, expected_list, tol=, what=)`, `is_type(actual, type, what=)`, `true(condition, message)`,
`raises(ExceptionType, fn, *args)`.

Write messages for a learner. `what` should be the expression as the player would type it. Use static
analysis sparingly and only when the *way* something is done is the learning objective.

## Review drills

`content/reviews/<slug>/` holds one challenge folder (`challenge.yaml`, `starter.py`, `solution.py`,
`checks.py`) with `id: R.<slug>`, `type: review`, one or two `concepts`, an `npc`, exactly three hints and
no `understanding`. A drill is a five-minute favour for a colleague that re-tests a mastered concept **in a
context different from the lesson that taught it**. Write at least two drills per important concept so that
consecutive reviews differ.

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
