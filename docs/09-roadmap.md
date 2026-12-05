# QUANTUM: Development Roadmap

**Read with:** [Product requirements](00-product-requirements.md) · [Curriculum map](03-curriculum-map.md) · [Technical architecture](04-technical-architecture.md) · [Python execution](07-python-execution.md) · [First playable](10-first-playable.md)

## 1. How the roadmap works

- **Content leads.** Each milestone is defined first by the modules it makes playable. Engine features are listed only because a named module needs them.
- **Vertical slices.** Work ships one module at a time, each playable end to end. A milestone is never a set of half-finished modules.
- **The bar is the lesson checklist, not the count.** A lesson counts when it has five stages, three graded challenges with checks in at least two categories, a five-level hint ladder, interpretation questions on Master, and a reference solution that passes its own checks while the starter does not.
- **Milestones are large.** Milestone 1 is one working session. Each later milestone is many sessions; the module is the unit of delivery inside it.

### Standing checks at every milestone

| Check | How |
|---|---|
| Run tests | `cd backend && uv run pytest` (engine, API, content) and `cd frontend && npm run build` |
| Validate functionality | Play the new content from ticket to mastery in the browser |
| Fix defects | No known failing check or broken stage is carried forward |
| Visual consistency | New screens reviewed against the [design system](08-design-system.md) |
| Educational quality | Every new lesson reviewed against the lesson checklist in the [curriculum architecture](02-curriculum-architecture.md); formulas cross-checked numerically |
| Saved progress intact | A save exported at the previous milestone imports and plays on |

## 2. Milestones at a glance

```mermaid
flowchart LR
    M1[M1 Playable foundation<br/>A1.1 to A1.5, A1.B1] --> M2[M2 Core Python<br/>A1, A2, A3, A5]
    M2 --> M3[M3 Mathematics and finance<br/>B1 to B4, C1 to C3]
    M3 --> M4[M4 Quantitative finance<br/>B5, C4 to C8]
    M4 --> M5[M5 Machine learning<br/>D1 to D9]
    M5 --> M6[M6 AI engineering<br/>E1 to E6]
    M6 --> M7[M7 Cloud and production<br/>A4, F1 to F5]
    M7 --> M8[M8 Advanced projects<br/>capstones, CAP12]
```

| Milestone | Modules completed | Firm stage reached in play |
|---|---|---|
| 1 | A1.1 to A1.5, A1.B1 | Stage 1 under way |
| 2 | A1, A2, A3, A5 | Stage 1 under way; Stage 2 begins |
| 3 | B1, B2, B3, B4, C1, C2, C3 | Stage 1 complete |
| 4 | B5, C4, C5, C6, C7, C8 | Stage 4 complete; Stage 2 awaits A4 |
| 5 | D1 to D9 | Stage 3 complete |
| 6 | E1 to E6 | Stage 5 content authored (see section 5) |
| 7 | A4, F1 to F5 | Stages 2, 5 and 6 complete |
| 8 | CAP01 to CAP12 | Stage 7 complete |

## 3. Milestones

### Milestone 1: Playable foundation

| | |
|---|---|
| **Goal** | A game that is already playable and already teaches: from the title screen to the first boss. |
| **Content** | A1.1 to A1.5 (five stages each, three graded coding challenges each) and boss A1.B1 Screener v0. At least six review drills. The complete curriculum graph (all 38 modules and their lessons) present as data and visible on the skill tree. A small generated company universe for the boss. |
| **Engine** | Office floor with player, Dev, Tobias and Eleanor; tickets and work queue; workstation with Monaco, Run and Submit; subprocess sandbox executor; check engine with hidden checks; error tutor; code review notes; five-level hints and reveal rule; XP; concept states and weak flags; spaced repetition with a development clock; capability objects; profiles, autosave, export and import; content loader and validator. |
| **Exit criteria** | The acceptance checklist in [10-first-playable.md](10-first-playable.md) passes in full. |
| **Verification** | Content test (every solution passes, every starter fails); executor tests for time limit, memory limit and denied network; API tests for progression and SRS; a full play-through in the browser. |
| **Main risk** | Spending the milestone on the world and shipping thin lessons. Mitigation: the exemplar lesson A1.1 is written and tested before any other content, and sets the standard. |

