# QUANTUM: Definition of the First Playable (Milestone 1)

**Read with:** [Game design](01-game-design.md) · [Progression model](06-progression-model.md) · [Roadmap](09-roadmap.md)

The first playable is a small, complete game. A new player can start it, learn real Python through five lessons set in the firm, pass a boss that needs all of them, see the office change because of what they built, close the game and find everything where they left it.

## 1. The player's journey

1. **Title screen.** New game, Continue or Load. The player names a profile.
2. **Arrival.** The player appears in the Quant Corner: a converted storeroom with one desk and one terminal. The atrium, Investment Research and the Boardroom are lit; seven other rooms are dark, each behind a door with a brass plaque saying what opens it.
3. **First ticket.** Dev Raman, at his operations desk in the atrium, has a brass marker. The player walks over (W A S D or arrows), presses E, and hears the problem: month-end returns are out by a few cents. A ticket for A1.1 lands in the work queue.
4. **The workstation.** At the terminal (or with Tab or T) the player opens the ticket and works through five stages:
   - **Understand:** reads the explanation and answers predict-the-output checks.
   - **Explore:** runs and changes code in a playground and a widget until the listed experiments are detected.
   - **Implement:** writes a guided function, runs it, reads output and errors, submits against checks.
   - **Apply:** solves a colleague's request with less guidance.
   - **Master:** solves an independent problem with hidden checks and limited hints, then answers interpretation questions.
5. **Getting stuck.** Exceptions are explained by the error tutor. Failed checks say what was expected. Hints open one level at a time and cost XP. After three failed attempts on Implement or Apply the solution can be revealed.
6. **Reward.** Passing Master stamps the ticket with the mastery seal, awards XP, marks the lesson's concepts mastered, and installs a capability object in the office. The next colleague's marker appears.
7. **Four more lessons.** A1.2 to A1.5, each a ticket from a colleague, each adding an object to the Quant Corner.
8. **Favours.** From the day after a lesson is mastered, Dev has quick favours: review drills on earlier concepts.
9. **The boss.** With A1.1 to A1.5 mastered, Eleanor Vale asks for a first cut of the research universe. A1.B1, Screener v0, is solved under Master rules. Passing it installs the Screener terminal in Investment Research.
10. **Anywhere along the way.** K opens the skill tree: the whole curriculum, 38 modules with their dependencies, the five shipped lessons live and everything else visibly planned. Esc opens the menu. Quitting and returning restores progress, code drafts and position.

## 2. Content

### 2.1 Lessons

Each lesson has all five stages and three graded coding challenges (Implement, Apply, Master). Concept lists and exact briefs live in each `lesson.yaml`; the contexts below are indicative.

| Lesson | Teaches | Firm context | Capability installed |
|---|---|---|---|
| **A1.1** Numbers, variables and returns | Variables, integers and floats, floating-point precision, simple and compounded returns | Dev's month-end figures are out by a few cents; client returns need computing properly | Second monitor |
| **A1.2** Strings and report formatting | Strings, string methods, slicing, f-strings and number formatting | Tickers and names arrive in inconsistent forms; a client page needs currency and percentages formatted correctly | Report printer |
| **A1.3** Collections: the holdings book | Lists, tuples, dictionaries, sets; portfolio weights | The holdings book lives in a spreadsheet; represent it as data and answer questions about it | Holdings ledger cabinet |
| **A1.4** Decisions and loops: screening rules | Conditionals, loops, accumulation patterns | Classify companies by rule and walk a price history to find its worst fall | Rules board |
| **A1.5** Functions: reusable analytics | Parameters and defaults, scope, lambda, comprehensions, sorting by key | The same calculations keep being retyped; turn them into reusable, well-named functions | Analytics shelf |

Lesson components:

| Component | Per lesson | Notes |
|---|---|---|
| Understand text | 1 | Built around a worked firm example; formulas in KaTeX with each term explained |
| Concept checks | At least 3 | Predict-the-output, multiple choice or numeric; each has an explanation |
| Explore | 1 playground with auto-detected experiments | Plus an interactive widget where it teaches more than code does: compound growth in A1.1, a drawdown stepper in A1.4 |
| Graded coding challenges | 3 | Starter, reference solution, checks in at least two categories, five hints |
| Hidden checks | On every Master | Concept-level feedback only |
| Interpretation questions | On every Master | Answered after the code passes |

### 2.2 Boss

**A1.B1, Screener v0.** Parse raw company lines into records; handle missing values and negative earnings; filter by criteria; rank; print a formatted report. Uses concepts from all five lessons. Master rules: hidden checks, hints capped at level 3, no solution reveal before passing. 150 XP. Uses a small generated company universe.

### 2.3 Review drills

At least six drills in `content/reviews/`, together covering the concepts of A1.1 to A1.5, each three to five minutes and set in a different context from the lesson that taught the concept.

### 2.4 Totals

| Item | Count |
|---|---|
| Lessons | 5 |
| Graded coding challenges | 15, plus 1 boss |
| Review drills | At least 6 |
| XP available unassisted | 5 × 150 + 150 = 900, plus 10 per drill passed |

### 2.5 Curriculum data

