# QUANTUM: Game Design Document

**Read with:** [Product requirements](00-product-requirements.md) · [Progression model](06-progression-model.md) · [Design system](08-design-system.md) · [First playable](10-first-playable.md)

## 1. Premise and fantasy

Vale & Harrow Private Wealth manages money for high-net-worth and ultra-high-net-worth families. Its partners are fundamental investors who distrust black boxes and run the firm on judgement, research notes and fragile spreadsheets. They have hired one person, you, as the firm's first Quantitative Technology Specialist, and given you a converted storeroom with a basic computer: the Quant Corner.

The fantasy is **being the person who builds it**. You are not a student and nobody is setting you homework. Colleagues bring you problems they actually have. You solve them in Python. What you build stays built: it appears in the office, colleagues start relying on it, and their next request assumes it exists. Over the course of the game a storeroom becomes a laboratory, and a spreadsheet firm becomes one with a research platform, a risk engine, an AI research desk and production infrastructure.

### Design pillars

| Pillar | What it means in practice |
|---|---|
| Real work | Code executes. Outputs are inspected. Checks are automated and some are hidden. |
| A reason for everything | Every challenge is a request from a named colleague with a stated business consequence. |
| Earned progress | New rooms, tools and briefs open only on evidence of mastery. |
| A place, not a menu | Work is collected by walking the floor and talking to people. The office is the progress bar. |
| Honest difficulty | No concept is tested before it is taught, and nothing is solved for the player. |

## 2. The core loop

```mermaid
flowchart LR
    A[Colleague has a problem] --> B[Ticket in work queue]
    B --> C[Understand and Explore]
    C --> D[Write Python]
    D --> E[Run]
    E --> F[Inspect output]
    F -->|wrong or unclear| G[Debug: error tutor, checks, hints]
    G --> D
    F --> H[Submit: visible and hidden checks]
    H -->|fail| G
    H -->|pass| I[XP, mastery, capability installed]
    I --> J[Harder ticket that assumes the last one]
    J --> A
```

| # | Loop step (specification 1.2) | Screen | Mechanic |
|---|---|---|---|
| 1 | Receive a problem | Office floor | A colleague with work for you shows a brass marker. Press E to talk; the conversation ends with a ticket. |
| 2 | Understand the business problem | Ticket card | The ticket states who is asking, why it matters to a client or the firm, and what "done" means. |
| 3 | Learn the concepts | Workstation: Understand, Explore | Explanation with a worked example from the firm, predict-the-output checks, then experiments in a playground or widget. |
| 4 | Develop a solution | Workstation: Implement, Apply, Master | Monaco editor with starter code that thins out as the lesson proceeds. |
| 5 | Execute | Run | Real CPython in the sandbox, typically under a second. |
| 6 | Inspect outputs | Console, Variables, Tables, Plots | Printed output, a variable inspector, dataframe previews, captured figures. |
| 7 | Debug and improve | Error tutor, check rows, hint ladder | Exceptions are explained conceptually; failed checks say what was expected; hints escalate in five levels. |
| 8 | Pass automated assessment | Submit | Visible and hidden checks across assessment categories, code review notes, then interpretation questions. |
| 9 | Rewards and unlocks | Back on the floor | XP, concept mastery, a capability object installed in the office, the next ticket. |
| 10 | Apply in harder scenarios | Later tickets, bosses, drills, capstones | Later lessons declare which earlier concepts they revisit; briefs give less; favours test recall weeks later. |

## 3. The world

One floor of a converted townhouse, seen in 3/4 top-down view at night. Two rows of five rooms face each other across a central atrium. The player walks it freely; the camera follows.

```text
+-------------+-------------+-------------+-------------+-------------+
| Data        | Quant       | AI Research | Cloud       | Financial   |
| Engineering | Corner      | Laboratory  | Infra.      | Markets     |
| (sealed)    | (yours)     | (sealed)    | Centre      | Room        |
|             |             |             | (sealed)    | (sealed)    |
+----  -------+----  -------+----  -------+----  -------+----  -------+
|   Atrium:   Dev's operations desk · coffee point · noticeboard      |
+----  -------+----  -------+----  -------+----  -------+----  -------+
| Investment  | Portfolio   | Executive   | Risk        | Client      |
| Research    | Management  | Boardroom   | Management  | Advisory    |
| (open)      | (sealed)    | (open)      | (sealed)    | (sealed)    |
+-------------+-------------+-------------+-------------+-------------+
```

