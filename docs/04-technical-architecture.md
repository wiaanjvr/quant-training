# QUANTUM: Technical Architecture

**Read with:** [Database schema](05-database-schema.md) · [Python execution](07-python-execution.md) · [Content authoring](content-authoring.md)

This document describes the system as built (Milestones 1 to 5) and the seams left for AI engineering,
cloud infrastructure and advanced capstones.

## 1. Principles

1. **Content is data.** Nothing in the engine or the client names a lesson. Adding a lesson, challenge, drill,
   dataset or dialogue line is a change under `content/` and nothing else.
2. **The server is the authority.** Solutions, hidden checks and answers never reach the browser until the
   player has earned them. Every rule (unlocking, XP, hints, mastery, review scheduling) is decided in
   `backend/app/engine` and tested there.
3. **Player code is real code.** It runs in a real interpreter, in a separate process, behind an `Executor`
   interface that can be swapped without touching anything above it.
4. **Saves reference content by id.** Player state stores ids and outcomes, never copies of content, so the
   curriculum can be corrected or extended without migrating saves.
5. **One process to run, one command to test.** The game is a FastAPI server and a static client. The whole
   curriculum is proved by `pytest`.

## 2. System overview

```mermaid
flowchart LR
  subgraph Browser["Client (Vite, React, TypeScript)"]
    World["Phaser 3 world<br/>OfficeScene: rooms, colleagues,<br/>capability objects"]
    UI["React interface<br/>HUD, dialogue, workstation,<br/>skill tree, firm ledger"]
    Store["Zustand store<br/>game state, overlays, notices"]
    Monaco["Monaco editor"]
    Plotly["Plotly widgets"]
    World <--> Store
    UI <--> Store
    UI --- Monaco
    UI --- Plotly
  end

  subgraph Server["Game server (FastAPI)"]
    API["api/routes.py<br/>thin HTTP layer"]
    Payloads["api/payloads.py<br/>what the client may see"]
    subgraph Engine["engine/"]
      Progression["progression.py<br/>mastery, unlocks, XP,<br/>hints, spaced repetition"]
      Assessment["assessment.py<br/>scoring, questions"]
      Quality["quality.py<br/>code review notes"]
      Tutor["error_tutor.py<br/>errors as lessons"]
      Executor["executor.py<br/>Executor protocol"]
    end
    Loader["content/loader.py<br/>ContentStore"]
    ORM["models.py (SQLAlchemy)"]
  end

  subgraph Sandbox["Sandbox process (per run)"]
    Runner["sandbox/runner.py<br/>audit hook, rlimits"]
    QCheck["sandbox/qcheck.py<br/>check vocabulary"]
    Player["player code"]
    Runner --> Player
    Runner --> QCheck
  end

  Content[("content/<br/>curriculum YAML, lessons,<br/>reviews, datasets")]
  DB[("SQLite<br/>backend/data/quantum.db")]

  Store -- "JSON over /api" --> API
  API --> Payloads
  API --> Progression
  API --> Assessment
  Assessment --> Quality
  Assessment --> Tutor
  Assessment --> Executor
  Executor -- "sandbox-exec, fresh workspace,<br/>watchdogs" --> Runner
  Loader --> Content
  API --> Loader
  Progression --> ORM --> DB
```

## 3. Repository layout

| Path | Responsibility |
|---|---|
| `content/curriculum/` | `meta.yaml` (ranks, stages, tracks, locations, cast, rules), `track_A..F.yaml` (38 modules, 406 lessons, 1,062 concepts), `projects.yaml` (12 capstones) |
| `content/lessons/<module>/<lesson>/` | One authored lesson: ticket, explanation, concept checks, explore experiments, three challenges |
| `content/reviews/<slug>/` | Spaced-repetition drills |
| `content/datasets/` | Versioned datasets, their generators and manifests |
| `backend/app/content/` | Pydantic content models and the `ContentStore` loader and validator |
| `backend/app/engine/` | Executor, assessment, code review, error tutor, progression and spaced repetition |
| `backend/app/api/` | Routes and the payload builders that decide what the client may see |
| `backend/app/models.py`, `db.py` | Persistent player state |
| `backend/sandbox/` | The harness and check library that run inside the sandbox; its own virtual environment |
| `backend/tests/` | Sandbox, API and content tests |
| `frontend/src/game/` | Phaser scene, floor plan data, interactions |
| `frontend/src/ui/` | React interface: workstation, lesson stages, widgets, skill tree, firm ledger |
| `tools/` | `validate_content.py`, `gen_curriculum_docs.py` |

