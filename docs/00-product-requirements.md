# QUANTUM: Product Requirements

**Working title:** QUANTUM: The Quantitative Investment Lab
**Status:** baseline for Milestone 1
**Read with:** [Game design](01-game-design.md) · [Curriculum architecture](02-curriculum-architecture.md) · [Curriculum map](03-curriculum-map.md) · [Technical architecture](04-technical-architecture.md) · [Progression model](06-progression-model.md) · [Design system](08-design-system.md) · [Roadmap](09-roadmap.md) · [First playable](10-first-playable.md)

## 1. Vision

QUANTUM is a single-player game in which the player joins Vale & Harrow Private Wealth as its first Quantitative Technology Specialist and builds the firm's entire quantitative, machine learning, AI and cloud capability by writing real Python that really runs.

Two products ship together, and the first one matters more:

1. **A curriculum.** 38 modules in six tracks (Python and software engineering, mathematics and statistics, quantitative finance, machine learning, AI engineering, AWS). Every lesson has five stages and three graded coding challenges. It is authored, tested and versioned as content, separately from the application.
2. **A game.** A walkable office, colleagues with real problems, a workstation, and a firm that visibly grows. Its job is to make several hundred hours of deliberate practice something the player wants to come back to.

Finishing the game does not certify expertise. It produces demonstrable competence: a body of assessed, independently produced work that grows from a ten-line function to a deployed platform.

## 2. Target learner

| | Where they start | Where they should finish |
|---|---|---|
| Python | Can write a loop and a function with some effort | Designs, tests, packages and reviews production Python |
| Quantitative finance | Limited; knows what a share and a bond are | Builds factor research, optimisers and risk engines, and can explain their limits |
| Machine learning | Some exposure; has fitted a model from a tutorial | Validates models without leakage or look-ahead; knows when not to trust one |
| AI engineering | Has used a chat model | Builds evaluated RAG and agentic systems with guardrails and observability |
| Cloud | Little or none | Deploys and governs data and ML pipelines on AWS |
| Working context | Private wealth investment management | Same; every scenario is drawn from it |

Sessions are assumed to be 30 to 90 minutes, several times a week, over many months. The learner works alone on their own machine.

## 3. Product principles

In priority order. When two conflict, the earlier one wins.

1. **Depth before polish, polish before feature count.** A milestone with fewer, deeper lessons is a success. A milestone with many shallow ones is a failure.
2. **Every task has a reason inside the firm.** If nobody at Vale & Harrow would ask for it, it is not a challenge.
3. **Evidence unlocks content.** Mastery gates, never XP.
4. **Support is withdrawn as the player grows.** Briefs move from guided to defended (the independence ladder in the [progression model](06-progression-model.md)).
5. **Honesty about markets and models.** Historical fit is never presented as proof of future profit. AI output is research support only.
6. **Content is data.** A new lesson is new files under `content/`, never a code change.

## 4. Requirements

### 4.1 Non-negotiables

Each requirement is written so that it can fail a test.