The plan is indicative; `frontend/src/game/world/layout.ts` is the source of truth.

| Location (id) | Opens | State at Milestone 1 | Who is there | What happens there |
|---|---|---|---|---|
| Quant Corner, later Quantitative Research Laboratory (`quant_lab`) | Stage 1 | **Open** | You | Your terminal (work queue and workstation), whiteboard (skill tree), filing cabinet (archive of delivered work) |
| Atrium | Always | **Open** | Dev Raman | Dev's operations desk; favours (review drills) |
| Investment Research Department (`research`) | Stage 1 | **Open** | Tobias Harrow | Research requests, code review notes; the Screener terminal is installed here |
| Executive Boardroom (`boardroom`) | Stage 1 | **Open** | Eleanor Vale | Stage sign-offs, rank reviews, boss briefs |
| Financial Markets Room (`markets`) | Stage 1 | Sealed: being fitted out | | Market data wall; C1 and C7 work |
| Data Engineering Department (`data_eng`) | Stage 1 | Sealed: being fitted out | | Pipelines and SQL; A5 work |
| Portfolio Management Department (`portfolio`) | Stage 2 | Sealed | Naledi Dube | Portfolio theory and optimisation |
| Risk Management Department (`risk`) | Stage 2 | Sealed | Ingrid Solberg | Risk measurement and stress testing |
| AI Research Laboratory (`ai_lab`) | Stage 5 | Sealed | Mira Castellanos | LLM, RAG and agent work |
| Client Advisory Department (`client`) | Stage 5 | Sealed | Camille Laurent | Client reporting and commentary |
| Cloud Infrastructure Centre (`cloud`) | Stage 6 | Sealed | Yusuf Okonkwo | AWS and deployment |

**Sealed rooms** are visible but dark: furniture under dust sheets, no lamps, a closed door. Each door carries a brass plaque that states exactly what opens it, so the floor doubles as a map of what is to come.

- Later-stage rooms: *"Risk Management. Opens at Stage 2: Quantitative research."*
- Stage 1 rooms whose content has not shipped: *"Financial Markets Room. Being fitted out. Opens when Financial Markets work begins."*

When a room opens, its lamps come on, the dust sheets are gone and its colleague is at their desk. The Quant Corner's own plaque is replaced with "Quantitative Research Laboratory" when the firm completes Stage 1.

## 4. An office that grows

Every lesson and boss installs a **capability**: something the firm can now do, represented by an object that appears in the world and stays there. Capabilities are the game's primary reward and its visible record of progress. Colleagues refer to them and later tickets depend on them.

| Trigger | Capability | Object that appears | Where |
|---|---|---|---|
| A1.1 mastered | Return and compounding calculations | A second monitor on your desk | Quant Corner |
| A1.2 mastered | Clean report formatting | A report printer with a tray of client pages | Quant Corner |
| A1.3 mastered | The holdings book as data | A holdings ledger cabinet | Quant Corner |
| A1.4 mastered | Screening rules | A rules board on the wall | Quant Corner |
| A1.5 mastered | Reusable analytics functions | An analytics shelf of labelled binders | Quant Corner |
| Boss A1.B1 passed | Screener v0 | The Screener terminal, lit, with analysts using it | Investment Research |

From Milestone 2 onward the pattern continues at larger scale (a database rack in Data Engineering, a ticker wall in the Markets Room, a risk dashboard screen in Risk), and stage sign-offs change the building itself: sealed rooms open, the Quant Corner is knocked through into a laboratory, new hires arrive.

The Firm panel lists capabilities by stage against the stage builds in `meta.yaml`, so the player can always see what the firm can do now and what it still cannot.

## 5. Cast

Colleagues are the delivery mechanism for work. Each has a consistent voice and a consistent kind of request.