### Milestone 2: Core Python curriculum

| | |
|---|---|
| **Goal** | The player can ingest, clean and query real-shaped data, and write well-structured Python. |
| **Content** | A1.6 to A1.8 and boss A1.B2 (the ingestion script); A2; A3; A5. Stage builds: financial data ingestion script; Screener v1 (pandas) and v2 (SQL) as upgrade tickets. Drills for every new concept. |
| **Engine** | Dataset mounting into the run workspace (CSV, Parquet); dataframe viewer; file-based and multi-file challenges; SQL challenges against SQLite with result-set checks; debugging challenge type (ships broken code); efficiency checks (timing budgets, vectorisation); placement checks; Master resits and interleaving credit for reviews; matching matplotlib style in the sandbox; optional **DockerExecutor** (section 4); the Data Engineering room opens. |
| **Exit criteria** | A1 can be mastered, which begins Stage 2. A3 and A5 playable to mastery. The player's Screener is rebuilt twice on new tools. |
| **Verification** | Standing checks; SQL checks verified against hand-computed result sets; efficiency budgets measured on the reference solution with a safety factor of at least 5. |
| **Main risk** | pandas and SQL taught as API tours. Mitigation: every lesson is a reconciliation, clean-up or query that Dev or Tobias needs, on data with realistic defects. |

**Status (December 2026): complete.** 49 Milestone 2 items were authored: A1.6 to A1.8 and A1.B2, all of A2,
all of A3, A4.1 to A4.3 and all of A5. Together with Milestone 1, that makes 55 lessons, 165 graded
challenges and 88 drills. The Screener was rebuilt in pandas (A3.P1) and in SQL (the final part of A5.B1).

Engine work shipped:
- SQL challenges (result-set assessment, true SQLite transactions, `setup.sql`, re-runs on changed data).
- Multi-file workspaces, Plotly capture, and the data library set.
- Process-based concurrency on request, and assessment of tests the player writes.
- Fast-track placement, interleaving credit, and the Data Engineering room.

Deferred: the Docker executor (still optional) and Master resits (unnecessary, because every lesson ships a drill).

Known continuity note: A5.P1's constructed delivery week renames LDR to LFG on 2026-10-30, while `firm.db`
(and A5.B1) still show LDR on that date. Each exercise is self-consistent; align them if a player reports it.

### Milestone 3: Mathematics and finance

| | |
|---|---|
| **Goal** | The mathematical foundations of quantitative work, and enough market and company knowledge to apply them. |
| **Content** | B1, B2, B3, B4; C1, C2, C3. Stage builds: company financial analysis tool, completing Stage 1's three builds. CAP01 and any other capstone whose prerequisites are now met. |
| **Engine** | Interactive mathematical demonstrations (sampling and the Central Limit Theorem, distribution explorer, matrix transformation viewer, gradient descent stepper, discount-rate sensitivity); numerical tolerance policy in check helpers; research challenge type with structured findings; **regime-switching market simulator** and first versioned price datasets (section 6); financial statement dataset; the Markets Room opens; stage sign-off scene; Stage 1 completion. |
| **Exit criteria** | Stage 1 can be completed and signed off. Every formula taught is implemented by the player and cross-checked numerically. |
| **Verification** | Standing checks; each reference solution compared with an independent computation (closed form or library); simulated data validated against its stated properties (volatility, correlation, fat tails, regime persistence). |
| **Main risk** | Mathematics taught as formulas to transcribe. Mitigation: Explore widgets come first, and Master challenges ask for interpretation of what a number means for a client. |