| # | Requirement | How it is verified |
|---|---|---|
| R1 | Teaches skills, not terminology | Content validation rejects any lesson lacking Implement, Apply and Master coding challenges. No stage can be completed by reading alone: Understand ends in predict-the-output checks, Explore in detected experiments. |
| R2 | Python code executes | Player code runs in CPython 3.12 inside the sandbox. Executor tests assert real stdout, exceptions, variable snapshots and figures. Nothing is simulated or pattern-matched. |
| R3 | Meaningful automated assessment | Every challenge has checks in at least two assessment categories; every Master has hidden checks. `backend/tests/test_content.py` proves each reference solution passes and each starter fails. |
| R4 | Realistic financial scenarios | Each challenge names who is asking and why. Magnitudes, units, currencies and conventions (basis points, day counts, annualisation) are reviewed against the lesson checklist. Synthetic data ships with documented statistical properties. |
| R5 | Correct mathematics | Every formula in an `understand.md` is implemented by a reference solution and checked numerically against an independent computation (closed form, hand-worked example or library routine) to a stated tolerance. |
| R6 | Proper ML validation | ML challenges fail on shuffled splits of time-ordered data, on preprocessing fitted before the split, and on results reported without a naive baseline. |
| R7 | Avoiding leakage, look-ahead bias and overfitting | Dedicated lessons in C8 and D1, then recurring traps: datasets seeded with look-ahead columns, debugging challenges built around biased backtests, and hidden checks that re-evaluate on unseen periods. |
| R8 | Production engineering, not notebooks | The Production challenge type exists from Stage 1. Capstones are assessed on tests, logging, packaging and failure handling as well as results. |
| R9 | Quantitative ML and modern AI engineering | Tracks D (D1 to D9) and E (E1 to E6) are both complete, each with capstones. |
| R10 | Progress is preserved | Everything (progress, attempts, drafts, world position) persists in SQLite. Each milestone runs a save-compatibility test: a save from the previous milestone loads intact. Export and import round-trip without loss. |
| R11 | Feels like a real game | The first-playable acceptance checklist in [10-first-playable.md](10-first-playable.md) passes: walkable world, colleagues, tickets, visible firm growth. No path through the game consists only of lists and forms. |
| R12 | Challenging but fair | Content validation fails if a challenge is tagged with a concept that no earlier or current lesson introduces. Master challenges include hidden checks and cap hints at level 3. |
| R13 | Modular and expandable | Adding a lesson, challenge, drill, project or dataset requires only files under `content/`. The loader validates them at start-up and in CI. |
| R14 | Important concepts are revisited | Lessons declare `revisits`; the validator reports concepts that are never revisited; mastered concepts enter spaced repetition. |
| R15 | Capstones combine disciplines | Each capstone in `projects.yaml` draws on at least two tracks, directly or through prerequisites, and has hidden assessment criteria. |

### 4.2 Functional scope by area

| Area | Requirement summary | Detail |
|---|---|---|
| World | One persistent office floor, ten locations, colleagues who hand over work, objects that appear as capabilities are built | [Game design](01-game-design.md) |
| Workstation | Five-stage lesson view, editor, console, checks, variables, tables, plots, hints | [Game design](01-game-design.md) |
| Execution | Sandboxed real Python, controlled libraries, time and memory limits, no network, a workspace per run | [Python execution](07-python-execution.md) |
| Assessment | Correctness, edge cases, numerical accuracy, efficiency, code quality, understanding; hidden checks; educational error explanations | [Game design](01-game-design.md), [Technical architecture](04-technical-architecture.md) |
| Progression | Concept mastery, lesson, module, stage and rank gates, hints, spaced repetition | [Progression model](06-progression-model.md) |
| Curriculum management | Skill tree with dependencies; completed, mastered and weak concepts; hint use; time spent; assessment scores | [Curriculum architecture](02-curriculum-architecture.md) |
| Data | Versioned datasets, synthetic generators with realistic properties, selectable market environments | [Roadmap](09-roadmap.md) |
| Persistence | Profiles, autosave, export and import | [Database schema](05-database-schema.md) |

## 5. Risks

| # | Risk | Why it is likely | Countermeasures we adopt |
|---|---|---|---|
| 1 | **Educational shallowness behind a polished game.** | Game features are visible and quick to demonstrate; depth is slow to author and easy to skip. | (a) The lesson anatomy is enforced by the loader: five stages, three graded challenges, hints, interpretation questions, or the content does not load. (b) Content has its own test suite; a milestone cannot exit with failing content tests. (c) Mastery gates mean a thin lesson is felt immediately as a broken progression rather than hidden behind XP. (d) Hidden checks and interpretation questions test understanding, not template completion. (e) Milestone exit criteria in the [roadmap](09-roadmap.md) are stated in content terms first. (f) No engine feature ships in a milestone without content that exercises it. (g) Every lesson passes the review checklist in the [curriculum architecture](02-curriculum-architecture.md) before it counts. |
| 2 | Content volume outruns quality | The full curriculum is several hundred graded challenges. | Ship one module at a time, playable end to end. Lesson counts are targets, the checklist is the bar. |
| 3 | Incorrect mathematics or finance | One wrong formula teaches a wrong habit. | R5 numerical cross-checks; conventions stated explicitly in each lesson; reference solutions are code-reviewed like application code. |
| 4 | Overstating predictive power | Backtests look convincing. | Every model lesson ends with what the result does not show; out-of-sample and cost-aware evaluation are assessed; canon forbids presenting historical performance as proof. |
| 5 | Unsafe or irreproducible code execution | The player runs arbitrary Python locally. | Sandbox with denied network, write access limited to the run workspace, CPU, memory and wall-clock limits; an `Executor` interface so a Docker executor can replace the subprocess sandbox. |
| 6 | Difficulty spikes cause drop-off | The curriculum is long and cumulative. | Concepts are never tested before they are introduced (R12); five-level hints; error tutor; weak-concept detection feeds revision drills; placement checks let faster learners move on. |
| 7 | Engine scope creep | The specification invites dozens of systems. | The roadmap ties each engine feature to the first module that needs it. |
| 8 | Lost or corrupted saves | Months of progress live in one file. | Autosave on every graded event, export and import, save-compatibility test at every milestone, schema migrations. |

