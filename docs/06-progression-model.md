# QUANTUM: Progression Model

**Read with:** [Game design](01-game-design.md) · [Curriculum architecture](02-curriculum-architecture.md) · [Curriculum map](03-curriculum-map.md) · [Database schema](05-database-schema.md)

All numbers on this page come from `content/curriculum/meta.yaml` (`rules`, `ranks`, `stages`). Changing them there rebalances the game without a code change. Section 10 states which parts are implemented at Milestone 1.

## 1. The principle

Progress in QUANTUM is a claim about what the player can do. The engine therefore tracks two separate things and never confuses them:

| Quantity | Measures | Unlocks content? |
|---|---|---|
| **Mastery** | Evidence that a concept, lesson or module can be done independently | Yes. It is the only thing that does. |
| **XP** | Volume and quality of work done | No. It fills the bar inside a rank. |

Hint use, attempts and time spent are recorded alongside both and are visible to the player, but are a third thing again: a record of how the evidence was obtained.

## 2. Concept states

The smallest unit of progress is the concept (`py.float_precision`, `fin.simple_return`). A concept is introduced by exactly one lesson and may be revisited by many.

```mermaid
stateDiagram-v2
    [*] --> new
    new --> introduced: Understand completed in the lesson that introduces it
    introduced --> practised: Implement or Apply passed on a challenge tagged with it
    practised --> mastered: Master passed with no solution reveal, interpretation questions correct
    mastered --> mastered: review passed (interval lengthens)

    state "weak flag (overlay on any state)" as weak
    introduced --> weak: 3 failed submissions on its checks
    practised --> weak: hint level 4 or 5 used
    mastered --> weak: review failed
    weak --> [*]: cleared by passing a drill on the concept unassisted
```

| Transition | Evidence required |
|---|---|
| `new → introduced` | The lesson's Understand stage is complete: every concept check answered correctly. |
| `introduced → practised` | An Implement or Apply challenge tagged with the concept is passed. |
| `practised → mastered` | A Master challenge tagged with the concept is passed without a solution reveal, and its interpretation questions are answered correctly. |
| Weak flag set | Any of: a review drill on the concept is failed; 3 failed submissions in which a check tagged with the concept fails (`weak_after_failed_submissions`); hint level 4 or above revealed on a challenge tagged with it (`weak_after_hint_level`). |
| Weak flag cleared | A review drill covering the concept is passed with no hints. |

The weak flag is an overlay, not a demotion. A mastered concept that goes weak stays mastered for unlocking purposes, but it goes to the front of the review queue, it is marked on the skill tree, and it blocks rank promotion until cleared (section 4.4).

## 3. Lessons

A lesson's five stages are taken in order; each opens when the previous one is complete.

| Stage | Complete when | Effect on concepts |
|---|---|---|
| Understand | Concept checks all correct (retries allowed and counted) | Introduced |
| Explore | Experiments detected as done | None |
| Implement | Required checks pass | Practised |
| Apply | Required checks pass | Practised |
| Master | Required checks (including hidden) pass, no solution reveal, interpretation questions correct | Mastered |

**Lesson mastered** = Master passed without a solution reveal + understanding questions correct.

A lesson unlocks when its module is unlocked and the lessons it requires are mastered. By default a lesson requires the previous lesson in its module; a lesson may list different requirements in the track file.

## 4. Gates

### 4.1 Modules

- **Unlocked** when every module in its `requires` list is mastered (the module graph in `CLAUDE.md` and the track files) and its location is open.
- **Mastered** when all of its lessons are mastered and its boss challenges are passed.

Bosses follow Master rules: hidden checks, hints capped at level 3, no reveal before passing.

### 4.2 Stages

Stages describe the firm, and the module graph, not the stage number, decides what the player may study. This keeps pacing flexible: a player strong in mathematics can be deep into Stage 2 modules while finishing Stage 1.

- A stage **begins** when the first of its modules is unlocked. Rooms whose `opens_stage` is that stage open then.
- A stage is **complete** when all of its modules **and its capstones** (the capstones whose `stage` in `projects.yaml` is that stage) are mastered. The engine announces it once (`stage_complete`), and the objective line sends the player to the Boardroom.
- Eleanor then **signs it off**: talking to her plays the stage's `sign_off` dialogue from `meta.yaml` (or a short default) and records the sign-off (`POST /profiles/{id}/stages/{stage}/sign-off`, `rules.xp.stage_sign_off`, 250 XP). Sign-off is a scene, not a test, and it never locks or unlocks content.

