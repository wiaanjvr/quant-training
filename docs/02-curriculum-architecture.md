# Curriculum Architecture

This document explains how the QUANTUM curriculum is put together and why. It does not list every
lesson: the lesson-by-lesson map and the dependency graph are generated from the data in
`content/curriculum/` (`track_A.yaml` to `track_F.yaml`, `projects.yaml`, `meta.yaml`), which is the
single source of truth.

At the time of writing the curriculum data holds 38 modules, 344 lessons, 39 module bosses, 23 firm-build
projects and 12 capstones. Those lessons introduce 1,062 named concepts and contain about 2,700 deliberate
revisit links between them. All 537 topic bullets in the specification for Tracks A to F are mapped to at
least one lesson.

## 1. Who this is for, and where it takes them

**Starting point.** The learner can write basic Python, has limited knowledge of quantitative finance and
has had some exposure to machine learning. They have probably used pandas without being sure why a join
doubled their rows, and have trained a model without being sure whether the score meant anything.

**Target.** By the end the learner can independently design, develop, deploy and maintain quantitative
investment and AI systems for a private wealth firm: take a business problem stated by an investment
committee, choose a method, build a point-in-time dataset, implement and validate the analysis, turn it
into tested and deployed software, and defend the methodological and architectural decisions to a sceptical
audience.

**What the curriculum does not claim.** Completing the game does not make anyone an expert. Expertise comes
from years of real data, real mistakes and real accountability. What the curriculum provides is demonstrable
technical competence built through extensive practice: several hundred graded challenges, every one of which
requires working code and an interpretation of its result. It also does not teach anyone to predict markets.
It teaches how little is predictable and how to tell the difference between evidence and a flattering
backtest.

## 2. The unit of learning: five stages, every lesson

Every lesson has the same five stages. The structure exists because each stage does a different job and
skipping any of them produces a recognisable kind of shallow learning.

| Stage | What the learner does | Why it is there |
|---|---|---|
| Understand | Reads a focused explanation with worked examples and formulas, then answers predict-the-output and concept checks | Explanation alone creates the feeling of understanding. Predicting an output before running it exposes the gap. |
| Explore | Manipulates an interactive demonstration or a playground with experiments that are detected automatically | Builds intuition for how the idea behaves when inputs change, before any pressure to produce a correct answer. |
| Implement | Writes the idea in Python under guidance, against visible checks | Turns recognition into production. Every major mathematical idea is implemented, never only stated. |
| Apply | Solves a realistic request from a colleague with less guidance | Transfers the idea to a messy investment problem where choosing the tool is part of the task. |
| Master | Passes an independent assessment with hidden checks, hints capped at level three and no solution reveal, then answers interpretation questions | Supplies the evidence that unlocks later content. Passing requires both working code and a correct reading of what the result means. |

A lesson's `context` field states the concrete problem at Vale & Harrow that makes the lesson necessary. No
lesson exists as an exercise for its own sake. Each module ends with a **boss**, a multi-stage problem that
introduces nothing new and interleaves most of what the module taught. Modules that produce one of the firm's
named systems also contain a **project** lesson that builds it.

## 3. The independence ladder

The amount the brief tells the learner falls steadily as tiers rise. This is the main way difficulty
increases: later challenges are harder mostly because less is given, and only partly because the material
is more advanced.

| Rung | Tier and rank | What the brief gives | Example brief |
|---|---|---|---|
| `guided` | 1 Apprentice | The exact task and the function signature | "Use pandas to calculate the average monthly return of these five companies." |
| `scaffolded` | 2 Junior Analyst | The task and the interface; the method is the learner's | "Write `rank_within_sector(fundamentals)` so that every company is ranked against its sector peers on each date. Decide how to treat missing and negative values and justify it in the docstring." |
| `specified` | 3 Quantitative Analyst | A business problem and an acceptance specification | "Analyse the relationship between company valuation multiples and subsequent stock returns. Identify statistically significant relationships." |
| `open` | 4 Senior Quantitative Engineer | A business problem only; the learner designs the methodology and writes the report | "The investment committee wants a factor-based stock selection model. Design the methodology, acquire and process the data, engineer features, implement the model, validate it without look-ahead bias and produce an investment research report." |
| `defended` | 5 Principal Quantitative Architect | A mandate; the learner designs, builds, deploys and then defends the decisions | "Design and deploy a production-grade quantitative research platform that integrates financial data, fundamental analysis, ML-based signals, portfolio optimisation and an AI research assistant. Defend your architectural and methodological decisions." |