**Status (December 2026): complete.** Modules B1, B2, B3, B4, C1, C2 and C3 and the capstones CAP01 and
CAP02 are authored, each lesson reviewed by an independent reviewer who re-derived every answer key and put
alternative correct solutions through the checks. A playthrough over the live API masters every authored
lesson, completes Stage 1, has Eleanor sign it off and promotes the save to Junior Analyst. Counts are in the
README and `CLAUDE.md`.

Engine work shipped:
- Capstones as playable lessons (`kind: capstone`, locked until their modules are mastered, 450 XP shared
  across parts); stage completion and the Managing Partner's sign-off scene (250 XP).
- The numerical tolerance policy (`kind=` in `expect.close`), `expect.estimate` for sampled results,
  `s.expect_reproducible` and `s.uses_global_random` for randomness, and `s.findings` for structured research
  findings (the "research challenge type", kept deliberately small: findings are a dictionary the player's code
  builds).
- Five mathematical widgets: distribution explorer, Central Limit Theorem sampler, matrix transformation
  viewer, gradient descent stepper and discount-rate sensitivity.
- `tools/check_maths.py`, which typesets every piece of authored Markdown as the client does.
- The Financial Markets Room and capability objects for every Stage 1 and B-track build.
- The sandbox moved to NumPy 2.3 (2.2 with Accelerate on recent macOS printed spurious matmul warnings).

Data shipped: `v1/finance` (statements tied exactly to the v1 fundamentals, yield curves and policy rates for
four currencies, macro series, commodities, funds and bonds) and `v1/screening` (2,000 companies of quarterly
point-in-time filings for CAP01). The market data of Milestone 2 already came from a regime-switching
simulator (`build_market.py`); this milestone drives rates, commodities and funds from its regimes rather than
building a second simulator. The environment selector over the simulator remains Milestone 4 work.

Limitations, stated rather than hidden: the statements use one industrial template for every sector (the
manifest says so for banks and insurers); gross margins and working-capital days are constant outside the
planted stories; capstone "code quality" and explanation clarity are checked for structure only, pending the
rubric grading of section 7.

### Milestone 4: Quantitative finance

| | |
|---|---|
| **Goal** | Portfolio theory, optimisation, risk and research method, with honest evaluation as a habit. |
| **Content** | B5; C4, C5, C6, C7, C8. Stage builds: return analysis, factor analysis, portfolio analytics, risk dashboard (Stage 2); optimiser, risk engine, rebalancing engine, attribution (Stage 4). Capstones whose prerequisites are met. First `specified` and `open` briefs. |
| **Engine** | Optimisation libraries in the sandbox; backtest harness; datasets seeded with look-ahead and survivorship traps; walk-forward evaluation helpers; **market environment selector** (bull, bear, high and low volatility, rate shock, liquidity crisis, regime change) so a solution can be re-run under different conditions; research report deliverable with deterministic checks (required sections present, reported figures reproduce from the code); Portfolio Management and Risk Management rooms active. |
| **Exit criteria** | A player can take a factor idea from hypothesis to a costed, out-of-sample evaluation and report what it does not show. |
| **Verification** | Standing checks; hidden checks re-evaluate strategies on unseen periods and environments; optimiser outputs compared with analytic solutions where they exist. |
| **Main risk** | Teaching backtests that flatter. Mitigation: every strategy lesson includes costs, an out-of-sample period and a required statement of limitations; debugging challenges are built around biased backtests. |

### Milestone 5: Machine learning