| Colleague | Role | What they bring you | Voice |
|---|---|---|---|
| Eleanor Vale | Managing Partner and CIO; founder | Stage sign-offs, rank reviews, boss briefs framed as firm decisions | Sceptical but curious. Asks what a number means for a client before she asks how it was computed. |
| Tobias Harrow | Head of Research | Research and analysis requests; **code review notes** on every submission | Exacting, fair. Praises sparingly and specifically. |
| Dev Raman | Operations and data analyst; your desk neighbour | First tickets; operational clean-up; **favours** (review drills) | Friendly, harried, honest about how fragile the spreadsheets are. |
| Naledi Dube | Portfolio Manager (from Stage 2) | Portfolio construction and rebalancing problems | Practical; cares about turnover, costs and what she can actually trade. |
| Ingrid Solberg | Head of Risk (from Stage 2) | Risk measurement, stress tests, model challenge | Dry; assumes your model is wrong until shown otherwise. |
| Camille Laurent | Head of Client Advisory (from Stage 5; cameo requests earlier) | Client reporting, commentary, anything a client will read | Warm, precise about wording and presentation. |
| Mira Castellanos | AI Research Lead (Stage 5 hire) | LLM, RAG and agent builds | Enthusiastic, rigorous about evaluation. |
| Yusuf Okonkwo | Cloud Infrastructure Contractor (Stage 6) | Deployment, pipelines, security reviews | Calm; thinks in failure modes and cost. |

Dialogue is short (three to six lines per handover), skippable, and always ends with something to do.

## 6. Tickets and the work queue

A **ticket** is how a lesson, boss or project enters the game.

1. A colleague with work shows a brass marker above their head.
2. The player talks to them. The conversation states the problem in business terms.
3. A ticket is handed over and lands in the **work queue** at the player's terminal.

A ticket card shows: who it is from, a subject line, the business reason in one or two sentences, the stage stepper with progress, and a status (New, In progress, Delivered, Mastered). The queue has three sections: open tickets, favours due (review drills), and the archive.

Tickets must be collected in person the first time. After that the workstation can be opened from anywhere with Tab or T, so walking is for receiving work and seeing results, not a tax on doing it.

## 7. The workstation

The workstation is a full-screen environment themed to the lesson's track (see the [design system](08-design-system.md)).

| Region | Contents |
|---|---|
| Left: brief | Stage stepper (Understand, Explore, Implement, Apply, Master), the brief for the current stage, acceptance criteria |
| Centre: editor | Monaco, Python, autosaved drafts, Run and Submit |
| Right or bottom: results | Tabs for Console, Checks, Variables, Plots and Hints |

**Stages.** Every lesson has all five, in order.

| Stage | Player activity | Completes when |
|---|---|---|
| Understand | Read an explanation built around a firm example; formulas are shown, each term explained | All concept checks (predict-the-output, multiple choice, numeric) are answered correctly |
| Explore | Run and modify code in a playground, or drive a widget | The listed experiments are detected as done |
| Implement | Guided coding challenge | All required checks pass |
| Apply | A colleague's realistic request with less guidance | All required checks pass |
| Master | Independent assessment | Hidden and visible checks pass, then interpretation questions are answered |

**Results tabs.**

- **Console:** stdout and stderr exactly as Python produced them, with the error tutor's explanation beneath any exception.
- **Checks:** one row per check with its category; hidden checks appear as rows without inputs.
- **Variables:** name, type, shape and a truncated value for every variable left in the namespace; dataframes open as tables.
- **Plots:** every matplotlib figure the code produced.
- **Hints:** the five-level ladder and, when eligible, the solution reveal.

Delivered tickets remain in the archive with the player's final code, the reference solution (once passed) and the check results, and can be reopened at any time.

## 8. Challenge types