## 4. Educational engine

```mermaid
sequenceDiagram
  participant P as Player (editor)
  participant A as API
  participant J as assessment.judge
  participant X as Executor
  participant R as runner.py (sandbox)
  participant G as Game (progression)
  participant D as SQLite

  P->>A: POST /challenges/{id}/submit {code}
  A->>G: stage unlocked? review due?
  A->>J: judge(challenge, code)
  J->>X: Job(code, checks.py, datasets, limits)
  X->>R: fresh workspace, sandboxed interpreter
  R-->>X: status, output, variables, figures, per-check results
  J->>J: score by category, code review notes, error explanation
  J-->>A: report (hidden checks carry feedback only)
  A->>G: record_submission(...)
  G->>D: attempt, challenge progress, concept evidence,<br/>XP, stage completion, mastery, capability, review schedule
  A-->>P: report + outcome + challenge + full game state (with notices)
```

| Component | What it owns |
|---|---|
| **Content store** | Loads and validates everything under `content/`. Answers "what are this lesson's prerequisites", "which concepts does this lesson evidence", "which drills exist for this concept". Tolerates a broken file by reporting it rather than failing to start. |
| **Assessment** | Runs a submission, scores it by category (correctness 50%, edge cases 20%, numerical accuracy 15%, quality 10%, efficiency 5%, renormalised over the categories present), grades concept and interpretation questions. A submission passes only when every check passes. |
| **Code review** | AST analysis producing notes with a reason: shadowed built-ins, mutable defaults, bare or silent `except`, `== None`, terse names, unused imports, missing docstrings (when the challenge asks for them). Advisory unless a challenge sets `quality: {required: true}`. |
| **Error tutor** | Maps a Python error to *what happened*, *the idea behind it* and *a question to ask yourself*. It never supplies a fix. |
| **Hint engine** | Five levels per challenge, revealed in order; capped at three for independent assessments; solution reveal only after three failed submissions and never before a pass on an independent assessment. |
| **Progression** | Lesson status (`planned`, `locked`, `available`, `active`, `mastered`), stage unlocking, concept states, weak flags, XP, capability unlocks, capstone gates (a capstone opens when its required modules are mastered), firm-stage completion and sign-off, rank gates. |
| **Spaced repetition** | Mastered concepts receive a due date; due concepts surface drills (weak and overdue first, daily cap); a clean pass lengthens the interval, anything else resets it. |

Rules that can change with tuning (XP per stage, hint penalties, intervals, thresholds) live in
`content/curriculum/meta.yaml`, not in code.

## 5. Client

| Layer | Detail |
|---|---|
| **World** | `OfficeScene` draws the floor plan from `game/layout.ts` using Phaser graphics only (no image assets): rooms, walls, doors, furniture, lamp pools, monitor glow. Rooms open when the player's stage and the authored content allow; capability objects appear when the server reports the capability. |
| **Bridge** | The scene reads and subscribes to the Zustand store. Interactions call `game/interactions.ts`, which decides what a colleague has to say from lesson status alone. While any overlay or dialogue is open the scene disables its keyboard, so typing never moves the character. |
| **Workstation** | `LessonView` loads one lesson and renders the stage panels. `ChallengePanel` is shared by lesson challenges, boss parts and review drills. Drafts autosave to the server. |
| **Environments** | One design system, six backdrops: the workstation takes its accent and motif from the lesson's track (`env-programming`, `env-analysis`, `env-markets`, `env-ml`, `env-ai`, `env-cloud`). |
| **Widgets** | Interactive demonstrations are React components registered by name in `ui/widgets/index.tsx` and referenced from `lesson.yaml`. |

State flows one way: every mutating endpoint returns the full game state plus `notices` (stage completed,
lesson mastered, capability built, promotion), which the store turns into toasts and celebration cards.

## 6. API surface

All routes are under `/api`. Profiles are save slots.