All six track files, `projects.yaml` and `meta.yaml` are present and valid, so the skill tree shows the full curriculum: every module, its lessons, tier, stage, prerequisites and planned milestone.

## 3. Engine

| System | In the first playable |
|---|---|
| World | One office floor; player movement and collision; camera follow; three colleagues (Dev, Tobias, Eleanor); markers; dialogue; sealed rooms with plaques; capability objects |
| Workstation | Stage stepper; brief pane; Monaco editor with autosaved drafts; Run and Submit; Console, Checks, Variables, Plots and Hints tabs |
| Execution | Real Python 3.12 in a subprocess sandbox: per-run workspace, no network, write access limited to the workspace, time and memory limits; NumPy, pandas, SciPy and matplotlib installed |
| Assessment | Checks by category; hidden checks; error tutor for common exceptions and timeouts; code review notes (advisory); interpretation questions |
| Hints | Five levels; XP cost; Master cap at level 3; solution reveal after three failed attempts |
| Progression | XP and rank display; concept states; weak flags; lesson gates; capability unlocks |
| Spaced repetition | Review queue with the canonical intervals; drills as favours; a development control to advance the clock |
| Curriculum interface | Skill tree with dependencies, mastery and weak markers; Firm panel with capabilities and statistics (time spent, attempts, hint use) |
| Persistence | Profiles; autosave; export and import |
| Content pipeline | Loader and validator; content test proving each solution passes and each starter fails |

## 4. Acceptance checklist

### Play

- [ ] A new profile can be created from the title screen and the player appears in the Quant Corner.
- [ ] The player can walk the floor, cannot pass through walls or furniture, and the camera follows.
- [ ] Sealed rooms are dark, cannot be entered, and their plaques state what opens them.
- [ ] Talking to Dev yields the A1.1 ticket, which appears in the work queue.
- [ ] The workstation opens from the terminal and with Tab or T; world keys do nothing while the editor has focus.
- [ ] All five stages of A1.1 can be completed in order. Only Explore can be skipped, and skipping it pays no XP.
- [ ] Mastering each lesson installs its capability object and unlocks the next ticket.
- [ ] With A1.1 to A1.5 mastered, Eleanor offers A1.B1; passing it installs the Screener terminal in Investment Research.

### Code execution

- [ ] Code typed in the editor runs as real Python; `print` output appears in the console.
- [ ] Variables left in the namespace appear in the inspector with type and value.
- [ ] A matplotlib figure created by the code appears in Plots.
- [ ] An exception shows the real traceback and an error-tutor explanation that does not give the fix.
- [ ] An infinite loop is stopped by the time limit with an explanation.
- [ ] Code cannot open a network connection or write outside its workspace.

### Assessment and hints

- [ ] Submitting the starter code fails; submitting the reference solution passes, for every challenge (automated).
- [ ] Failed visible checks show the call, expected and actual values; hidden checks show concept feedback only.
- [ ] Hints reveal one level at a time and reduce XP as specified; Master stops at level 3.
- [ ] The solution reveal is unavailable before three failed attempts and unavailable on Master before passing.
- [ ] Interpretation questions must be answered correctly to complete Master.
- [ ] Code review notes appear after submission.

### Progression

- [ ] XP is awarded once per stage and matches the rules in `meta.yaml`.
- [ ] Concepts move through introduced, practised and mastered; weak flags are set by the three signals and cleared by a passed drill.
- [ ] The skill tree shows all 38 modules with dependencies, with A1 lessons live and the rest marked as planned.
- [ ] A day after mastery (using the development clock), favours appear; passing lengthens the interval, failing resets it and flags the concept weak.
- [ ] Nothing is unlocked by XP alone.

### Persistence

- [ ] Closing the browser and restarting the servers restores progress, code drafts and world position.
- [ ] A profile exports to a file and imports into a fresh database without loss.
- [ ] Two profiles keep separate progress.

### Quality

- [ ] `cd backend && uv run pytest` passes (engine, API, content).
- [ ] `cd frontend && npm run build` passes.
- [ ] Screens conform to the [design system](08-design-system.md): palette, type and components; no generic dashboard layouts.
- [ ] Every lesson has been read through for correctness of Python, arithmetic and financial convention.

## 5. Not in the first playable

| Not included | Arrives |
|---|---|
| A1.6 to A1.8, A1.B2, and every other module's lessons (visible on the skill tree as planned) | Milestone 2 onward |
| Lessons that use pandas, NumPy or SQL (the libraries are installed, but nothing teaches them yet) | Milestone 2 |
| Mastering module A1, completing Stage 1, rank promotion | Milestones 2 and 3 |
| Naledi, Ingrid, Camille, Mira and Yusuf in the world; their rooms | With their stages |
| Placement checks, Master resits, interleaving credit for reviews | Milestone 2 |
| Docker executor | Milestone 2 (optional) |
| Market simulator, price histories, market environments | Milestones 3 and 4 |
| Research reports, written explanations, LLM-graded rubrics | Milestones 4 to 6 |
| Architecture, ML and production challenge types | With the modules that need them |
| Capstones | From Milestone 3 as prerequisites ship |
| Sound, music, rebindable keys, staff directory | After Milestone 1 |