Each module declares one rung, matching its tier. The four example briefs supplied with the specification
sit on the first, third, fourth and fifth rungs; the open example is implemented literally as project
`C8.P1` and capstone `CAP03`, and the defended example is capstone `CAP12`. Within a lesson the same ladder
is climbed in miniature: Implement is the most guided stage and Master the least.

Assessment changes along the ladder as well. On the lower rungs the hidden checks test correctness, edge
cases and numerical accuracy. On the `open` and `defended` rungs the hidden criteria also cover whether the
methodology avoided the standard traps (survivorship, look-ahead, multiple testing, leakage), whether the
written report states its limitations, and whether the learner can explain why the approach works.

## 4. Interleaving and spaced repetition by design

Forgetting is the default outcome of a linear curriculum. Two mechanisms work against it.

**The `revisits` mechanism.** Every lesson lists the concepts it introduces (each concept is introduced
exactly once in the whole curriculum) and the earlier concepts it deliberately re-tests in a new context.
A portfolio optimisation lesson, for example, introduces the mean-variance formulation and revisits the
covariance matrix, quadratic forms, Lagrange multipliers, constrained solvers, vectorisation and unit
testing. Challenge authors must exercise each revisited concept in the lesson's checks, so the list is a
contract and not a tag cloud.

One rule keeps this fair: a lesson may only revisit a concept introduced earlier in the same module or in a
module that is a transitive prerequisite. The learner is never tested on something the dependency graph
has not guaranteed they were taught. The curriculum validator enforces this for every one of the revisit
links.

**Review drills.** When a concept is mastered it enters a spaced-repetition queue with intervals of 1, 3,
7, 16, 35 and 75 days. Reviews are short drills delivered in the fiction as favours for colleagues, usually
Dev. Failing one resets the interval and flags the concept as weak; weak concepts are scheduled sooner and
are preferred when a later lesson has a choice of which revisited concept to stress.

The two mechanisms cover different timescales. Revisits guarantee that an idea reappears in harder
material weeks or months later, embedded in a larger problem. Drills keep recall alive in between and
adapt to the individual. Bosses and capstones are the heaviest interleaving of all: a boss draws on 11 to
23 concepts from its own module and its prerequisites, and a capstone on several modules across tracks.

## 5. The recommended path through the seven firm stages

Stages are the firm's story and the recommended order. The hard gates are the module prerequisites and the
rank gates in `meta.yaml`; within those, the learner may move at their own speed and in their own order.

| Stage | Modules, in recommended order | Why they interleave this way |
|---|---|---|
| 1 Establishing the foundation | A1, then C1 alongside A3, then C2, A5, C3. Capstones CAP01, CAP02 | A1 teaches Python through returns, holdings and screening. C1 needs only A1, so market knowledge is practised in plain Python while NumPy and pandas are being learned in A3. A3 unlocks statement analysis in C2. A5 supplies the point-in-time database that the screening capstone needs. C3 closes the stage with valuation. |
| 2 Quantitative research | A2 and the first A4 lessons run in the background. B3 then B4 form the statistical spine, with B1 and B2 beside them. Then C4, then C6 and C8. Capstone CAP03 | Probability must precede statistics. Linear algebra and statistics together unlock portfolio theory. Risk and quantitative research both build on C4. C8 also needs A5, because a research dataset is a point-in-time database problem before it is a statistics problem. B2 is taught here, while the mathematics is fresh, although its main customers arrive later. |
| 3 Machine learning | D1, D2, then D3 and D4 in parallel, then D5 and D6, then D9. Capstones CAP06, CAP07 | Leakage and validation come first, in D1, so every later model is built inside that discipline. D9 requires C8: machine learning is applied to investment problems only after the learner has been taught how backtests lie. |
| 4 Portfolio intelligence | B5, C5, C7. Capstones CAP04, CAP05 | Optimisation needs C4 and B2. Fixed income and options need calculus and probability. B5 provides the tail and dependence modelling that the risk engine capstone requires. The graph allows this stage to be interleaved with Stage 3. |
| 5 AI research | D7 and D8 for depth, E1, E2, E3, E4, E6. Capstones CAP08, CAP09 | E1 needs only D1, so the AI track does not wait for deep learning. E2 needs A2 for typing and Pydantic. E4 requires all of A4, because agents are software systems first. E6 requires C3, so AI applications are built by someone who can check the financial content. |
| 6 Production infrastructure | F1, F2, then F3, F4 and F5; E5. Capstones CAP10, CAP11 | Cloud fundamentals precede services, and services precede data, deployment and security. E5 needs F1 because production AI is a cloud architecture problem. |
| 7 Investment technology platform | Capstone CAP12 | Integrates the earlier systems into one platform and requires its defence. |