| Group | Routes |
|---|---|
| Meta | `GET /health`, `GET /curriculum`, `POST /debug/reload-content` (debug only) |
| Saves | `GET/POST /profiles`, `DELETE /profiles/{id}`, `GET /profiles/{id}/state`, `GET /profiles/{id}/export`, `POST /profiles/import` |
| World | `POST /profiles/{id}/world`, `/flags`, `/heartbeat`, `/debug/advance` (debug only) |
| Lessons | `GET /profiles/{id}/lessons/{lesson}`, `POST .../accept`, `.../answer`, `.../understand/complete`, `.../explore/run`, `.../explore/skip`, `.../fast-track` |
| Stages | `POST /profiles/{id}/stages/{stage}/sign-off` (409 until every module and capstone of the stage is mastered) |
| Challenges | `GET /profiles/{id}/challenges/{challenge}`, `POST .../run` (`environment` is optional for an ungraded market replay), `.../submit`, `.../hint`, `.../reveal`, `.../answer`, `PUT .../draft`, `GET .../attempts` |
| Scratchpad | `POST /profiles/{id}/run` |

## 7. Technology choices

| Area | Choice | Reason |
|---|---|---|
| Client build | Vite 8, React 19, TypeScript 7, Tailwind CSS 4 | Fast iteration; design tokens as CSS variables |
| World | Phaser 3.90 | Mature 2D engine; procedural drawing keeps the firm data-driven |
| Editor | Monaco 0.58, bundled locally | The editor people use for real work; no CDN dependency |
| Charts | Plotly 4 (widgets), matplotlib (player code, rendered server-side) | Interactive where the lesson controls the chart; real library where the player does |
| Server | FastAPI, Pydantic 2, SQLAlchemy 2, SQLite (WAL) | Typed contracts; SQLite is right for a single local player and the URL is the only change for Postgres |
| Sandbox | Subprocess with macOS Seatbelt (Windows: Job Object), rlimits, audit hook | Docker is not installed on the development machine; see [Python execution](07-python-execution.md) |
| SQL | SQLite through Python's `sqlite3`, inside the same sandbox | No server to run; window functions, CTEs and `EXPLAIN QUERY PLAN` are all available |
| Environments | `uv` | One tool for the server environment and the separate sandbox environment |

## 8. Extension points

| To add | Do this |
|---|---|
| A lesson, challenge or drill | Add files under `content/` (see [Content authoring](content-authoring.md)); run the content tests |
| A library for player code | Add it to `backend/sandbox/requirements.txt` and `config.SANDBOX_LIBRARIES`; re-run `./setup.sh` |
| A widget | Add a component under `frontend/src/ui/widgets/` and register it by name |
| A room, object or colleague | Add entries to `frontend/src/game/layout.ts` and the cast or locations in `meta.yaml` |
| A new challenge language or type (architecture, ML experiment) | SQL shows the pattern: a `language` on the challenge, a branch in `sandbox/runner.py`, helpers on `qcheck.Submission`, and a result view in `ChallengePanel`; progression is unchanged |
| A Docker or remote executor | Implement `Executor.run(Job) -> ExecutionResult`; nothing else changes |
| Multi-user hosting | Point `QUANTUM_DATABASE_URL` at Postgres, add authentication in front of `/api`, switch to the Docker executor |

## 9. Testing

`cd backend && uv run pytest` runs three suites:

- **Sandbox** (`test_executor.py`): real execution, variable and figure capture, and that network access,
  writes outside the workspace, subprocesses, runaway loops, memory exhaustion and output floods are stopped.
- **API** (`test_api.py`): one player works through a whole lesson over HTTP: locking, answers never leaked,
  failed and passed submissions, hint costs, mastery, capability unlock, review scheduling, export and import.
- **Content** (`test_content.py`): for every challenge and drill, the reference solution passes every check
  and the starter does not; hidden checks carry feedback; hints are progressive; every lesson has all five
  stages and its playground runs.

`test_progression.py` imports a save exported at the end of Milestone 2 and plays on (the roadmap's standing
check), and covers stage completion, sign-off and capstone gates. `test_datasets.py` pins every shared
dataset by hash and re-checks the statement identities on the files as a player reads them.

`cd frontend && npm run build` type-checks and builds the client. `tools/check_maths.py` typesets every piece
of authored Markdown as the client does and reports KaTeX errors and dollar signs that started maths by
accident.