| Stage | Name | Modules that must be mastered | Builds delivered |
|---|---|---|---|
| 1 | Establishing the foundation | A1, A3, A5, C1, C2, C3 | Basic stock screener; Financial data ingestion script; Company financial analysis tool |
| 2 | Quantitative research | A2, A4, B1, B2, B3, B4, C4, C6, C8 | Return analysis; Factor analysis; Portfolio analytics; Risk dashboard |
| 3 | Machine learning | D1, D2, D3, D4, D5, D6, D9 | Stock classification models; Financial anomaly detection; Volatility models; Market regime detection |
| 4 | Portfolio intelligence | B5, C5, C7 | Portfolio optimiser; Risk engine; Rebalancing engine; Portfolio attribution system |
| 5 | AI research | D7, D8, E1, E2, E3, E4, E6 | Financial document extraction; Research RAG system; AI company analyst; Earnings call intelligence system |
| 6 | Production infrastructure | E5, F1, F2, F3, F4, F5 | AWS data pipelines; SageMaker ML pipelines; Production APIs; Monitoring systems; Automated research workflows |
| 7 | Investment technology platform | none of its own; begins when CAP12 unlocks | Integrated quantitative investment intelligence platform |

### 4.3 Ranks

Ranks are the difficulty tiers. Promotion requires the gate, never XP alone.

| Tier | Rank | Default brief mode | Gate: modules mastered | Gate: capstones delivered |
|---|---|---|---|---|
| 1 | Apprentice | guided | none | none |
| 2 | Junior Analyst | scaffolded | A1, A3, A5, C1, C2, C3 | CAP01, CAP02 |
| 3 | Quantitative Analyst | specified | A2, B1, B2, B3, B4, C4, C6, C8 | CAP03 |
| 4 | Senior Quantitative Engineer | open | A4, B5, C5, C7, D1, D2, D3, D4, D5, D6, D9, E1, E2, E3, E4 | CAP04, CAP05, CAP06, CAP07, CAP08, CAP09 |
| 5 | Principal Quantitative Architect | defended | D7, D8, E5, E6, F1, F2, F3, F4, F5 | CAP10, CAP11, CAP12 |

Gates are cumulative: a rank also requires every lower rank.

### 4.4 Promotion

When a gate is met, Eleanor asks to see the player in the boardroom. Promotion is granted if no concept in the gate's modules carries a weak flag; otherwise she names the weak areas and the corresponding favours go to the front of the queue. Promotion changes the title on the HUD, the default brief mode of new work, and how colleagues address requests. It does not hand out content.

## 5. XP

| Event | XP |
|---|---|
| Understand complete | 10 |
| Explore complete | 10 |
| Implement passed | 30 |
| Apply passed | 40 |
| Master passed | 60 |
| Boss passed | 150 |
| Capstone passed | 450, shared equally between its parts |
| Stage signed off | 250 |
| Review drill passed | 10 |

A fully unassisted lesson pays 150 XP. XP for a stage is awarded once, on first completion; replays and resubmissions pay nothing. Failed attempts cost nothing.

**Why XP unlocks nothing.** If XP opened content, the cheapest route forward would be the easiest work: replaying solved challenges, leaning on hints, grinding drills. The route we want to be cheapest is understanding the next thing. XP therefore does one job: it makes effort visible. The bar inside a rank fills against `rank_xp` thresholds (0, 2,500, 9,000, 22,000, 45,000). If the bar fills before the gate is met, it stays full and reads "Gate outstanding", with the missing modules and capstones listed. If the gate is met before the bar fills, promotion goes ahead anyway.

## 6. Hint economics

Hints exist so that being stuck is never terminal. They are priced so that using them is a considered choice and never a trap.

| Hints revealed | 0 | 1 | 2 | 3 | 4 | 5 | Solution revealed |
|---|---|---|---|---|---|---|---|
| Share of challenge XP | 100% | 90% | 80% | 70% | 60% | 50% | 25% |
| Implement (30) | 30 | 27 | 24 | 21 | 18 | 15 | 7.5 |
| Apply (40) | 40 | 36 | 32 | 28 | 24 | 20 | 10 |
| Master (60) | 60 | 54 | 48 | 42 | not available | not available | not available |

Rules:

- Levels are revealed in order, one at a time. The cost is 10% per level (`hint_xp_penalty`) with a floor of 50% (`hint_xp_floor`).
- The solution can be revealed only after 3 failed attempts (`reveal_after_failed_attempts`) and an explicit confirmation. A challenge passed after a reveal pays 25% (`revealed_solution_xp`) and counts as practised, never mastered.
- Master and boss challenges stop at level 3 (`master_max_hint_level`) and offer no reveal before passing. After passing, the reference solution is shown for comparison.
- Hints never block progress and never reduce mastery directly. Their effect on mastery is through the weak flag: reaching level 4 marks the challenge's concepts weak, which schedules a drill.
- Hint use per challenge and per concept is stored and shown on the skill tree, separate from mastery.