| Type | What it asks | Example from the firm |
|---|---|---|
| Programming puzzle | A small, focused Python problem | Three custodians write tickers three ways. Normalise them into one format. |
| Data challenge | Manipulate a financial dataset | Reconcile the holdings book against the custodian's export and name the positions that disagree. |
| Mathematical challenge | Implement a formula from first principles | Compute annualised volatility and the Sharpe ratio and match the reference to nine decimal places. |
| Research challenge | Investigate a company or phenomenon and interpret it | Tobias: do the cheapest fifth of our universe by price-to-earnings out-earn the dearest fifth? Show the evidence and its weaknesses. |
| ML challenge | Develop, train and evaluate a model | Flag likely dividend cutters. Validate on a time-ordered split and beat a naive baseline out of sample. |
| Architecture challenge | Design a system | Design the nightly ingestion pipeline: components, storage, failure handling, cost. Assessed against constraints and a rubric. |
| Debugging challenge | Find and fix deliberately broken code | Dev's month-end script reports weights that sum to 104%. There are three defects. |
| Production challenge | Turn experimental code into reliable software | Turn the screener script into a tested module with typed inputs, logging and clear failure messages. |
| Boss challenge | A multi-stage problem combining earlier concepts | Screener v0 (below). |

Types are attributes of challenges, not separate modes: they share the workstation, the executor and the assessment engine.

## 9. Boss challenges

A boss ends a block of lessons and delivers one of the firm's stage builds. It has no Understand or Explore stage: everything it needs has been taught. It is assessed under Master rules (hidden checks, hints capped at level 3, no solution reveal before passing) and pays 150 XP.

**A1.B1, Screener v0.** Eleanor wants a first cut of the research universe before Monday's investment meeting; Tobias will only use it if it handles the messy rows. The player parses raw company lines into records, treats missing values and negative earnings correctly (a price-to-earnings ratio is undefined when earnings are negative), filters on criteria, ranks, and prints a formatted report. It uses every A1.1 to A1.5 concept. Passing installs the Screener terminal in Investment Research.

## 10. Hints

| Level | Content |
|---|---|
| 1 | A conceptual nudge |
| 2 | The relevant technique, named |
| 3 | The approach, explained |
| 4 | Partial pseudocode |
| 5 | A partial implementation |

Levels are revealed one at a time and each costs 10% of the challenge's XP, to a floor of 50%. The full solution becomes available only after three failed attempts and an explicit reveal, and then pays 25%. Master challenges and bosses stop at level 3 and have no reveal before passing. Hint use is recorded separately from mastery and never blocks progress. Economics and the weak-concept consequences are in the [progression model](06-progression-model.md).

## 11. Assessment and code review

Every check belongs to a category, and results are shown by category so the player sees what kind of thing went wrong.

| Category | Asks |
|---|---|
| Correctness | Does it produce the right answer on representative cases? |
| Edge | Does it survive empty inputs, zeros, negatives, missing values? |
| Numerical | Is it accurate to tolerance, and stable? |
| Efficiency | Does it finish within budget on realistic sizes? (Used where the lesson teaches it.) |
| Quality | Is the code readable and safe to maintain? |
| Understanding | Can the player interpret the result? (Interpretation questions after Master.) |

**Visible checks** state the call that was made, what was expected and what came back. **Hidden checks** never reveal their inputs; a failure returns concept-level feedback ("your function is right for gains but not when the starting value exceeds the ending value; revisit how a return is signed").

**Code review notes from Tobias.** After each submission, static analysis of the player's code is delivered in Tobias's voice: unclear names, missing docstrings, mutable default arguments, bare `except`, unused imports. Notes are advisory at tier 1 and count toward the result from tier 2. They are specific, name the line, and say why it matters to whoever maintains the code next.

**Interpretation questions** follow a passed Master: what the number means for the client, what would change it, what it does not tell you. From tier 4, written explanations are added (see the [roadmap](09-roadmap.md) for how they are assessed).

## 12. Failure as teaching

Failure never costs progress. It is where most of the learning happens, so it is designed.

**The error tutor.** When code raises an exception, the raw traceback is shown unaltered, followed by three short parts:

| Part | Example for `TypeError: unsupported operand type(s) for /: 'str' and 'int'` |
|---|---|
| What happened | Line 4 tried to divide a piece of text by a number. |
| The idea behind it | Values read from text are strings until you convert them. `"105.20"` looks like a number but Python treats it as characters. |
| Where to look | Which variable on line 4 came from the raw input? What type is it? |

The tutor covers the exceptions a learner meets in each module (in A1: `NameError`, `TypeError`, `ValueError`, `KeyError`, `IndexError`, `ZeroDivisionError`, `SyntaxError`, `IndentationError`, and timeouts from infinite loops). It never supplies the fix.

