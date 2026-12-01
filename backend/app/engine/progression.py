"""Progression: mastery, unlocks, XP, hints and spaced repetition.

The one rule everything else follows from: **mastery unlocks content, XP never does.**
XP is a record of work done and shapes the progress bar inside a rank. A lesson
opens when its prerequisites are *mastered*; a rank is granted when its module
and capstone gates are met.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import config
from app.content.loader import ContentStore
from app.content.models import Challenge, Lesson
from app.models import (
    Attempt,
    CapabilityUnlock,
    ChallengeProgress,
    ConceptMastery,
    Event,
    LessonProgress,
    Profile,
    utcnow,
)

STATE_ORDER = {"new": 0, "introduced": 1, "practised": 2, "mastered": 3}


class Game:
    """All progression logic for one profile inside one database session."""

    def __init__(self, session: Session, profile: Profile, store: ContentStore):
        self.session = session
        self.profile = profile
        self.store = store
        self.rules = store.rules
        self._lessons = {row.lesson_id: row for row in profile.lessons}
        self._challenges = {row.challenge_id: row for row in profile.challenges}
        self._concepts = {row.concept_id: row for row in profile.concepts}
        self.notices: list[dict] = []  # things worth celebrating in the UI after this request

    # ---- time ------------------------------------------------------------------------
    def now(self) -> datetime:
        return utcnow() + timedelta(days=self.profile.clock_offset_days or 0.0)

    # ---- rows ------------------------------------------------------------------------
    def lesson_row(self, lesson_id: str) -> LessonProgress:
        row = self._lessons.get(lesson_id)
        if row is None:
            row = LessonProgress(
                profile_id=self.profile.id, lesson_id=lesson_id, stages_done={}, answers={}, experiments=[]
            )
            self.profile.lessons.append(row)
            self._lessons[lesson_id] = row
        return row

    def challenge_row(self, challenge_id: str) -> ChallengeProgress:
        row = self._challenges.get(challenge_id)
        if row is None:
            row = ChallengeProgress(
                profile_id=self.profile.id,
                challenge_id=challenge_id,
                understanding={},
                submissions=0,
                failed_submissions=0,
                runs=0,
                hints_revealed=0,
                solution_revealed=False,
                best_score=0.0,
                xp_awarded=0,
                seconds_spent=0,
            )
            self.profile.challenges.append(row)
            self._challenges[challenge_id] = row
        return row

    def concept_row(self, concept_id: str) -> ConceptMastery:
        row = self._concepts.get(concept_id)
        if row is None:
            row = ConceptMastery(
                profile_id=self.profile.id,
                concept_id=concept_id,
                state="introduced",
                weak=False,
                passes=0,
                fails=0,
                max_hint_level=0,
                interval_index=0,
                reviews_passed=0,
                reviews_failed=0,
                first_seen_at=self.now(),
            )
            self.profile.concepts.append(row)
            self._concepts[concept_id] = row
        return row

    def log(self, kind: str, ref: str | None = None, xp: int = 0, **detail) -> None:
        self.profile.events.append(
            Event(profile_id=self.profile.id, kind=kind, ref=ref, xp=xp, detail=detail, created_at=self.now())
        )

    def award_xp(self, amount: int, kind: str, ref: str, **detail) -> int:
        if amount <= 0:
            return 0
        self.profile.xp = (self.profile.xp or 0) + amount
        self.log(kind, ref, xp=amount, **detail)
        return amount

    # ---- status ------------------------------------------------------------------------
    def lesson_mastered(self, lesson_id: str) -> bool:
        row = self._lessons.get(lesson_id)
        return bool(row and row.mastered_at)

    def module_mastered(self, module_id: str) -> bool:
        module = self.store.modules.get(module_id)
        if module is None or not module.lessons:
            return False
        return all(self.lesson_mastered(ref.id) for ref in module.lessons)

    def module_available(self, module_id: str) -> bool:
        module = self.store.modules.get(module_id)
        if module is None:
            return True  # authored content outside the map (tests, drafts) is never blocked by it
        return all(self.module_mastered(required) for required in module.requires)

    def lesson_status(self, lesson_id: str) -> str:
        """planned | locked | available | active | mastered"""
        if lesson_id not in self.store.lessons:
            return "planned"
        if self.lesson_mastered(lesson_id):
            return "mastered"
        module = self.store.module_of(lesson_id)
        if module is not None and not self.module_available(module.id):
            return "locked"
        capstone_requires = self.store.capstone_requires(lesson_id)
        if capstone_requires is not None and not all(self.module_mastered(m) for m in capstone_requires):
            return "locked"
        if not all(self.lesson_mastered(required) for required in self.store.lesson_prerequisites(lesson_id)):
            return "locked"
        row = self._lessons.get(lesson_id)
        return "active" if row and row.accepted_at else "available"

    def stage_done(self, lesson: Lesson, stage_id: str) -> bool:
        row = self._lessons.get(lesson.id)
        return bool(row and stage_id in (row.stages_done or {}))

    def stage_unlocked(self, lesson: Lesson, stage_id: str) -> bool:
        if self.lesson_status(lesson.id) not in ("active", "mastered"):
            return False
        for stage in lesson.stages:
            if stage.id == stage_id:
                return True
            if not self.stage_done(lesson, stage.id):
                return False
        return False

    def current_stage(self) -> dict:
        """The furthest stage the firm has begun. Stages do not lock modules: a stage begins when the
        first of its modules opens to the player, and completes when all of them are mastered."""
        stages = self.store.meta.get("stages", [])
        current = stages[0] if stages else {"id": 1, "name": ""}
        for stage in stages:
            begun = any(
                self.module_available(module_id)
                and any(ref.id in self.store.lessons for ref in self.store.modules[module_id].lessons)
                for module_id in stage.get("modules", [])
                if module_id in self.store.modules
            )
            if begun:
                current = stage
        return current

    # ---- lesson flow ------------------------------------------------------------------
    def accept_ticket(self, lesson: Lesson) -> None:
        if self.lesson_status(lesson.id) != "available":
            return
        row = self.lesson_row(lesson.id)
        row.accepted_at = self.now()
        self.log("ticket_accepted", lesson.id)

    def complete_stage(self, lesson: Lesson, stage_id: str) -> None:
        row = self.lesson_row(lesson.id)
        done = dict(row.stages_done or {})
        if stage_id in done:
            return
        done[stage_id] = self.now().isoformat()
        row.stages_done = done
        stage = next(s for s in lesson.stages if s.id == stage_id)
        if stage.kind == "understand":
            for concept_id in self.store.lesson_concepts(lesson.id):
                self.concept_row(concept_id)
            xp = self.award_xp(int(self.rules.get("xp", {}).get("understand", 10)), "stage", f"{lesson.id}.understand")
            self.notices.append({"kind": "stage", "lesson": lesson.id, "stage": stage_id, "xp": xp})
        elif stage.kind == "explore":
            xp = 0
            if not row.explore_skipped:
                xp = self.award_xp(int(self.rules.get("xp", {}).get("explore", 10)), "stage", f"{lesson.id}.explore")
            self.notices.append({"kind": "stage", "lesson": lesson.id, "stage": stage_id, "xp": xp})
        if all(s.id in done for s in lesson.stages):
            self._master_lesson(lesson, row)

    # ---- fast track ---------------------------------------------------------------------
    FAST_TRACK_STAGES = ("explore", "implement", "apply")

    def fast_track_status(self, lesson: Lesson) -> dict:
        """A learner who answers every concept check correctly at the first attempt may go straight
        to the independent assessment. Nothing lets anyone skip Master."""
        row = self._lessons.get(lesson.id)
        done = (row.stages_done or {}) if row else {}
        used = any(str(done.get(stage, "")).startswith("skipped") for stage in self.FAST_TRACK_STAGES)
        if lesson.kind != "lesson" or not lesson.questions:
            return {"eligible": False, "used": used, "reason": ""}
        if all(stage in done for stage in self.FAST_TRACK_STAGES):
            return {"eligible": False, "used": used, "reason": ""}
        if "understand" not in done:
            return {"eligible": False, "used": used, "reason": "Answer the concept checks first."}
        answers = (row.answers or {}) if row else {}
        first_time = all(answers.get(q.id, {}).get("tries") == 1 for q in lesson.questions)
        if not first_time:
            return {
                "eligible": False,
                "used": used,
                "reason": "Fast-track opens when every concept check is answered correctly at the first attempt.",
            }
        return {"eligible": True, "used": used, "reason": ""}

    def fast_track(self, lesson: Lesson) -> bool:
        if not self.fast_track_status(lesson)["eligible"]:
            return False
        row = self.lesson_row(lesson.id)
        done = dict(row.stages_done or {})
        stamp = f"skipped:{self.now().isoformat()}"
        for stage in self.FAST_TRACK_STAGES:
            done.setdefault(stage, stamp)
        row.stages_done = done
        self.log("fast_track", lesson.id)
        return True

    def _interleaving_credit(self, challenge: Challenge, row: ChallengeProgress) -> list[str]:
        """Passing an independent assessment unaided is evidence for the earlier concepts it deliberately
        re-tests: a due review is counted as passed, and one that is not yet due is pushed back."""
        if not challenge.independent or row.hints_revealed or row.solution_revealed:
            return []
        now = self.now()
        intervals = self.rules.get("review_intervals_days", [1, 3, 7, 16, 35, 75])
        credited = []
        for concept_id in challenge.revisits:
            concept = self._concepts.get(concept_id)
            if concept is None or concept.state != "mastered" or concept.due_at is None:
                continue
            if concept.due_at <= now:
                concept.interval_index = min((concept.interval_index or 0) + 1, len(intervals) - 1)
                concept.reviews_passed = (concept.reviews_passed or 0) + 1
                concept.weak = False
                concept.weak_reason = None
                concept.last_reviewed_at = now
            concept.due_at = max(concept.due_at, now + timedelta(days=intervals[concept.interval_index or 0]))
            credited.append(concept_id)
        if credited:
            self.log("interleaving_credit", challenge.id, concepts=credited)
        return credited

    def _master_lesson(self, lesson: Lesson, row: LessonProgress) -> None:
        if row.mastered_at:
            return
        now = self.now()
        row.mastered_at = now
        intervals = self.rules.get("review_intervals_days", [1, 3, 7, 16, 35, 75])
        mastered = []
        for concept_id in self.store.lesson_concepts(lesson.id):
            concept = self.concept_row(concept_id)
            if concept.state != "mastered":
                concept.state = "mastered"
                concept.mastered_at = now
                concept.interval_index = 0
                concept.due_at = now + timedelta(days=intervals[0])
                mastered.append(concept_id)
        self.log("lesson_mastered", lesson.id, concepts=mastered)
        self.notices.append(
            {
                "kind": "lesson_mastered",
                "lesson": lesson.id,
                "title": lesson.title,
                "concepts": [self.store.concept_name(c) for c in mastered],
            }
        )
        if lesson.capability and not any(c.capability_id == lesson.capability.id for c in self.profile.capabilities):
            self.profile.capabilities.append(
                CapabilityUnlock(
                    profile_id=self.profile.id,
                    capability_id=lesson.capability.id,
                    lesson_id=lesson.id,
                    unlocked_at=now,
                )
            )
            self.log("capability", lesson.capability.id, lesson=lesson.id)
            self.notices.append(
                {
                    "kind": "capability",
                    "id": lesson.capability.id,
                    "name": lesson.capability.name,
                    "description": lesson.capability.description,
                }
            )
        self._check_stages()
        self._check_promotion()

    # ---- firm stages ----------------------------------------------------------------------
    def stage_capstones(self, stage_id: int) -> list[str]:
        return [c.id for c in self.store.capstones.values() if c.stage == stage_id]

    def stage_complete(self, stage: dict) -> bool:
        """A firm stage is complete when every one of its modules and capstones is mastered."""
        modules = [m for m in stage.get("modules", []) if m in self.store.modules]
        capstones = self.stage_capstones(stage["id"])
        if not modules and not capstones:
            return False
        return all(self.module_mastered(m) for m in modules) and all(self.lesson_mastered(c) for c in capstones)

    def stage_signed_off(self, stage_id: int) -> bool:
        return any(e.kind == "stage_signed_off" and e.ref == str(stage_id) for e in self.profile.events)

    def _check_stages(self) -> None:
        """Announce, once, each stage whose work is now complete: the Managing Partner signs it off."""
        announced = {e.ref for e in self.profile.events if e.kind == "stage_complete"}
        for stage in self.store.meta.get("stages", []):
            if str(stage["id"]) in announced or not self.stage_complete(stage):
                continue
            self.log("stage_complete", str(stage["id"]))
            self.notices.append({"kind": "stage_complete", "stage": stage["id"], "name": stage.get("name", "")})

    def sign_off_stage(self, stage_id: int) -> dict:
        """Eleanor Vale signs off a completed stage. Returns the notice; raises ValueError if not ready."""
        stage = next((s for s in self.store.meta.get("stages", []) if s["id"] == stage_id), None)
        if stage is None:
            raise ValueError(f"There is no stage {stage_id}.")
        if self.stage_signed_off(stage_id):
            raise ValueError(f"Stage {stage_id} is already signed off.")
        if not self.stage_complete(stage):
            raise ValueError(f"Stage {stage_id} is not complete yet.")
        self.log("stage_signed_off", str(stage_id))
        xp = self.award_xp(int(self.rules.get("xp", {}).get("stage_sign_off", 250)), "stage_sign_off", str(stage_id))
        notice = {"kind": "stage_signed_off", "stage": stage_id, "name": stage.get("name", ""), "xp": xp}
        self.notices.append(notice)
        return notice

    def stages_state(self) -> list[dict]:
        store = self.store
        result = []
        for stage in store.meta.get("stages", []):
            modules = [m for m in stage.get("modules", []) if m in store.modules]
            result.append(
                {
                    "id": stage["id"],
                    "name": stage.get("name", ""),
                    "summary": stage.get("summary", ""),
                    "builds": stage.get("builds", []),
                    "modules": [
                        {"id": m, "name": store.modules[m].name, "mastered": self.module_mastered(m)} for m in modules
                    ],
                    "capstones": [
                        {
                            "id": c,
                            "name": store.capstones[c].name,
                            "done": self.lesson_mastered(c),
                            "authored": c in store.lessons,
                        }
                        for c in self.stage_capstones(stage["id"])
                    ],
                    "complete": self.stage_complete(stage),
                    "signed_off": self.stage_signed_off(stage["id"]),
                }
            )
        return result

    def _check_promotion(self) -> None:
        ranks = self.store.meta.get("ranks", [])
        for rank in ranks:
            if rank["tier"] != (self.profile.rank_tier or 1) + 1:
                continue
            gate = rank.get("gate", {})
            modules_ok = all(self.module_mastered(m) for m in gate.get("modules", []))
            capstones_ok = all(self.lesson_mastered(c) for c in gate.get("capstones", []))
            # A promotion is withheld while any concept from the gate's modules is flagged weak:
            # the reviews for those concepts come first.
            gate_modules = set(gate.get("modules", []))
            weak = any(
                row.weak and self.store.concepts.get(concept_id, {}).get("module") in gate_modules
                for concept_id, row in self._concepts.items()
            )
            if modules_ok and capstones_ok and not weak:
                self.profile.rank_tier = rank["tier"]
                self.log("promotion", rank["id"])
                self.notices.append({"kind": "promotion", "rank": rank["name"]})
                self._check_promotion()

    # ---- hints ------------------------------------------------------------------------
    def hint_cap(self, challenge: Challenge) -> int:
        cap = len(challenge.hints)
        if challenge.independent:
            cap = min(cap, int(self.rules.get("master_max_hint_level", 3)))
        return cap

    def reveal_hint(self, challenge: Challenge) -> tuple[int, str] | None:
        row = self.challenge_row(challenge.id)
        if row.hints_revealed >= self.hint_cap(challenge):
            return None
        row.hints_revealed += 1
        level = row.hints_revealed
        for concept_id in challenge.concepts:
            concept = self.concept_row(concept_id)
            concept.max_hint_level = max(concept.max_hint_level or 0, level)
            if level >= int(self.rules.get("weak_after_hint_level", 4)) and not row.passed_at:
                concept.weak = True
                concept.weak_reason = "Needed detailed hints"
        self.log("hint", challenge.id, level=level)
        return level, challenge.hints[level - 1]

    def can_reveal_solution(self, challenge: Challenge) -> tuple[bool, str]:
        row = self.challenge_row(challenge.id)
        if row.passed_at:
            return True, "passed"
        if challenge.independent:
            return False, "Independent assessments have no solution reveal. The reference solution opens once you pass."
        needed = int(self.rules.get("reveal_after_failed_attempts", 3))
        if row.failed_submissions < needed:
            remaining = needed - row.failed_submissions
            return False, f"Available after {remaining} more failed submission{'s' if remaining != 1 else ''}."
        return True, "earned"

    def reveal_solution(self, challenge: Challenge) -> str | None:
        allowed, _ = self.can_reveal_solution(challenge)
        if not allowed:
            return None
        row = self.challenge_row(challenge.id)
        if not row.passed_at and not row.solution_revealed:
            row.solution_revealed = True
            for concept_id in challenge.concepts:
                concept = self.concept_row(concept_id)
                concept.weak = True
                concept.weak_reason = "Solution was revealed"
            self.log("solution_revealed", challenge.id)
        return challenge.solution

    def xp_factor(self, row: ChallengeProgress) -> float:
        if row.solution_revealed:
            return float(self.rules.get("revealed_solution_xp", 0.25))
        penalty = float(self.rules.get("hint_xp_penalty", 0.10)) * (row.hints_revealed or 0)
        return max(float(self.rules.get("hint_xp_floor", 0.5)), 1.0 - penalty)

    # ---- submissions ------------------------------------------------------------------
    def record_submission(
        self,
        challenge: Challenge,
        code: str,
        passed: bool,
        score: float,
        status: str,
        error_type: str | None,
        results: dict,
        duration_ms: float,
    ) -> dict:
        """Persist an attempt and update every piece of state that depends on it."""
        row = self.challenge_row(challenge.id)
        first_failure_this_round = not passed and row.failed_submissions == 0
        row.submissions += 1
        row.draft = code
        row.best_score = max(row.best_score or 0.0, score)
        if not passed:
            row.failed_submissions += 1
        self.profile.attempts.append(
            Attempt(
                profile_id=self.profile.id,
                challenge_id=challenge.id,
                created_at=self.now(),
                code=code,
                passed=passed,
                score=score,
                status=status,
                error_type=error_type,
                results=results,
                duration_ms=duration_ms,
            )
        )
        self._record_evidence(challenge, results.get("checks") or [], passed)

        outcome = {"xp": 0, "first_pass": False, "stage_complete": False, "review": None, "credited": []}
        is_review = challenge.stage == "review"

        if is_review:
            outcome["review"] = self._record_review(challenge, row, passed, first_failure_this_round)
            if passed:
                outcome["xp"] = outcome["review"]["xp"]
            return outcome

        if passed and not row.passed_at:
            row.passed_at = self.now()
            row.passed_code = code
            row.submissions_to_pass = row.submissions
            row.hints_at_pass = row.hints_revealed
            base = self.store.xp_for(challenge)
            xp = round(base * self.xp_factor(row))
            row.xp_awarded = self.award_xp(xp, "challenge", challenge.id, base=base, hints=row.hints_revealed)
            outcome["xp"] = row.xp_awarded
            outcome["first_pass"] = True
            outcome["credited"] = [self.store.concept_name(c) for c in self._interleaving_credit(challenge, row)]
            for concept_id in challenge.concepts:
                concept = self.concept_row(concept_id)
                if STATE_ORDER[concept.state] < STATE_ORDER["practised"]:
                    concept.state = "practised"
            if not challenge.understanding:
                outcome["stage_complete"] = self._complete_challenge_stage(challenge)
        elif passed:
            row.passed_code = code
        return outcome

    def _complete_challenge_stage(self, challenge: Challenge) -> bool:
        lesson = self.store.lessons.get(challenge.lesson_id or "")
        if lesson is None:
            return False
        self.complete_stage(lesson, challenge.stage)
        return True

    def _record_evidence(self, challenge: Challenge, checks: list[dict], passed: bool) -> None:
        failed_concepts = {c["concept"] for c in checks if c.get("concept") and not c["passed"]}
        passed_concepts = {c["concept"] for c in checks if c.get("concept") and c["passed"]} - failed_concepts
        if not checks and not passed:
            failed_concepts = set(challenge.concepts[:1])  # the code did not run at all
        threshold = int(self.rules.get("weak_after_failed_submissions", 3))
        for concept_id in failed_concepts:
            concept = self.concept_row(concept_id)
            concept.fails = (concept.fails or 0) + 1
            if concept.fails >= threshold and concept.fails > (concept.passes or 0):
                concept.weak = True
                concept.weak_reason = "Repeated failed checks"
        for concept_id in passed_concepts:
            concept = self.concept_row(concept_id)
            concept.passes = (concept.passes or 0) + 1

    # ---- understanding questions ----------------------------------------------------------
    def record_answer(self, bucket: dict, question_id: str, correct: bool) -> dict:
        entry = dict(bucket.get(question_id) or {"correct": False, "tries": 0})
        if not entry["correct"]:
            entry["tries"] += 1
            entry["correct"] = correct
        updated = dict(bucket)
        updated[question_id] = entry
        return updated

    def finish_understanding(self, challenge: Challenge) -> bool:
        row = self.challenge_row(challenge.id)
        if row.understanding_done_at or not row.passed_at:
            return False
        if all((row.understanding or {}).get(q.id, {}).get("correct") for q in challenge.understanding):
            row.understanding_done_at = self.now()
            wrong = sum(max(0, v.get("tries", 1) - 1) for v in (row.understanding or {}).values())
            if wrong:
                self.log("understanding_retries", challenge.id, wrong=wrong)
            return self._complete_challenge_stage(challenge)
        return False

    # ---- spaced repetition -------------------------------------------------------------
    def due_reviews(self) -> list[dict]:
        """Drills that are due now, weakest and most overdue first, one drill per group of concepts."""
        now = self.now()
        due = [
            c
            for c in self._concepts.values()
            if c.state == "mastered" and c.due_at is not None and c.due_at <= now and self.store.drills_for(c.concept_id)
        ]
        due.sort(key=lambda c: (not c.weak, c.due_at))
        cap = int(self.rules.get("review_daily_cap", 5))
        done_today = self._reviews_done_since(now - timedelta(hours=20))
        chosen: dict[str, dict] = {}
        for concept in due:
            if any(concept.concept_id in entry["concepts"] for entry in chosen.values()):
                continue
            drills = self.store.drills_for(concept.concept_id)
            in_progress = [d for d in drills if (r := self._challenges.get(d.id)) and r.submissions and not r.passed_at]
            fresh = [d for d in drills if d.id != concept.last_drill_id] or drills
            drill = (in_progress or fresh)[0]
            if drill.id in chosen:
                continue
            if len(chosen) + done_today >= cap:
                break
            due_concepts = [c.concept_id for c in due if c.concept_id in drill.concepts]
            chosen[drill.id] = {
                "drill_id": drill.id,
                "title": drill.title,
                "npc": drill.npc,
                "concepts": due_concepts,
                "concept_names": [self.store.concept_name(c) for c in due_concepts],
                "weak": any(self._concepts[c].weak for c in due_concepts),
                "overdue_days": max(0, (now - min(self._concepts[c].due_at for c in due_concepts)).days),
            }
        return list(chosen.values())

    def _reviews_done_since(self, since: datetime) -> int:
        return sum(1 for e in self.profile.events if e.kind == "review" and e.created_at >= since)

    def _record_review(self, drill: Challenge, row: ChallengeProgress, passed: bool, first_failure: bool) -> dict:
        now = self.now()
        intervals = self.rules.get("review_intervals_days", [1, 3, 7, 16, 35, 75])
        due = [
            self._concepts[c]
            for c in drill.concepts
            if c in self._concepts and self._concepts[c].state == "mastered" and self._concepts[c].due_at
            and self._concepts[c].due_at <= now
        ]
        result = {"clean": False, "xp": 0, "concepts": [c.concept_id for c in due], "next_due_days": None}
        if not passed:
            if first_failure:
                for concept in due:
                    concept.reviews_failed = (concept.reviews_failed or 0) + 1
                    concept.interval_index = 0
                    concept.weak = True
                    concept.weak_reason = "Failed a review"
                self.log("review_failed", drill.id, concepts=result["concepts"])
            return result

        clean = row.failed_submissions == 0 and (row.hints_revealed or 0) == 0
        result["clean"] = clean
        for concept in due:
            if clean:
                concept.interval_index = min((concept.interval_index or 0) + 1, len(intervals) - 1)
                concept.reviews_passed = (concept.reviews_passed or 0) + 1
                concept.weak = False
                concept.weak_reason = None
            else:
                concept.interval_index = 0
                concept.weak = True
                concept.weak_reason = concept.weak_reason or "Needed help in a review"
            concept.due_at = now + timedelta(days=intervals[concept.interval_index])
            concept.last_reviewed_at = now
            concept.last_drill_id = drill.id
            result["next_due_days"] = intervals[concept.interval_index]
        if due:
            xp = int(self.rules.get("xp", {}).get("review", 10)) if clean else 0
            self.profile.xp = (self.profile.xp or 0) + xp
            self.log("review", drill.id, xp=xp, clean=clean, concepts=result["concepts"])
            result["xp"] = xp
        # A drill is reusable: clear its round so the next review starts fresh.
        row.submissions = 0
        row.failed_submissions = 0
        row.hints_revealed = 0
        row.passed_at = None
        row.draft = None
        return result

    # ---- time tracking ---------------------------------------------------------------
    def heartbeat(self, seconds: int, lesson_id: str | None, challenge_id: str | None) -> None:
        seconds = max(0, min(int(seconds), 120))
        self.profile.seconds_played = (self.profile.seconds_played or 0) + seconds
        self.profile.last_played_at = utcnow()
        if lesson_id and lesson_id in self.store.lessons:
            row = self.lesson_row(lesson_id)
            row.seconds_spent = (row.seconds_spent or 0) + seconds
        if challenge_id and challenge_id in self.store.challenges:
            row = self.challenge_row(challenge_id)
            row.seconds_spent = (row.seconds_spent or 0) + seconds

    # ---- state for the client -----------------------------------------------------------
    def state(self) -> dict:
        store = self.store
        ranks = store.meta.get("ranks", [])
        tier = self.profile.rank_tier or 1
        rank = next((r for r in ranks if r["tier"] == tier), {"tier": 1, "id": "apprentice", "name": "Apprentice"})
        next_rank = next((r for r in ranks if r["tier"] == tier + 1), None)
        thresholds = self.rules.get("rank_xp", [0])
        floor = thresholds[tier - 1] if tier - 1 < len(thresholds) else thresholds[-1]
        ceiling = thresholds[tier] if tier < len(thresholds) else None

        lessons = {}
        for lesson in store.lessons.values():
            row = self._lessons.get(lesson.id)
            status = self.lesson_status(lesson.id)
            stages = {}
            for stage in lesson.stages:
                stages[stage.id] = {
                    "done": self.stage_done(lesson, stage.id),
                    "unlocked": self.stage_unlocked(lesson, stage.id),
                }
            lessons[lesson.id] = {
                "status": status,
                "stages": stages,
                "mastered_at": row.mastered_at.isoformat() if row and row.mastered_at else None,
                "seconds_spent": row.seconds_spent if row else 0,
            }

        challenges = {}
        for challenge_id, row in self._challenges.items():
            challenge = store.challenges.get(challenge_id)
            challenges[challenge_id] = {
                "passed": bool(row.passed_at),
                "submissions": row.submissions,
                "failed_submissions": row.failed_submissions,
                "hints_revealed": row.hints_revealed,
                "solution_revealed": row.solution_revealed,
                "best_score": row.best_score,
                "xp_awarded": row.xp_awarded,
                "understanding_done": bool(row.understanding_done_at)
                or bool(row.passed_at and challenge and not challenge.understanding),
                "submissions_to_pass": row.submissions_to_pass,
            }

        concepts = {}
        for concept_id, row in self._concepts.items():
            concepts[concept_id] = {
                "name": store.concept_name(concept_id),
                "state": row.state,
                "weak": bool(row.weak),
                "weak_reason": row.weak_reason,
                "due_at": row.due_at.isoformat() if row.due_at else None,
                "interval_index": row.interval_index,
                "reviews_passed": row.reviews_passed,
                "reviews_failed": row.reviews_failed,
                "max_hint_level": row.max_hint_level,
            }

        modules = {}
        for module in store.modules.values():
            authored = [ref.id for ref in module.lessons if ref.id in store.lessons]
            modules[module.id] = {
                "mastered": self.module_mastered(module.id),
                "available": self.module_available(module.id),
                "lessons_total": len(module.lessons),
                "lessons_authored": len(authored),
                "lessons_mastered": sum(1 for ref in module.lessons if self.lesson_mastered(ref.id)),
            }

        gate = None
        if next_rank:
            gate = {
                "id": next_rank["id"],
                "name": next_rank["name"],
                "modules": [
                    {
                        "id": m,
                        "name": store.modules[m].name if m in store.modules else m,
                        "mastered": self.module_mastered(m),
                    }
                    for m in next_rank.get("gate", {}).get("modules", [])
                ],
                "capstones": [
                    {
                        "id": c,
                        "name": store.capstones[c].name if c in store.capstones else c,
                        "done": self.lesson_mastered(c),
                    }
                    for c in next_rank.get("gate", {}).get("capstones", [])
                ],
            }

        capability_defs = {
            l.capability.id: l.capability for l in store.lessons.values() if l.capability is not None
        }
        capabilities = []
        for unlock in sorted(self.profile.capabilities, key=lambda c: c.unlocked_at):
            definition = capability_defs.get(unlock.capability_id)
            capabilities.append(
                {
                    "id": unlock.capability_id,
                    "name": definition.name if definition else unlock.capability_id,
                    "description": definition.description if definition else "",
                    "lesson_id": unlock.lesson_id,
                }
            )

        stage = self.current_stage()
        return {
            "profile": {
                "id": self.profile.id,
                "name": self.profile.name,
                "xp": self.profile.xp or 0,
                "rank": {"tier": rank["tier"], "id": rank["id"], "name": rank["name"]},
                "rank_xp_floor": floor,
                "rank_xp_ceiling": ceiling,
                "next_rank": gate,
                "stage": {"id": stage.get("id"), "name": stage.get("name"), "summary": stage.get("summary", "")},
                "seconds_played": self.profile.seconds_played or 0,
                "world": {"x": self.profile.world_x, "y": self.profile.world_y},
                "flags": self.profile.flags or {},
                "settings": self.profile.settings or {},
                "clock_offset_days": self.profile.clock_offset_days or 0.0,
                "debug": config.DEBUG,
            },
            "lessons": lessons,
            "challenges": challenges,
            "concepts": concepts,
            "modules": modules,
            "stages": self.stages_state(),
            "capabilities": capabilities,
            "reviews": self.due_reviews(),
            "stats": {
                "lessons_mastered": sum(1 for l in lessons.values() if l["status"] == "mastered"),
                "challenges_passed": sum(1 for c in challenges.values() if c["passed"]),
                "hints_used": sum(1 for e in self.profile.events if e.kind == "hint"),
                "concepts_mastered": sum(1 for c in concepts.values() if c["state"] == "mastered"),
                "concepts_weak": sum(1 for c in concepts.values() if c["weak"]),
                "reviews_passed": sum(1 for e in self.profile.events if e.kind == "review" and e.detail.get("clean")),
                "attempts": len(self.profile.attempts),
            },
            "notices": self.notices,
        }
