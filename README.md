# QUANTUM: The Quantitative Investment Lab

A playable 2D game that teaches Python, quantitative finance, machine learning, AI engineering and cloud
engineering by having you build the technology capability of a private wealth firm, one working system at
a time, in real Python.

You are the first quantitative technology specialist at Vale & Harrow Private Wealth. Colleagues bring you
problems. You learn what you need, write code that actually runs, pass assessments that test more than
"does it execute", and the firm keeps what works. The office changes as you build.

## Run it

Requirements: macOS, Linux or Windows 10/11, [uv](https://docs.astral.sh/uv/), Node.js 20 or later.

macOS and Linux:

```bash
./setup.sh
./dev.sh
```

Windows (Command Prompt or PowerShell; `winget install astral-sh.uv OpenJS.NodeJS.LTS` installs the requirements):

```bat
setup.cmd
dev.cmd
```

Then open http://localhost:5173. `QUANTUM_DEBUG=1 ./dev.sh` (Windows: `set QUANTUM_DEBUG=1` first, or
`$env:QUANTUM_DEBUG = "1"` in PowerShell, then `dev.cmd`) adds developer tools to the pause menu (advance the clock
to exercise spaced repetition). The Windows launchers are plain batch files plus `tools/dev.py`, because managed
Windows machines often require signed PowerShell scripts.

Windows notes: the first setup downloads several gigabytes (PyTorch and the rest of the controlled library set)
and byte-compiles them, which antivirus can make slow. If runs in the workstation feel slow, exclude
`backend\sandbox\.venv` from real-time scanning. Every time limit is tripled on Windows to allow for slower
library loading and process start-up; change it with `QUANTUM_TIME_SCALE`. The Windows sandbox is weaker than the macOS one (see
[Python execution](docs/07-python-execution.md)): fine for your own code on your own machine, not for hosting.
Behind a corporate proxy, set `UV_NATIVE_TLS=1` if `uv` reports certificate errors.

## What is playable now (Milestones 1 to 5)

- The office: walk the floor, talk to Dev, Tobias and Eleanor, collect tickets, and watch the firm grow as
  you build: 130 capabilities, from a second monitor to the Quant Lab's second desk. The Data Engineering
  room opens with the SQL module and the Financial Markets Room with Financial Markets.
- A workstation with a Monaco editor running real, sandboxed Python 3.12 and SQLite. Installed libraries:
  NumPy, pandas, SciPy, matplotlib, seaborn, Plotly, Polars, PyArrow, Pydantic, pytest, cvxpy,
  scikit-learn, statsmodels, XGBoost, LightGBM, CatBoost, PyTorch, PydanticAI and AWS Strands. It has a variable
  inspector, DataFrame previews, a SQL result grid, both static and interactive charts, and nine interactive
  demonstrations (compounding to the Central Limit Theorem, matrices acting on the plane, gradient descent and
  discount-rate sensitivity).
- 353 lessons: all of Python Foundations (A1), Intermediate and Advanced Python (A2), Python for Data Science
  (A3), SQL and Data Engineering (A5), Linear Algebra (B1), Calculus and Optimisation (B2), Probability (B3),
  Statistics (B4), Financial Markets (C1), Financial Statements (C2) and Valuation (C3), the first three
  Software Engineering lessons (A4.1 to A4.3), Quantitative Finance (B5 and C4-C8), and Machine Learning
  (D1-D9) and AI Engineering (E1-E6), with CAP01-CAP07 as playable capstones and projects. That is 1,586 graded challenges and drills.
- Stage 1 can be completed: Eleanor signs it off in the Boardroom, and the two capstones make the promotion to
  Junior Analyst reachable.
- The stock screener is built four times: in plain Python (A1.B1), in pandas (A3.P1), in SQL (A5.B1) and as
  a point-in-time engine over 2,000 companies (CAP01).
- Realistic, frozen data: three years of daily prices for 60 fictional companies across market regimes, their
  income statements, balance sheets and cash flow statements (tied exactly to the fundamentals), yield curves
  and central-bank decisions in four currencies, macro series, commodities, funds and bonds, 41 client
  families with their transactions and holdings, and custodian exports with planted defects.
- Assessment beyond "it runs": hidden checks, result-set comparison for SQL, tests the player writes judged
  against deliberately faulty code, simulated results judged within standard errors, structured research
  findings, an error tutor for Python and SQL, code review notes, and interpretation questions. Every answer
  key in Milestone 3 was re-derived by an independent reviewer.
- Progression: mastery unlocks content, never XP. Five-level hints, fast-track for learners who already know
  a lesson, review credit for earlier concepts that a later assessment re-tests, capstones and stage sign-off.
- The full curriculum map on the skill tree: 6 tracks, 38 modules, 406 lessons, 1,062 concepts, 12 capstones.
- Save slots, continuous autosave, export and import.

## Test it

```bash
cd backend && uv run pytest
```

```bash
cd frontend && npm run build
```

The content suite proves, for every challenge, that the reference solution passes and the starter does not, and
runs the code behind every predict-the-output and numeric question against its answer key.
`cd backend && uv run python ../tools/playthrough.py` plays every authored lesson through the API, in
prerequisite order, and fails if any cannot be mastered.

## Documents

| | |
|---|---|
| [Product requirements](docs/00-product-requirements.md) | What this is for and what it must never become |
| [Game design](docs/01-game-design.md) | The loop, the world, the cast, the workstation |
| [Curriculum architecture](docs/02-curriculum-architecture.md) | How the learning is sequenced and why |
| [Curriculum map and skill tree](docs/03-curriculum-map.md) | Every module and lesson, generated from the data |
| [Technical architecture](docs/04-technical-architecture.md) | How it is built |
| [Database schema](docs/05-database-schema.md) | What a save contains |
| [Progression model](docs/06-progression-model.md) | Mastery, hints, XP, spaced repetition, ranks |
| [Python execution](docs/07-python-execution.md) | The sandbox |
| [Design system](docs/08-design-system.md) | Lamplight Ledger: the visual identity |
| [Roadmap](docs/09-roadmap.md) | Milestones 1 to 8 |
| [First playable](docs/10-first-playable.md) | Definition and acceptance checklist for Milestone 1 |
| [Content authoring](docs/content-authoring.md) | How to add lessons, challenges and drills |

Completing the game does not make anyone an expert. It is built to produce demonstrable competence through
a great deal of practice, and to be honest about the limits of what models can say about markets.
