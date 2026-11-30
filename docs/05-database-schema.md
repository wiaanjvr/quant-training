# QUANTUM: Database Schema

**Read with:** [Technical architecture](04-technical-architecture.md) · [Progression model](06-progression-model.md)

Player state lives in SQLite at `backend/data/quantum.db` (WAL mode, foreign keys on). The schema is defined
in `backend/app/models.py` with SQLAlchemy 2 and created on start-up. Setting `QUANTUM_DATABASE_URL` moves it
to another database without code changes.

## 1. Design rules

1. **Content is never stored.** Rows hold content ids (`A1.1`, `A1.1.master`, `py.float_precision`) and
   outcomes. Briefs, checks and solutions stay in `content/`, so content can be fixed or extended without a
   migration, and a save file is small.
2. **A profile is a save slot.** Every other table hangs off `profiles` with `ON DELETE CASCADE`.
3. **Derived state is not stored.** Whether a lesson is locked, which stage is unlocked, the current firm
   stage and the review queue are computed from these rows and the content on every request.
4. **Evidence is kept.** Every submission is retained with its code and per-check outcomes, so the player
   can look back and the weak-concept detector has something to reason from.

## 2. Entity relationships

```mermaid
erDiagram
  profiles ||--o{ lesson_progress : has
  profiles ||--o{ challenge_progress : has
  profiles ||--o{ attempts : makes
  profiles ||--o{ concept_mastery : accumulates
  profiles ||--o{ capability_unlocks : builds
  profiles ||--o{ events : logs

  profiles {
    int id PK
    string name
    datetime created_at
    datetime last_played_at
    int xp
    int rank_tier
    int seconds_played
    float world_x
    float world_y
    float clock_offset_days
    json settings
    json flags
  }
  lesson_progress {
    int id PK
    int profile_id FK
    string lesson_id "content id"
    datetime accepted_at
    datetime mastered_at
    json stages_done "stage id to timestamp"
    json answers "question id to correct and tries"
    json experiments "experiment ids detected"
    text explore_code
    bool explore_skipped
    int seconds_spent
  }
  challenge_progress {
    int id PK
    int profile_id FK
    string challenge_id "content id"
    int submissions
    int failed_submissions
    int runs
    int hints_revealed
    bool solution_revealed
    datetime passed_at
    int submissions_to_pass
    int hints_at_pass
    float best_score
    int xp_awarded
    text draft
    text passed_code
    json understanding
    datetime understanding_done_at
    int seconds_spent
  }
  attempts {
    int id PK
    int profile_id FK
    string challenge_id
    datetime created_at
    text code
    bool passed
    float score
    string status
    string error_type
    json results "per-check outcomes, category scores"
    float duration_ms
  }
  concept_mastery {
    int id PK
    int profile_id FK
    string concept_id "content id"
    string state "introduced, practised, mastered"
    bool weak
    string weak_reason
    int passes
    int fails
    int max_hint_level
    datetime first_seen_at
    datetime mastered_at
    int interval_index
    datetime due_at
    int reviews_passed
    int reviews_failed
    datetime last_reviewed_at
    string last_drill_id
  }
  capability_unlocks {
    int id PK
    int profile_id FK
    string capability_id
    string lesson_id
    datetime unlocked_at
  }
  events {
    int id PK
    int profile_id FK
    datetime created_at
    string kind
    string ref
    int xp
    json detail
  }
```

## 3. Tables

### profiles

One row per save. `xp` and `rank_tier` are the only progression values stored directly; rank changes only
when a mastery gate is met. `world_x`, `world_y` restore the player's position in the office. `flags` records
one-off story beats (`intro`, `debrief:A1.1`). `clock_offset_days` supports the development control that
advances a save's clock to exercise spaced repetition; it is zero in normal play.

### lesson_progress

Unique on (`profile_id`, `lesson_id`). A row is created when a ticket is accepted. `stages_done` is the
record of the five stages (or a boss's briefing and parts); a lesson is mastered when every stage id is
present, at which point `mastered_at` is set. `answers` holds concept-check attempts for Understand,
`experiments` the experiments detected in Explore, and `explore_code` the playground's last contents.

### challenge_progress

Unique on (`profile_id`, `challenge_id`). Tracks effort and help separately from success: `submissions`,
`failed_submissions`, `runs`, `hints_revealed`, `solution_revealed`. The first pass fixes `passed_at`,
`submissions_to_pass`, `hints_at_pass` and `xp_awarded`. `draft` is the editor's autosaved contents;
`passed_code` is the latest passing submission, shown beside the reference solution. For a review drill the
effort counters are reset after each completed review, because a drill is reused.

### attempts

Append-only. One row per submission (not per Run). `results` stores each check's id, category, pass or fail
and message, plus category totals. `status` is the executor status (`ok`, `error`, `timeout`, `memory`,
`crashed`) and `error_type` the Python exception, if any.

### concept_mastery

Unique on (`profile_id`, `concept_id`). The learner model.

| Column | Meaning |
|---|---|
| `state` | `introduced` when the lesson's Understand stage is completed, `practised` when a challenge tagged with the concept is passed, `mastered` when the lesson is mastered |
| `weak`, `weak_reason` | Set by repeated failed checks, by hint level 4 or above, by a revealed solution, or by a failed review; cleared by a clean review pass |
| `passes`, `fails` | Submissions in which checks tagged with the concept passed or failed |
| `max_hint_level` | Deepest hint taken on any challenge that assesses the concept |
| `interval_index`, `due_at` | Position in the review interval ladder and the next due date |
| `reviews_passed`, `reviews_failed`, `last_reviewed_at`, `last_drill_id` | Review history; `last_drill_id` lets consecutive reviews use different drills |

### capability_unlocks

Unique on (`profile_id`, `capability_id`). What the firm can now do. The office renders an object for each.

### events

Append-only activity log: `ticket_accepted`, `stage`, `challenge`, `hint`, `solution_revealed`,
`lesson_mastered`, `capability`, `review`, `review_failed`, `understanding_retries`, `promotion`. XP awards
carry their amount, so XP can always be reconciled against this table.

## 4. Save files

`GET /api/profiles/{id}/export` serialises one profile and all of its rows (attempts capped at the latest
500) as JSON with `format: "quantum-save"` and a `version`. `POST /api/profiles/import` creates a new profile
from such a file. Because rows reference content by id, a save exported today loads against a later, larger
curriculum.

## 5. Planned additions

| Table | Purpose | Milestone |
|---|---|---|
| `project_workspaces` | Persistent multi-file workspaces for capstones and production challenges | 3 |
| `explanations` | Written explanations and research reports with rubric scores | 4 |
| `datasets_seen` | Which dataset versions and market environments a player has worked with | 4 |
| `users` | Authentication, if the game is ever hosted for more than one person | not scheduled |

Schema changes after Milestone 1 ship with Alembic migrations; until then the schema is created from the
models and a save can always be carried across with export and import.
