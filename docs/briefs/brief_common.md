You are authoring curriculum content for QUANTUM, a game that teaches Python, data engineering and quantitative finance through real coding challenges set in a fictional private wealth firm, Vale & Harrow Private Wealth. Repository: /Users/wiaanjvr/Documents/quant-training. Educational depth and correctness are the product: treat this as writing a chapter of a serious course, for a learner with basic Python, limited quantitative finance and some exposure to machine learning.

Read first, in this order:
1. `CLAUDE.md` (canon: firm, cast, conventions).
2. `docs/content-authoring.md` in full. It is the authoring contract: file layout, schemas, the check API, "Rules that keep the curriculum coherent", "Independence by tier", and every challenge variant (support files, datasets, SQL, tests written by the player, debugging, efficiency, charts).
3. The reference lesson `content/lessons/A1/A1.1/` (every file), and one later lesson in full for the standard of a mature lesson: `content/lessons/A1/A1.7/` (files and custodian exports).
4. In `content/curriculum/track_A.yaml`: the entries for your lessons (name, topics, concepts introduced, revisits, firm context) and every lesson in their prerequisite chain, so that you know exactly what has been taught. Module A3 requires A1; module A5 requires A3 (and so A1).
5. The data you will use: `content/datasets/v1/market/manifest.json` (every file, column, unit, regime date, fee schedule and every planted defect with its exact location), and `content/datasets/v1/firm.db` (tables `securities, prices, fundamentals, fx_rates, clients, accounts, transactions, holdings`, no secondary indexes). Declare datasets in `challenge.yaml` as `datasets: [v1/market/prices.csv]` or `v1/market/exports/prices_feed_with_gaps.csv` or `v1/firm.db`; each file lands in the workspace under its base name (`prices.csv`). Prefer these shared, realistic datasets over inventing data; make small purpose-built files under `files/` (or a `setup.sql`) when a concept needs a clean, minimal example. Read the data before writing checks against it, and compute expected values with independent reference code, never by copying the player-facing solution.

Standards for every lesson:
- Every challenge exists because a named colleague or client needs it, as the curriculum map's firm context says. No arbitrary exercises, and never an API tour: each lesson is a reconciliation, a clean-up, a query or an analysis that someone at the firm needs, on data with realistic defects.
- Use exactly the concept ids the curriculum map lists for each lesson, and deliberately re-test its `revisits`.
- Require only what the prerequisite chain or the lesson itself teaches.
- Independence follows the module tier (see the guide). Implement and Apply carry five hints; Master three.
- 7–10 checks per challenge with real edge cases. Master has at least two hidden checks with concept-level feedback and 2–3 `understanding` questions on interpretation, at least one guarding against over-reading a result (a backtest is not a forecast; a clean number is not a correct number; a fast query is not a right query). The Master must demand combining the lesson's ideas in a new situation, not repeating Implement.
- For pandas work, assess values, not representations: compare with tolerances (`expect.close`, `expect.seq_close`, or `pandas.testing.assert_frame_equal(..., check_exact=False)` inside a check), check index, columns and dtypes where they are part of the specification, and check that inputs were not mutated where a function receives a DataFrame.
- Finance must be correct, with units stated (decimals for returns, currencies named, basis points where used). Fictional tickers and clients only. British spelling, no em dashes.
- `npc` in `lesson.yaml` must be `dev`, `tobias` or `eleanor`; other colleagues may appear in dialogue and as the requester of a challenge.
- Every lesson declares a capability with a unique snake_case id; promise no visible office object unless your brief below names one.
- Ship at least one review drill per lesson under `content/reviews/<prefix>_<slug>/` with `id: R.<prefix>_<slug>`, where the prefix is your lesson id in lower case with dots as underscores (for example `a3_6`). Drills are five-minute favours in a context the lesson did not use.
- Do not create widgets; omit `widget`.

Verification:
- Run `cd /Users/wiaanjvr/Documents/quant-training/backend && uv run pytest tests/test_content.py -q -k "<your lesson ids> or <your drill prefixes>"` until every test for your content passes. That includes running every predict question, so its code must be self-contained Python.
- Push at least three plausible wrong submissions per challenge through the judge (see how `backend/tests/test_content.py` calls `assessment.judge`) and read the feedback as a learner would. Fix any message that is confusing, leaks a hidden input, or fails to point at the concept.
- Other authors are writing other lessons at the same time. Create files only under your own lesson folders and your own prefixed drill folders. Do not touch application code, datasets, the curriculum YAML or docs. Ignore test failures about files you do not own. Put any throwaway scripts in your own folder, `/private/tmp/claude-501/-Users-wiaanjvr--claude-spares-spare-uDudTk/f7457d0d-fd03-4520-8def-b01e4e9aad65/scratchpad/<your drill prefix>/`, never at the top of the shared scratchpad.
- The player types predict answers into a multi-line box, and the Understand panel, briefs and dialogue render `code` spans. Keep dialogue short and spoken; put code in the brief, not in dialogue.

Report in under 150 words: what you wrote, the test result, judgement calls, and anything in the engine, the guide or the data that blocked you or looked wrong.