## 6. Success measures

Measures are evidence of competence, not engagement. XP, hours played and lessons opened are not success measures.

| Measure | Target | Source |
|---|---|---|
| Unassisted Master pass | A lesson counts only when its Master is passed with no solution reveal and its interpretation questions are correct | Progress records |
| Retention | At least 80% of review drills passed at intervals of 16 days or longer | Review records |
| Falling hint dependence | Mean hint level per challenge declines within each module | Hint records |
| Independence | From tier 3, the player delivers against a business problem and acceptance specification with no method given | Brief mode of passed challenges |
| Capstone delivery | Each capstone passes hidden criteria, then is improved at least once with later capabilities | Project records |
| Rank reached | Rank gates passed (modules and capstones), as defined in `meta.yaml` | Progression engine |
| Validation discipline | Zero leakage or look-ahead failures in the last five ML or backtest submissions of a module | Check results by concept |

What each rank means in practice:

| Rank | The player can, without help |
|---|---|
| Apprentice | Write correct small Python functions for financial calculations and explain their results |
| Junior Analyst | Ingest, clean and analyse company and market data; build a screener and a company analysis tool |
| Quantitative Analyst | Carry out a statistical research study on returns and factors and report it with appropriate caveats |
| Senior Quantitative Engineer | Design a methodology, build and validate models, optimisers and AI research tools, and write the report |
| Principal Quantitative Architect | Design, deploy and operate an integrated platform and defend its architectural and methodological decisions |

## 7. Scope by milestone

Detail, exit criteria and risks are in the [roadmap](09-roadmap.md).

| Milestone | Outcome | Curriculum scope |
|---|---|---|
| 1 Playable foundation | The game is playable from title screen to the first boss | A1.1 to A1.5, A1.B1 |
| 2 Core Python | Python, data tooling and SQL | Rest of A1, A2, A3, A5 |
| 3 Mathematics and finance | Mathematical foundations and market knowledge | B1 to B4, C1 to C3 |
| 4 Quantitative finance | Portfolio theory, optimisation, risk, research | B5, C4 to C8 |
| 5 Machine learning | Full ML curriculum and laboratory | D1 to D9 |
| 6 AI engineering | LLM engineering, RAG, agents, production AI | E1 to E6 |
| 7 Cloud and production | AWS, containers, CI/CD, security | A4, F1 to F5 |
| 8 Advanced projects | Capstones and the integrated platform | CAP01 to CAP12 |

## 8. Out of scope

- Multiplayer, leaderboards, accounts or any hosted service.
- Live trading, order execution, or connection to real brokerage or client systems.
- Real client data, and any paid market-data subscription.
- Personalised investment advice. All investment output in the game is research support.
- Certification or any claim that completion makes the player an expert.
- Mobile and tablet layouts; controller support.
- Voice acting, music and sound (may be revisited after Milestone 2).

## 9. Assumptions and constraints

| Assumption | Consequence |
|---|---|
| One local player | SQLite, no authentication, profiles as save slots |
| Runs entirely on the player's machine | Backend and frontend start with one command; no cloud dependency to play |
| No paid data | Synthetic generators with realistic properties, plus public data where licensing clearly allows |
| Docker is optional | The default executor is a subprocess sandbox (macOS `sandbox-exec`, resource limits, audit hooks). A Docker executor is planned behind the same interface and is required only for the Docker lessons in F4 |
| The sandbox has no network | AI and AWS lessons run against local fixtures, emulators and a backend-mediated model gateway (Milestones 6 and 7) |
| Python 3.12, modern desktop browser | The sandbox environment is separate from the backend environment and has a controlled library set |
| Fictional firm, companies and clients | No real company is analysed in graded work; realism comes from structure and statistics, not names |
