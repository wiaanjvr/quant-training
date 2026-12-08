# QUANTUM: The Quantitative Investment Lab

A playable 2D game that teaches Python, quantitative finance, ML, AI engineering and AWS by having the
player build the technology capability of a private wealth firm. **Educational depth is the primary
objective**; game mechanics exist to make acquiring it enjoyable. The curriculum is a product in its own right.

## Layout

| Path | What |
|---|---|
| `docs/` | Design documents (PRD, GDD, curriculum, architecture, schema, roadmap) |
| `content/` | **All curriculum content, separate from application code** |
| `content/curriculum/` | `meta.yaml` (ranks, stages, tracks, locations, rules), `track_A..F.yaml`, `projects.yaml` |
| `content/lessons/<module>/<lesson>/` | `lesson.yaml`, `understand.md`, and `implement/`, `apply/`, `master/` challenge folders |
| `content/reviews/` | Spaced-repetition drills |
| `content/datasets/` | Versioned datasets and their generators |
| `backend/` | FastAPI + SQLAlchemy + SQLite. `app/engine/` holds executor, assessment, hints, progression, SRS |
| `backend/sandbox/` | `runner.py` (harness run inside the sandbox) and `qcheck.py` (check helpers) |
| `frontend/` | Vite + React + TypeScript + Phaser 3 + Monaco + Tailwind + Plotly |
| `tools/` | Content validation, dataset builders, doc generators |

## Commands

```bash
./setup.sh                     # one-off: backend env, sandbox env (byte-compiled), client dependencies
./dev.sh                       # backend on :8765 and client on :5173 (QUANTUM_DEBUG=1 adds clock travel)
setup.cmd  /  dev.cmd          # the same two on Windows (plain batch; dev.cmd runs tools/dev.py: no PowerShell needed)
cd backend && uv run pytest    # sandbox, API and content tests (every solution must pass its own checks)
cd backend && uv run python ../tools/validate_content.py     # structural validation of content/
cd backend && uv run python ../tools/gen_curriculum_docs.py  # regenerate docs/03-curriculum-map.md
cd frontend && npm run build   # type-check and build; FastAPI serves frontend/dist at :8765 when present
```

## Status

Milestones 1 to 6 are built. 353 lessons are authored and playable, including D1-D9 and E1-E6 and the
Milestones 4 to 6 projects and capstones; that is 1,586 graded challenges and drills. Frozen datasets under
`content/datasets/v1/` (`market`, `finance`, `screening`, `firm.db`, `research`) retain pinned hashes.
Stage 1 can be completed and signed off, and Junior Analyst promotion is reachable. The sandbox includes the
Milestone 5 ML stack and the Milestone 6 AI stack: PydanticAI and AWS Strands. The remaining curriculum map
(406 planned lessons) renders on the skill tree. Next is Milestone 7 (AWS and cloud engineering).

## Working notes

- Authoring content: follow `docs/content-authoring.md`; `content/lessons/A1/A1.1/` is the reference lesson.
  Parallel authoring by subagents works well with a shared brief, prefixed drill names, a scratch folder per
  author, and at most about five authors at a time (eight at once hit the usage limit twice).
- `tools/playthrough.py` masters every authored lesson through the live API and signs off completed stages; run it
  after content changes. `tools/check_maths.py` typesets all authored Markdown as the client does.
- Authoring briefs for parallel authors are in `docs/briefs/`; generators for lesson-specific data files are in
  `content/datasets/generators/lesson_files/`. Every half-module got an independent key reviewer after its
  author: reviewers that re-derive keys and put alternative correct solutions through `assessment.judge` found
  real defects in every module.
  The running server caches content: `POST /api/debug/reload-content` (debug mode) or restart it.
  With the server in debug mode, `POST /api/debug/reload-content` re-reads `content/` without a restart.
- In development builds the client exposes `window.__quantum` (the Zustand store), `window.__scene` (the
  Phaser scene) and `window.__editor` (the active Monaco editor) for testing.