Content ships by development milestone, which is not the same as the recommended order: A1, A2, A3 and A5
ship in Milestone 2, mathematics and C1 to C3 in Milestone 3, and so on. The first three A4 lessons carry
Milestone 2 and the next three Milestone 3, so engineering habits are available early.

## 6. The six tracks

**Track A, Python and Software Engineering** (A1 to A5). *Purpose:* make the learner a dependable
engineer, not a notebook author. *Sequence:* foundations, the data-science stack, then in parallel
advanced language features, SQL and data engineering, and software engineering. *Competence at the end:*
given experimental analysis code, the learner can turn it into a typed, tested, logged, reviewed and
documented service backed by a point-in-time database, with an API and an automated delivery pipeline.

**Track B, Mathematics and Statistics** (B1 to B5). *Purpose:* the mathematics a capable quantitative
analyst actually uses, always derived, explained and then implemented. *Sequence:* linear algebra, calculus
and probability side by side, then statistics, then advanced methods. *Competence:* the learner can express
portfolio risk in matrix form and repair a broken covariance matrix, compute and check sensitivities, solve
a constrained optimisation and interpret its multipliers, attach honest uncertainty to an estimate, correct
for multiple testing, and build a defensible tail model.

**Track C, Financial Markets and Quantitative Finance** (C1 to C8). *Purpose:* finance as practised in
private wealth: multi-asset, multi-currency, taxable, mandate-constrained families, and a firm whose
philosophy is fundamental. *Sequence:* markets, statements, valuation; then portfolio theory, risk and
quantitative research; then optimisation, fixed income and derivatives. *Competence:* the learner can
analyse and value a company with a range instead of a point, attribute a portfolio's return to market,
factors and residual, construct a portfolio under a real mandate with costs and tax, measure and stress
its risk, hedge a concentrated position, and carry an investment idea from hypothesis to an honest research
report.

**Track D, Machine Learning** (D1 to D9). *Purpose:* a complete practical ML curriculum in which
validation is never optional. *Sequence:* fundamentals, regression, classification and unsupervised
learning, time series and ensembles, then ML in investment management; deep learning and reinforcement
learning follow for depth. *Competence:* the learner can frame a problem, build a leakage-free pipeline,
validate through time, compare models with error bars, explain and monitor them, find the leak in someone
else's model, and write the memo that tells a committee what a model cannot be trusted with.

**Track E, AI Engineering** (E1 to E6). *Purpose:* the ability to build production-grade AI systems, held
to the same standard as the quantitative work. *Sequence:* how language models work, LLM engineering,
retrieval, agents, then production operation and private-wealth applications. *Competence:* the learner
can build an evaluated, cost-controlled LLM function, a retrieval platform with access control and
enforced citations, and an agent with typed tools, guardrails and approval gates in both PydanticAI and
AWS Strands, and can take the result through a production readiness review. E4 teaches both frameworks
and when each fits: PydanticAI where typed contracts, dependency injection and testability with fake
models matter most; Strands where a model-driven loop and close integration with AWS services matter most;
and no framework where a fixed workflow does the job.

**Track F, AWS and Cloud Engineering** (F1 to F5). *Purpose:* production cloud engineering taught through
architectural problems the firm actually has. No lesson asks for a service definition; every lesson asks
the learner to choose between services for a stated workload and to justify the choice. *Sequence:*
fundamentals, core services, then data and ML, infrastructure and deployment, and security and governance.
*Competence:* the learner can design, define in code, deploy, monitor, secure and cost a governed data and
ML platform, and assemble the evidence an auditor would ask for.