| | |
|---|---|
| **Goal** | The full traditional ML curriculum and a practical laboratory, including where ML fails on markets. |
| **Content** | D1 to D9. Stage builds: stock classification models, anomaly detection, volatility models, regime detection. Capstones whose prerequisites are met. |
| **Engine** | ML libraries in the sandbox (scikit-learn, statsmodels, gradient boosting libraries, PyTorch on CPU), with the DockerExecutor as the recommended executor for these images; long-running jobs with progress and cancellation; experiment tracker (runs, parameters, metrics, comparisons); leakage auditors in checks (split order, preprocessing fitted on test data, target leakage); baseline comparison required by the harness; model cards as a deliverable. |
| **Exit criteria** | A player can train, validate and explain a model without leakage and can say whether it beats a naive baseline out of sample. |
| **Verification** | Standing checks; leakage auditors tested against deliberately leaky reference submissions that must fail; reproducibility under fixed seeds. |
| **Main risk** | Scores presented as success. Mitigation: canon forbids presenting historical predictive performance as proof of profitability; D9 lessons are assessed on evaluation design, not on the score. |

**Status (December 2026): complete.** D1-D9 are authored and playable, with 83 lessons, the stock-classification,
anomaly-detection, volatility and regime-building projects, and CAP06/CAP07 as independent projects. The
sandbox ships scikit-learn, statsmodels, XGBoost, LightGBM, CatBoost and PyTorch on CPU. ML validation helpers
cover ordered splits, in-fold preprocessing, fixed-seed experiments, named baselines and model cards. The
experiment tracker and model-card registry persist with each save and are exposed in the ML lab UI. Runs can
report progress and be cancelled through the API. The harness enforces baseline, leakage and model-card
contracts for M5 challenges. A pinned ML panel dataset ships under `content/datasets/v1/ml/`. The Docker
executor is available behind the executor protocol and can be selected with `QUANTUM_EXECUTOR=docker`;
the subprocess executor remains the default on development machines.

### Milestone 6: AI engineering

| | |
|---|---|
| **Goal** | The player can build evaluated, guarded LLM systems for investment research support. |
| **Content** | E1 to E6. Stage builds: financial document extraction, research RAG system, AI company analyst, earnings call intelligence system. Synthetic corpora: filings, earnings calls, research notes, news. Practical work with PydanticAI and AWS Strands, including when each fits. |
| **Engine** | **Model gateway**: the sandbox stays offline; model calls go through the backend, which serves deterministic recorded responses by default and can optionally proxy a live model with a per-run token budget. Tool-calling harness; in-sandbox vector search; retrieval and generation evaluation harness; agent trace viewer; prompt-injection test corpus; guardrail checks; **LLM-graded explanation rubrics** (section 7), retrofitted to tier 4 and 5 briefs; the AI Research Laboratory opens. |
| **Exit criteria** | A player can build a RAG system and an agentic workflow, evaluate them, and show their failure modes. Every output is framed as research support. |
| **Verification** | Standing checks; all graded AI challenges pass deterministically against recorded fixtures; evaluation harness results reproduce; injection corpus is caught by reference guardrails. |
| **Main risk** | Non-determinism makes assessment unfair. Mitigation: graded paths use recorded fixtures and structured-output checks; live models are optional and never graded on wording. |

**Status (December 2026): complete.** E1-E6 are authored and playable: 63 lessons, including 18 regular
lessons in E1/E2, 18 regular lessons in E3/E4, 18 regular lessons in E5/E6, plus projects and bosses.
The sandbox includes PydanticAI and AWS Strands. The offline model gateway uses recorded fixtures by
default, with an optional live gateway behind a token budget. The AI laboratory provides trace storage,
in-sandbox vector search, retrieval metrics, rubric grading and guardrail checks. Synthetic AI datasets
cover filings, earnings calls, research notes and prompt-injection cases.

### Milestone 7: Cloud and production engineering