- Phaser pauses its loop while the window is unfocused and is heavily throttled in a hidden browser pane.
  When testing the world by automation, click the canvas first and move the player with
  `__scene.player.container.setPosition(x, y); __scene.playerBody.reset(x, y)` rather than held keys.
- Windows is supported. `backend/app/engine/winjob.py` gives the sandbox process a Job Object (kill-on-close, process
  cap, per-process CPU limit); `runner.py` replaces the SIGALRM timer with a watcher thread, and `get_context("fork")`
  is answered with the spawn context plus a generated `__main__` file (see `docs/07-python-execution.md` section 10).
  Windows is slower to load libraries, so every time limit is multiplied by `config.TIME_SCALE` (3 there, 1 elsewhere,
  `QUANTUM_TIME_SCALE` overrides; `qcheck` divides `s.seconds(...)` by it). `.gitattributes` keeps data files byte-exact (pinned hashes, deliberate CRLF).
  Keep scripts and docs working on both: use `config.SANDBOX_PYTHON`, never `.venv/bin/python`.
- World performance: Phaser re-triangulates every `Graphics` path each frame (earcut), on or off screen, which cost
  30+ ms per frame on an integrated GPU. In `OfficeScene.ts` static art (floor, furniture, characters, badges) is
  drawn once into a texture at `BAKE_SCALE` (2x) and shown as an `Image`; draw new static art through `bake()` /
  `bakeTexture()`, not a live `Graphics`. Anything drawn with `fillRect` only is cheap, but rounded rects, circles
  and ellipses are not. The render loop sleeps while a panel, conversation or celebration covers the world.
- There is no Docker on the development machine. The executor is the Seatbelt subprocess sandbox; a
  `DockerExecutor` behind the same `Executor` protocol is planned (`docs/07-python-execution.md`).
- Known sequencing tension (documented in `docs/09-roadmap.md` section 5): E4 requires A4 and E5 requires F1,
  but AI engineering (Milestone 6) is scheduled before cloud (Milestone 7). Handled with lesson-level
  milestone overrides unless the module table is changed.

## Canon (do not contradict in docs, content or UI)

**Firm.** Vale & Harrow Private Wealth: a small, ambitious private wealth manager for high-net-worth and
ultra-high-net-worth families. Fundamental investment philosophy. The player is its first Quantitative
Technology Specialist, starting in a converted storeroom (the Quant Corner, which grows into the Quant Lab).
Companies, tickers and clients are fictional. Client portfolios are multi-currency (USD, GBP, EUR, ZAR).

**Cast.**
- Eleanor Vale: Managing Partner and CIO. Founder, fundamental investor, sceptical but curious. Approves firm stages. Boardroom.
- Tobias Harrow: Head of Research. Exacting, fair. Delivers code-review notes. Investment Research.
- Dev Raman: Operations and data analyst. The player's desk neighbour and first ally; keeper of fragile spreadsheets. Source of quick "favours" (review drills).
- Naledi Dube: Portfolio Manager. Portfolio Management (from Stage 2).
- Ingrid Solberg: Head of Risk. Risk Management (from Stage 2).
- Camille Laurent: Head of Client Advisory. Client-reporting requests (from Stage 5 in the world; cameo requests earlier).
- Yusuf Okonkwo: cloud and infrastructure contractor (Stage 6). Mira Castellanos: AI research hire (Stage 5).

**Locations** (ids): `quant_lab`, `research`, `boardroom`, `markets`, `data_eng`, `portfolio`, `risk`, `ai_lab`, `cloud`, `client`.

**Ranks / difficulty tiers** (same ladder): 1 Apprentice, 2 Junior Analyst, 3 Quantitative Analyst,
4 Senior Quantitative Engineer, 5 Principal Quantitative Architect. Promotion needs mastery gates
(modules + capstones), never XP alone.

**Independence ladder** (how much the brief tells the player; rises with tier):
`guided` (exact task and function signature) → `scaffolded` (task and interface, method is theirs) →
`specified` (business problem + acceptance spec) → `open` (business problem; player designs methodology and
writes the research report) → `defended` (design, build, deploy, and defend architectural and methodological decisions).