## 7. The weak-concept detector

The detector turns struggle into a plan instead of a penalty.

| Signal | Threshold | Why it indicates weakness |
|---|---|---|
| Failed review drill | 1 | The concept was not retained |
| Failed submissions on checks tagged with the concept | 3 | The concept, not a typo, is the obstacle |
| Hint level revealed on a challenge tagged with the concept | 4 or 5 | The approach had to be given |

When a concept goes weak:

1. It is marked on the skill tree and in the Firm panel under "Needs revision".
2. A drill covering it is scheduled as due now, ahead of ordinary reviews.
3. Its review interval is reset to the first step.
4. The lesson's Understand and Explore stages are offered again from the drill's failure screen.

Passing a drill on the concept without hints clears the flag. Because every check carries a concept tag, the detector also drives which hidden-check feedback the player sees and which earlier lesson is linked from it.

## 8. Spaced repetition

**Schedule.** When a concept becomes mastered it enters the review queue with its first review due in 1 day. Intervals are 1, 3, 7, 16, 35 and 75 days (`review_intervals_days`).

| Outcome | Effect |
|---|---|
| Pass | Move to the next interval; +10 XP. After 75 days the concept stays on a 75-day maintenance cycle. |
| Fail | Interval resets to 1 day; weak flag set; the error tutor and the linked lesson stages are offered. |
| Not attempted | The review stays due. Nothing is lost and nothing expires. |

**How drills are chosen.** A drill is a three to five minute challenge in `content/reviews/` that declares the concepts it exercises, in a context different from the lesson that taught them.

1. Collect concepts that are due.
2. Order them: weak first, then most overdue, then oldest mastery.
3. For each, pick a drill that covers it, preferring one that covers several due concepts at once and one the player has seen least recently.
4. Offer at most **five** drills a day. The remainder roll over. (This cap is a proposed `review_daily_cap` rule; it is not yet in `meta.yaml`.)

A due concept with no drill of its own does not enter the queue; it is kept current through interleaving credit (below). Every lesson from Milestone 2 onward ships at least one drill, so this is the exception. Resitting a lesson's Master as a review remains a possible later addition.

**Delivery.** Drills arrive in the fiction as favours: a marker over Dev or another colleague, and an entry under "Favours" in the work queue. They are never mandatory before other work, with one exception: promotion requires weak flags to be cleared.

**Interleaving credit.** Lessons list the earlier concepts they deliberately re-test in `revisits`. Passing an independent assessment (a Master or a boss part) with no hints counts for every mastered concept it revisits: a review that is due is recorded as passed and its interval lengthens; one that is not yet due is pushed back by its current interval. A player who keeps moving forward is therefore not buried in favours for material they are plainly using. (Implemented in Milestone 2.)

## 9. The independence ladder

The brief tells the player less as their tier rises. This is the game's main difficulty curve, and it matters more than the difficulty of any individual algorithm.

| Mode | Tier | The brief gives | The brief withholds | Deliverable | Assessed by |
|---|---|---|---|---|---|
| guided | 1 | Exact task, function signature, worked example | Nothing essential | A function | Visible and hidden checks |
| scaffolded | 2 | Task and interface | The method | Functions or a small module | Checks, including efficiency and quality |
| specified | 3 | Business problem and acceptance specification | Interface design, method, which tools | An analysis with stated findings | Checks on results, interpretation questions |
| open | 4 | Business problem only | Methodology, data preparation, validation design | Implementation and research report | Hidden criteria, validation audits, explanation rubric |
| defended | 5 | A mandate and constraints | Everything else | A deployed system and a defence of its design | Hidden criteria, operational checks, defence rubric |

The same subject at each rung:

**guided (early game).**
> Use pandas to calculate the average monthly return of these five companies.

The function name, the input dataframe and an example of the expected output are given.

**scaffolded.**
> Write `rank_by_fcf_yield(companies)` so that Tobias can see the ten companies with the highest free-cash-flow yield. The input and return types are fixed. How you compute and rank is up to you; some companies have no reported free cash flow.

**specified (intermediate game).**
> Analyse the relationship between company valuation multiples and subsequent stock returns. Identify statistically significant relationships.

Accompanied by an acceptance specification (which universe, which horizon, what must be reported), but no method.

**open (advanced game).**
> The investment committee wants a factor-based stock selection model. Design the methodology, acquire and process the data, engineer features, implement the model, validate it without look-ahead bias and produce an investment research report.

**defended (expert game).**
> Design and deploy a production-grade quantitative research platform that integrates financial data, fundamental analysis, ML-based signals, portfolio optimisation and an AI research assistant. Defend your architectural and methodological decisions.

What else changes with tier:

| | Tiers 1 and 2 | Tier 3 | Tiers 4 and 5 |
|---|---|---|---|
| Starter code | Signature and skeleton, thinning within each lesson | Empty file | Empty workspace |
| Hints | Reach pseudocode and partial code | Mostly conceptual; code only for tooling | Methodological; levels 4 and 5 are design skeletons, not code |
| Code review notes | Advisory at tier 1, counted from tier 2 | Counted | Counted, with tests and structure required |
| Interpretation | Multiple choice and numeric | Short structured findings | Written report or defence against a rubric |
| Within a lesson | Implement is guided, Apply gives less, Master gives only the request and acceptance criteria | Same pattern, one rung higher | Same pattern, one rung higher |

Even at tier 1 the Master stage is one rung above the lesson's default: the player always finishes a lesson with less help than they started it.

## 10. Flexible pacing

- **No timers and no expiry.** Nothing is lost by stopping mid-lesson; drafts and stage progress are saved.
- **Module graph, not a fixed path.** Any module whose prerequisites are mastered is available, across tracks.
- **Placement checks (fast-track).** The Understand concept checks double as a placement test. A player who answers every one correctly at the first attempt is offered a fast-track: Explore, Implement and Apply are marked as skipped, pay no XP, and remain open to revisit; the lesson is still not mastered until the independent assessment and its interpretation questions are passed. One wrong first answer closes the fast-track for that lesson. **Nothing tests out of Master.**
- **Optional advanced challenges.** Lessons may carry stretch challenges that pay XP and count as reviews but gate nothing.
- **Revision on demand.** Any completed stage can be replayed from the archive, and any concept can be drilled from the skill tree.

## 11. Worked example: one player's first three sessions

**Session 1 (day 1, about an hour).** New profile. Dev explains that month-end returns are off by a few cents and hands over the ticket for A1.1.

| Stage | What happens | XP |
|---|---|---|
| Understand | One predict-the-output check wrong first time, right on retry | 10 |
| Explore | Experiments done in the playground and compounding widget | 10 |
| Implement | First submission returns a percentage where a decimal is expected; the player reveals hint 1 and passes | 27 |
| Apply | Passes first time | 40 |
| Master | A hidden edge check fails with concept feedback; second submission passes; interpretation questions correct | 60 |

Total 147 XP. A1.1 is mastered, its concepts are mastered and due for review tomorrow, a second monitor appears on the desk, and A1.2 unlocks.

**Session 2 (day 2).** Dev has two favours covering the A1.1 concepts. Both pass (+20 XP); those concepts move to the 3-day interval. The player then takes A1.2: Understand 10, Explore 10, Implement 30, Apply with two hints 32, and a Master that fails three times on checks tagged `py.string_methods` before passing for the full 60. Session total 162 XP, running total 309. A1.2 is mastered, but `py.string_methods` is flagged weak and a drill on it is due immediately.

**Session 3 (day 6).** Three favours are waiting, the weak concept first. The string-methods drill fails: its interval resets to one day, the flag stays, and the tutor offers the A1.2 playground, which the player reopens. The other two drills pass (+20 XP) and the A1.1 concepts move to 7 days. In A1.3 the player takes Implement to hint level 4 (18 XP, and that challenge's concepts are flagged weak), passes Apply unaided (40) and passes Master with two hints (48). With Understand and Explore the lesson pays 126 XP; session total 146, running total 455.

After three sessions the HUD shows Apprentice with 455 of 2,500 XP. More usefully, the skill tree shows three lessons mastered, two areas needing revision with drills queued, and exactly what stands between the player and the next room.

## 12. Implementation status

| Element | Milestone 1 | Later |
|---|---|---|
| Concept states and weak flags | Implemented | |
| Lesson gates within A1 | Implemented | |
| XP and hint economics | Implemented | |
| Spaced repetition with drills | Implemented, with a development control to advance the clock | Interleaving credit implemented in Milestone 2; Master resits not scheduled |
| Module and stage gates | Shown on the skill tree and plaques | Enforced as modules ship (Milestone 2 onward); stage completion and Eleanor's sign-off implemented in Milestone 3 |
| Capstones | | Playable from Milestone 3: authored as `kind: capstone` lessons under `content/lessons/CAP/`, locked until the modules in their `requires` are mastered |
| Rank promotion | Rank shown; gate displayed | Promotion fires when the gate's modules and capstones are mastered and no gate concept is weak (first reachable when CAP01 and CAP02 ship) |
| Placement checks | | Implemented in Milestone 2 as fast-track: every concept check right at the first attempt lets the player skip Explore, Implement and Apply for no XP and go straight to Master |
| Open and defended briefs, written explanations | | Milestones 4 to 8 |