## 7. Discipline threads

Three ideas are too important to be taught once. They are introduced early and revisited on purpose across
tracks.

**Validation: leakage, look-ahead bias and overfitting.** The thread starts long before machine learning.
Forward-filling a suspended share's price (A3) is the first encounter with information from the future.
Point-in-time records are modelled in the database (A5) and in fundamentals (C2). Multiple testing arrives
in statistics (B4). Quantitative research (C8) makes survivorship bias, look-ahead bias, data snooping and
backtest overfitting explicit, and ends with a boss in which the learner audits a backtest that is too good
to be true. In Track D the validation concepts are revisited more than eighty times: D1 teaches target,
preprocessing and temporal leakage before any model; D5 teaches purging and embargo; D9 teaches the low
signal-to-noise ratio of returns and the haircut owed for everything that was tried. The thread ends in the
cloud, where the feature store must be point-in-time correct (F3) and a pipeline must refuse to promote a
model that does not beat its baseline (CAP10).

**Testing and production engineering.** Notebooks are where analysis starts and never where it finishes.
Because the module graph does not make Software Engineering (A4) a prerequisite of the mathematics,
finance and ML modules, the habits are seeded earlier, in A3, which is a prerequisite of nearly everything
quantitative: assertions on data, unit tests for numerical code, systematic debugging and reproducible
analysis. Those four concepts are then revisited throughout Tracks B, C and D (about ninety links), so that
a covariance repair, a bond pricer and a boosted classifier all arrive with tests. A4 formalises the
practice (pytest, git, logging, review, architecture, CI/CD), and Tracks E and F depend on it directly.
Production challenges, which turn experimental code into reliable software, appear in every tier from 2
upward.

**Investment honesty.** The curriculum repeatedly teaches the limits of its own tools: base rates of
forecast error (C2), false precision in valuation (C3), estimation error in optimised portfolios (C4, C5),
the limits to arbitrage and the hindsight problem with regimes (C8), what is realistically predictable
(D9), when classical optimisation beats reinforcement learning (D8), and the rule that AI output is research
support and never advice or execution authority (E1, E4, E6). Several bosses are designed so that the
correct deliverable is a recommendation not to deploy. Historical or backtested performance is never
accepted as proof of future profitability, in any challenge or capstone.

## 8. How mastery is evidenced

Progress is unlocked by evidence, never by accumulated XP.

- A **concept** moves through `new`, `introduced`, `practised` and `mastered`. It becomes mastered when a
  Master challenge that tests it is passed without a solution reveal. A `weak` flag is raised by a failed
  review, repeated failed submissions or heavy hint use, and cleared by passing a drill.
- A **lesson** is mastered when its Master challenge is passed without a revealed solution and its
  interpretation questions are answered correctly.
- A **module** is mastered when every lesson and the module boss are mastered. Module mastery is what
  satisfies another module's `requires`.
- A **rank** is earned when the modules and capstones in its gate are complete.
- Hint use is recorded separately from mastery. It reduces XP and feeds the weak-concept signal, but it
  never blocks progress.

Checks are categorised as correctness, edge cases, numerical accuracy, efficiency and code quality, with
understanding assessed through interpretation questions. Hidden checks never reveal their inputs; they
return feedback at the level of the concept that failed.

## 9. Capstones

The twelve capstones in `projects.yaml` are stated as business problems with realistic constraints and
hidden assessment criteria, and none prescribes a method. Each lists `improves_with`, the later modules that
let the learner return and upgrade the system: the screening engine gains valuation inputs, research
signals, classifiers and a natural-language front end over time. The final capstone integrates the earlier
eleven into one platform.

Capstone prerequisites are kept consistent with the rank gates, so that no capstone needed for a promotion
depends on a module gated behind a later rank. For that reason CAP02 requires A3 instead of A2, CAP08
requires E2, E3 and C3, and CAP09 requires E3 and A4.

## 10. Extending the curriculum

Adding a lesson means adding an entry to a track file and a folder under `content/lessons/`. The rules an
author must keep are few: give the lesson a real firm context; introduce each concept once; revisit only
what the dependency graph guarantees; map any specification topic the lesson covers by its exact name; and
make sure the Master challenge can only be passed by someone who can both implement the idea and say what
the result means.