| | |
|---|---|
| **Goal** | The player can deploy, secure and operate what they have built. |
| **Content** | A4 (completed); F1 to F5. Stage builds: AWS data pipelines, SageMaker ML pipelines, production APIs, monitoring systems, automated research workflows. |
| **Engine** | Local AWS emulation so no AWS account or spend is needed; infrastructure-as-code challenges (plans validated against the emulator, templates linted); architecture challenge type (diagram editor with constraint checker and rubric); container lessons using Docker where installed, with static analysis of Dockerfiles where it is not; CI pipeline challenges (workflow files validated and executed locally); IAM policy analyser for least-privilege checks; cost estimator; the Cloud Infrastructure Centre opens. |
| **Exit criteria** | A player can take an earlier system (the screener, a model) to a tested, containerised, deployed and monitored service, and justify its security posture and cost. |
| **Verification** | Standing checks; emulator-backed checks for every AWS challenge; architecture rubrics tested against reference designs that should pass and designs that should fail. |
| **Main risk** | Teaching service definitions. Mitigation: every lesson starts from an architectural problem with constraints (data residency, cost ceiling, recovery time) and is assessed on the design decision. |

### Milestone 8: Advanced projects

| | |
|---|---|
| **Goal** | Capstones that require independent problem-solving, and the integrated platform. |
| **Content** | All remaining capstones, CAP12 (the integrated quantitative investment intelligence platform), and improvement loops for every earlier capstone. Stage 7. |
| **Engine** | Project workspaces that persist across sessions (multiple files, tests, data); specifications with hidden assessment criteria; versioned submissions and improvement tickets; boardroom defence for `defended` briefs, graded against rubrics; end-to-end regression of saves across all milestones. |
| **Exit criteria** | All twelve capstones deliverable; rank 5 reachable; the full game playable from a new profile. |
| **Verification** | Standing checks; each capstone has a reference implementation that passes hidden criteria and at least two flawed implementations that fail for the intended reason. |
| **Main risk** | Capstones that are long guided exercises. Mitigation: capstone briefs contain a problem, constraints and acceptance criteria and nothing about method. |

## 4. Executor plan

| Executor | Status | Isolation | Use |
|---|---|---|---|
| `SubprocessExecutor` | Milestone 1 | A fresh process per run in a per-run workspace; macOS `sandbox-exec` profile denying network and restricting writes to the workspace; CPU, file-size and wall-clock limits; memory watchdog; audit hooks | Default. Docker is not installed on the development machine. |
| `DockerExecutor` | Planned, Milestone 2 | A container per run from a pinned image; no network; read-only root; memory and CPU limits enforced by the runtime | Selected automatically when Docker is available. Recommended from Milestone 5 (heavier library images). Required for the Docker lessons in F4 and for any deployment that is not a single local player. |

Both sit behind one `Executor` interface, return the same result structure and are covered by the same tests. Detail is in [07-python-execution.md](07-python-execution.md).

Sandbox library sets grow by milestone and are pinned: scientific Python at Milestone 1, data and SQL tooling at Milestone 2, optimisation at Milestone 4, ML at Milestone 5, AI frameworks at Milestone 6, AWS tooling at Milestone 7.

## 5. Sequencing constraints to resolve

The module table gives the milestone in which each module's content is completed. Three prerequisite relationships cut across milestone order and are called out here rather than hidden.

| Constraint | Effect | Handling |
|---|---|---|
| E4 requires A4, and A4 completes in Milestone 7 | E4, and therefore E6, cannot be reached in play at Milestone 6 | A4 is authored progressively using lesson-level milestone overrides (clean code, testing, debugging, logging and Git arrive during Milestones 2 to 5; CI/CD, APIs and deployment-facing lessons in Milestone 7). E4 and E6 are authored and content-tested in Milestone 6 and play-tested at Milestone 7. |
| E5 requires F1, and F1 completes in Milestone 7 | E5 cannot be reached in play at Milestone 6 | Same handling: authored and content-tested in Milestone 6, play-tested once F1 ships. |
| A4 belongs to Stage 2 | Stage 2 sign-off is possible only after Milestone 7 | Acceptable because stages do not lock modules (see the [progression model](06-progression-model.md)); the alternative is below. |