**Firm stages.** 1 Establishing the foundation · 2 Quantitative research · 3 Machine learning ·
4 Portfolio intelligence · 5 AI research · 6 Production infrastructure · 7 Investment technology platform.

**Module graph** (id, name, tier, stage, dev milestone, requires):

| Id | Module | Tier | Stage | MS | Requires |
|---|---|---|---|---|---|
| A1 | Python Foundations | 1 | 1 | 2 | none |
| A2 | Intermediate and Advanced Python | 2 | 2 | 2 | A1 |
| A3 | Python for Data Science | 1 | 1 | 2 | A1 |
| A4 | Software Engineering | 3 | 2 | 7 | A2 |
| A5 | SQL and Data Engineering | 2 | 1 | 2 | A3 |
| B1 | Linear Algebra | 2 | 2 | 3 | A3 |
| B2 | Calculus and Optimisation | 2 | 2 | 3 | A3 |
| B3 | Probability | 2 | 2 | 3 | A3 |
| B4 | Statistics | 3 | 2 | 3 | B3 |
| B5 | Advanced Statistical Methods | 4 | 4 | 4 | B1, B2, B4 |
| C1 | Financial Markets | 1 | 1 | 3 | A1 |
| C2 | Financial Statements and Fundamental Analysis | 2 | 1 | 3 | C1, A3 |
| C3 | Valuation | 2 | 1 | 3 | C2 |
| C4 | Portfolio Theory | 3 | 2 | 4 | C1, B1, B4 |
| C5 | Portfolio Optimisation | 4 | 4 | 4 | C4, B2 |
| C6 | Risk Management | 3 | 2 | 4 | C4, B4 |
| C7 | Fixed Income and Derivatives | 3 | 4 | 4 | C1, B2, B3 |
| C8 | Quantitative Research | 4 | 2 | 4 | C4, B4, A5 |
| D1 | ML Fundamentals | 3 | 3 | 5 | A3, B1, B4 |
| D2 | Regression | 3 | 3 | 5 | D1, B2 |
| D3 | Classification | 3 | 3 | 5 | D2 |
| D4 | Unsupervised Learning | 3 | 3 | 5 | D1, B1 |
| D5 | Time-Series Machine Learning | 4 | 3 | 5 | D2, B4 |
| D6 | Ensemble Learning | 4 | 3 | 5 | D3 |
| D7 | Deep Learning | 4 | 5 | 5 | D2, B1, B2 |
| D8 | Reinforcement Learning | 5 | 5 | 5 | D7, B5 |
| D9 | ML in Investment Management | 4 | 3 | 5 | D3, D4, D5, D6, C8 |
| E1 | AI Fundamentals | 3 | 5 | 6 | D1 |
| E2 | LLM Engineering | 3 | 5 | 6 | E1, A2 |
| E3 | Retrieval-Augmented Generation | 4 | 5 | 6 | E2, B1 |
| E4 | Agentic Systems | 4 | 5 | 6 | E3, A4 |
| E5 | Production AI | 5 | 6 | 6 | E4, F1 |
| E6 | AI Applications in Private Wealth | 5 | 5 | 6 | E3, E4, C3 |
| F1 | Cloud Fundamentals | 3 | 6 | 7 | A4 |
| F2 | AWS Services | 3 | 6 | 7 | F1 |
| F3 | AWS Data and ML | 4 | 6 | 7 | F2, A5, D1 |
| F4 | Infrastructure and Deployment | 4 | 6 | 7 | F2, A4 |
| F5 | Security and Governance | 4 | 6 | 7 | F2 |