**Failed checks** identify the underlying concept, which feeds the weak-concept detector. **Repeated failure** on the same concept schedules a revision drill rather than lowering the bar.

## 13. Favours: review drills

Mastered concepts come back. When a review is due, Dev (or another colleague) has a quick favour to ask: a three to five minute drill on an earlier concept in a new context. Favours appear as a marker over the colleague and in the work queue. Passing lengthens the interval; failing shortens it to a day and flags the concept as weak. Scheduling rules are in the [progression model](06-progression-model.md).

## 14. Revisiting and upgrading

Nothing the player builds is thrown away. Systems have versions, and new capabilities create **upgrade tickets** that reopen old work.

| Version | Unlocked by | What changes |
|---|---|---|
| Screener v0 | A1.B1 | Pure Python over raw lines |
| Screener v1 | A3 | Rewritten on pandas over the full universe |
| Screener v2 | A5 | Reads from the firm's database with SQL |
| Equity screening engine | CAP01 | A specified, tested engine with hidden acceptance criteria |
| Factor-aware screening | C8 | Screens become researched signals with honest evaluation |
| AI-assisted screening | E6 | Natural-language screens as research support |
| Deployed screening service | Track F | Scheduled, monitored, access-controlled |

The upgrade ticket opens the player's own earlier code, so they see how they used to write and why the new tool is better. The Screener terminal in Research changes appearance with each version.

## 15. Controls

| Action | Key |
|---|---|
| Move | W A S D or arrow keys |
| Interact (talk, use terminal, read plaque) | E |
| Open or close the workstation | Tab or T |
| Skill tree | K |
| Menu (save, load, settings, export) | Esc |
| Run code | Ctrl or Cmd + Enter (in the editor) |

World keys are inactive while the editor has focus, so typing never moves the character. Esc closes the topmost overlay first.

## 16. Save and load

- **Profiles.** Each save is a named profile, chosen on the title screen (Continue, New game, Load).
- **Autosave.** Progress is written on every graded event; code drafts are saved as the player types (debounced); world position is saved on room changes and on exit. There is no manual save to forget.
- **Export and import.** A profile can be exported to a single JSON file and imported on another machine or after a reinstall.
- **Continuity.** Saves survive content updates: progress is keyed by stable content ids, and each milestone tests that the previous milestone's save loads intact.

## 17. Why this is a game and not a course

- **A place with people in it.** Work has an origin and a destination. The player returns to the person who asked.
- **Consequences that persist.** What you build is installed in the world and changes what colleagues ask next.
- **Capability as reward.** As in the best programming games, the prize for solving a problem is the power to solve a larger one.
- **Gates you can see.** Dark rooms with plaques tell you what exists and what it costs.
- **Bosses.** Each block ends in something larger than its parts, with a named deliverable.
- **No lost progress and no timers.** Difficulty comes from the problems, never from punishment.
- **A voice.** Review notes, favours and sign-offs come from characters, not from a system.

## 18. Anti-patterns we refuse

| Anti-pattern | Why we refuse it | What we do instead |
|---|---|---|
| Quiz dashboards | Recognition is not skill | Code that runs, checked automatically; questions only for prediction and interpretation |
| XP-gated content | Rewards time spent, not competence | Mastery gates on modules, stages and ranks |
| Arbitrary exercises | No reason to care, no transfer | Every challenge is a colleague's request with a consequence |
| Simulated code execution | Teaches a toy language | Real CPython with real libraries |
| Solutions one click away | Removes the struggle that produces learning | Five-level hints; reveal only after three failed attempts |
| Tests the player can read in full | Encourages fitting the tests | Hidden checks with concept-level feedback |
| Backtests presented as proof | Teaches the industry's most expensive mistake | Out-of-sample evaluation, costs, and stated limits in every model lesson |
| Streaks, daily-login bonuses, loot | Engagement mechanics that compete with learning | Favours appear because recall is due, not because a calendar says so |
| A lesson list as the main screen | Turns the game into a course catalogue | The office is the entry point; the skill tree is a map |