If this proves awkward in practice, the simpler fix is a canon change: complete A4 by Milestone 4 and move F1 into Milestone 6. That decision belongs with the module table in `CLAUDE.md`.

Capstones ship in the first milestone in which all of their required modules (`projects.yaml`) are playable, not all at Milestone 8. Junior Analyst promotion needs CAP01 and CAP02, so it becomes reachable only when both have shipped.

## 6. Data plan

| Milestone | Datasets | Generator |
|---|---|---|
| 1 | Company universe snapshot (tickers, sectors, currencies, fundamentals) | Seeded generator with sector-dependent distributions and deliberate defects (missing values, negative earnings) |
| 2 | Holdings, transactions, custodian exports, reference tables; a relational schema for SQL | Generators with referential integrity and realistic data-quality problems |
| 3 | Daily prices, indices, yields, rates, exchange rates, macro indicators; financial statements | **Regime-switching market simulator**: correlated sector factors, fat-tailed shocks, volatility clustering, regime persistence; statements linked consistently to fundamentals |
| 4 | Multi-environment price histories; factor datasets with planted traps | Environment selector over the simulator; survivorship and look-ahead variants |
| 5 | Labelled ML datasets (defaults, dividend cuts, anomalies) | Generators with known signal-to-noise so that honest evaluation has a knowable answer |
| 6 | Text corpora: filings, earnings calls, research notes, news, meeting transcripts | Templated and generated documents linked to the same fictional companies |
| 7 | Operational data: logs, metrics, cost reports | Generators tied to the emulated infrastructure |

Rules: every dataset is versioned (`content/datasets/v<N>/`) with a manifest recording generator, seed and content hash; a challenge names the dataset version it uses; generators are deterministic; public real data is added only where licensing clearly permits and never as a dependency of graded work.

## 7. Assessing explanations

The specification asks that advanced challenges assess whether the player can explain why their approach works.

| Tier | Method | Available |
|---|---|---|
| 1 to 3 | Interpretation questions (multiple choice, numeric, predict-the-output) after Master | Milestone 1 |
| 3 to 4 | Structured findings and research reports with deterministic checks: required sections, figures that reproduce from the code, stated limitations present | Milestone 4 |
| 4 to 5 | **LLM-graded rubrics** through the model gateway: each rubric criterion is graded separately with a quoted justification; the grader sees the player's code and results, so explanations are checked against what was actually built | Milestone 6, retrofitted to earlier tier 4 and 5 briefs |
| 5 | Boardroom defence: a sequence of rubric-graded challenges to the player's design decisions | Milestone 8 |

Rubric grading is advisory unless a live model is configured; without one, the player self-assesses against the rubric and a model answer, and the work is recorded as "explanation not independently assessed". The game never claims a judgement it has not made.

## 8. Content volume

| Item | Target | Note |
|---|---|---|
| Modules | 38 | Fixed by the module graph |
| Lessons | Several hundred; the exact figure is in the [curriculum map](03-curriculum-map.md) | Each with five stages |
| Graded coding challenges | Three per lesson, so several hundred to around a thousand | Implement, Apply, Master |
| Boss challenges | One or two per module | Deliver stage builds |
| Stage builds | 25 | From `meta.yaml` |
| Capstones | 12 | From `projects.yaml` |
| Review drills | At least one per two concepts | Authored with each module |

**Honest sequencing.** Milestone 1 ships 5 lessons, 15 graded challenges and one boss. That is a small fraction of the whole, and the remainder is mostly authoring, not engineering. Content therefore dominates the schedule from Milestone 2 onward, and three practices keep it honest:

1. Each module is released when its own lessons pass the checklist, so the game is always complete up to a known point.
2. The skill tree shows unshipped modules as planned, with their milestone, so the player always knows what exists.
3. Volume targets are never met by lowering the checklist. If a milestone runs long, fewer modules ship.