**Module A1 lesson list is fixed** (Milestone 1 ships A1.1 to A1.5 and A1.B1):
A1.1 Numbers, variables and returns · A1.2 Strings and report formatting · A1.3 Collections: the holdings book ·
A1.4 Decisions and loops: screening rules · A1.5 Functions: reusable analytics · A1.B1 (boss) Screener v0 ·
A1.6 Exceptions and validation · A1.7 Files: the custodian's exports · A1.8 Modules, packages and environments ·
A1.B2 (boss) The ingestion script.

## Learning model

**Lesson anatomy** (every lesson, always five stages):
1. **Understand**: explanation (`understand.md`, KaTeX maths) + predict-the-output / concept checks that must be answered.
2. **Explore**: interactive demo (widget and/or playground) with auto-detected experiments.
3. **Implement**: guided coding challenge.
4. **Apply**: a realistic request from a colleague; less guidance.
5. **Master**: independent assessment. Hidden checks, hints capped at level 3, no solution reveal before passing,
   followed by interpretation questions.

**Assessment categories** on every check: `correctness`, `edge`, `numerical`, `efficiency`, `quality`;
plus `understanding` (interpretation questions). Hidden checks never reveal their inputs; they return
concept-level feedback.

**Hints**: five levels (1 conceptual nudge, 2 name the technique, 3 explain the approach, 4 partial pseudocode,
5 partial implementation). Full solution only after 3 failed attempts and an explicit reveal. Hint usage is
tracked separately from mastery and reduces XP, never blocks progress.

**Mastery, not XP, unlocks content.** Concept states: `new → introduced → practised → mastered`, with a
`weak` flag (failed review, repeated failures, heavy hint use). Lesson mastered = Master passed without a
solution reveal + understanding questions correct. Module mastered = all lessons + module boss.

**Spaced repetition**: mastered concepts enter a review queue (intervals 1, 3, 7, 16, 35, 75 days). Reviews are
short drills delivered in-fiction as favours for colleagues. Failing a review resets the interval and flags the concept weak.

**XP**: Understand 10, Explore 10, Implement 30, Apply 40, Master 60, Boss 150, Review 10. Each hint level
costs 10% of that challenge's XP (floor 50%); a revealed solution pays 25%.

**Investment honesty**: never present backtested or historical predictive performance as proof of future
profitability. AI outputs are research support, never autonomous advice or execution authority.

## Visual identity: "Lamplight Ledger"

After-hours at a private bank: dark ink surfaces, warm lamplight, brass hairlines, cream paper text.
Not a SaaS dashboard; no neon; no generic AI imagery.

| Token | Hex | Use |
|---|---|---|
| ink-900 | `#0B0E13` | page background |
| ink-800 | `#11151C` | panels |
| ink-700 | `#182029` | raised surfaces |
| ink-600 | `#232D39` | borders, rules |
| paper | `#E9E3D5` | primary text |
| paper-dim | `#A5ADB8` | secondary text |
| paper-faint | `#6E7885` | tertiary text |
| brass | `#C9A45C` | primary accent, progress, XP |
| brass-bright | `#E6C680` | highlights |
| verdigris | `#4FA89A` | success, data |
| claret | `#C4574E` | errors, losses |
| amber | `#D9903D` | warnings |

Track colours: A `#6C9BD2`, B `#B58BD6`, C `#C9A45C`, D `#4FA89A`, E `#D97B66`, F `#8FA3B8`.
Type: **Fraunces** (display serif), **IBM Plex Sans** (UI), **JetBrains Mono** (code and figures).
World art is procedural vector art drawn in Phaser (3/4 top-down), lit by lamp pools and monitor glow.

## Conventions

- British spelling in all player-facing text. No em dashes in player-facing text.
- Content ids: module `A1`, lesson `A1.1`, challenge `A1.1.implement`, concept `py.float_precision`
  (prefixes: `py ds se sql la calc prob stat fin val port opt risk fi deriv qr ml ts dl rl ai llm rag agent prod aws iac sec`).
- Every challenge ships `starter.py`, `solution.py`, `checks.py`; `backend/tests/test_content.py` proves the
  solution passes and the starter does not.
- Python 3.12. The sandbox environment is separate from the backend environment and has a controlled library set.
