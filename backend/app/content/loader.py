"""Loads the curriculum from ``content/`` and answers questions about it.

Nothing in the game engine hard-codes a lesson. Adding content means adding files
(see docs/content-authoring.md); the store picks them up on the next start.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import yaml

from app import config
from app.content.models import (
    Capability,
    Capstone,
    Challenge,
    Explore,
    Lesson,
    LessonRef,
    Module,
    Question,
    StageDef,
    Ticket,
)

STANDARD_STAGES = [
    ("understand", "understand", "Understand"),
    ("explore", "explore", "Explore"),
    ("implement", "challenge", "Implement"),
    ("apply", "challenge", "Apply"),
    ("master", "challenge", "Master"),
]


def _read_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _first_text(folder: Path, stem: str) -> str:
    """Starter, solution and playground files are .py for Python work and .sql for SQL work."""
    for suffix in (".py", ".sql"):
        path = folder / f"{stem}{suffix}"
        if path.exists():
            return path.read_text(encoding="utf-8")
    return ""


def _support_files(folder: Path) -> dict[str, str]:
    """Files under ``files/`` are copied into the run workspace beside the player's code."""
    root = folder / "files"
    if not root.is_dir():
        return {}
    return {
        str(path.relative_to(root)): str(path)
        for path in sorted(root.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
    }


class ContentStore:
    def __init__(self, root: Path = config.CONTENT_DIR):
        self.root = Path(root)
        self.meta: dict[str, Any] = {}
        self.modules: dict[str, Module] = {}
        self.lesson_refs: dict[str, LessonRef] = {}
        self.lesson_module: dict[str, str] = {}
        self.capstones: dict[str, Capstone] = {}
        self.lessons: dict[str, Lesson] = {}
        self.challenges: dict[str, Challenge] = {}
        self.reviews: dict[str, Challenge] = {}
        self.concepts: dict[str, dict[str, str]] = {}  # id -> {name, lesson, module}
        self.problems: list[str] = []
        self._load()

    # ---- loading -----------------------------------------------------------------
    def _load(self) -> None:
        curriculum = self.root / "curriculum"
        self.meta = _read_yaml(curriculum / "meta.yaml")
        for path in sorted(curriculum.glob("track_*.yaml")):
            try:
                data = _read_yaml(path) or {}
                track = data.get("track", path.stem.split("_")[-1])
                parsed = [Module(**raw, track=track) for raw in data.get("modules", [])]
            except Exception as exc:  # noqa: BLE001 - a broken track file must not take the game down
                self.problems.append(f"{path.name}: {type(exc).__name__}: {str(exc)[:300]}")
                continue
            for module in parsed:
                self.modules[module.id] = module
                for ref in module.lessons:
                    self.lesson_refs[ref.id] = ref
                    self.lesson_module[ref.id] = module.id
                    for concept_id, name in ref.concepts.items():
                        if concept_id in self.concepts:
                            self.problems.append(f"concept {concept_id} introduced twice ({ref.id})")
                        self.concepts[concept_id] = {"name": name, "lesson": ref.id, "module": module.id}
        projects = curriculum / "projects.yaml"
        if projects.exists():
            for raw in (_read_yaml(projects) or {}).get("capstones", []):
                capstone = Capstone(**raw)
                self.capstones[capstone.id] = capstone

        lessons_root = self.root / "lessons"
        if lessons_root.exists():
            for lesson_file in sorted(lessons_root.glob("*/*/lesson.yaml")):
                try:
                    lesson = self._load_lesson(lesson_file)
                except Exception as exc:  # noqa: BLE001 - report, do not take the game down
                    self.problems.append(f"{lesson_file.parent.name}: {type(exc).__name__}: {exc}")
                    continue
                self.lessons[lesson.id] = lesson
                for challenge in lesson.challenges.values():
                    self.challenges[challenge.id] = challenge

        reviews_root = self.root / "reviews"
        if reviews_root.exists():
            for challenge_file in sorted(reviews_root.glob("*/challenge.yaml")):
                try:
                    drill = self._load_challenge(challenge_file.parent, lesson_id=None, stage="review")
                except Exception as exc:  # noqa: BLE001
                    self.problems.append(f"review {challenge_file.parent.name}: {type(exc).__name__}: {exc}")
                    continue
                self.reviews[drill.id] = drill
                self.challenges[drill.id] = drill

        self._validate()

    def _load_challenge(self, folder: Path, lesson_id: str | None, stage: str) -> Challenge:
        raw = _read_yaml(folder / "challenge.yaml")
        raw.setdefault("stage", stage)
        raw["lesson_id"] = lesson_id
        raw["starter"] = _first_text(folder, "starter")
        raw["solution"] = _first_text(folder, "solution")
        raw["checks_source"] = _read_text(folder / "checks.py")
        raw["files"] = _support_files(folder)
        raw["setup_sql"] = _read_text(folder / "setup.sql")
        if stage in ("master", "review") or stage.startswith("part"):
            raw.setdefault("independent", True)
        if stage == "review":
            raw.setdefault("type", "review")
        return Challenge(**raw)

    def _load_lesson(self, lesson_file: Path) -> Lesson:
        folder = lesson_file.parent
        raw = _read_yaml(lesson_file)
        lesson_id = raw["id"]
        kind = raw.get("kind", "lesson")
        module_id = raw.get("module") or folder.parent.name

        stages: list[StageDef] = []
        challenges: dict[str, Challenge] = {}
        explore = None
        questions = [Question(**q) for q in raw.get("questions", [])]

        if kind == "lesson":
            explore_raw = raw.get("explore") or {}
            explore = Explore(
                intro=explore_raw.get("intro", ""),
                widget=explore_raw.get("widget"),
                widget_params=explore_raw.get("widget_params", {}),
                starter=_first_text(folder, "explore"),
                experiments=explore_raw.get("experiments", []),
                checks_source=_read_text(folder / "explore_checks.py"),
                language=explore_raw.get("language", "python"),
                datasets=explore_raw.get("datasets", []),
                files=_support_files(folder),
                sandbox=explore_raw.get("sandbox", {}),
                setup_sql=_read_text(folder / "explore_setup.sql"),
            )
            for stage_id, stage_kind, label in STANDARD_STAGES:
                challenge_id = None
                if stage_kind == "challenge":
                    challenge = self._load_challenge(folder / stage_id, lesson_id, stage_id)
                    challenges[stage_id] = challenge
                    challenge_id = challenge.id
                stages.append(StageDef(id=stage_id, kind=stage_kind, label=label, challenge_id=challenge_id))
        else:
            # Boss and project lessons: a briefing followed by independently assessed parts.
            stages.append(StageDef(id="understand", kind="understand", label="Briefing"))
            for index, part in enumerate(raw.get("parts", []), start=1):
                stage_id = part["id"]
                challenge = self._load_challenge(folder / stage_id, lesson_id, stage_id)
                challenges[stage_id] = challenge
                stages.append(
                    StageDef(
                        id=stage_id,
                        kind="challenge",
                        label=part.get("label", f"Part {index}"),
                        challenge_id=challenge.id,
                    )
                )

        capability = raw.get("capability")
        return Lesson(
            id=lesson_id,
            module_id=module_id,
            kind=kind,
            title=raw["title"],
            npc=raw["npc"],
            location=raw.get("location", "quant_lab"),
            estimated_minutes=raw.get("estimated_minutes", 45),
            ticket=Ticket(**raw["ticket"]),
            understand=_read_text(folder / "understand.md"),
            questions=questions,
            explore=explore,
            stages=stages,
            challenges=challenges,
            capability=Capability(**capability) if capability else None,
            debrief=raw.get("debrief", []),
        )

    # ---- validation -----------------------------------------------------------------
    def _validate(self) -> None:
        for module in self.modules.values():
            for required in module.requires:
                if required not in self.modules:
                    self.problems.append(f"module {module.id} requires unknown module {required}")
        for lesson in self.lessons.values():
            if lesson.kind == "capstone" or lesson.id in self.capstones:
                if lesson.id not in self.capstones:
                    self.problems.append(f"capstone {lesson.id} is not declared in projects.yaml")
                elif lesson.kind != "capstone":
                    self.problems.append(f"{lesson.id} is a capstone in projects.yaml but its lesson.yaml says kind {lesson.kind}")
            elif self.modules and lesson.id not in self.lesson_refs:
                self.problems.append(f"authored lesson {lesson.id} is not declared in the curriculum map")
            experiments = {e.id for e in (lesson.explore.experiments if lesson.explore else [])}
            if experiments and not lesson.explore.checks_source:
                self.problems.append(f"{lesson.id}: explore experiments declared without explore_checks.py")
            for challenge in lesson.challenges.values():
                self._validate_challenge(challenge)
        for drill in self.reviews.values():
            self._validate_challenge(drill)
            if not drill.concepts:
                self.problems.append(f"review {drill.id} declares no concepts")

    def _validate_challenge(self, challenge: Challenge) -> None:
        if not challenge.solution.strip():
            self.problems.append(f"{challenge.id}: missing solution.py")
        if not challenge.checks_source.strip():
            self.problems.append(f"{challenge.id}: missing checks.py")
        if len(challenge.hints) < 3:
            self.problems.append(f"{challenge.id}: needs at least three hint levels")
        if self.concepts:
            for concept_id in [*challenge.concepts, *challenge.revisits]:
                if concept_id not in self.concepts:
                    self.problems.append(f"{challenge.id}: unknown concept {concept_id}")

    # ---- queries ---------------------------------------------------------------------
    @property
    def rules(self) -> dict[str, Any]:
        return self.meta.get("rules", {})

    def module_of(self, lesson_id: str) -> Module | None:
        module_id = self.lesson_module.get(lesson_id)
        if module_id is None and lesson_id in self.lessons:
            module_id = self.lessons[lesson_id].module_id
        return self.modules.get(module_id) if module_id else None

    def lesson_prerequisites(self, lesson_id: str) -> list[str]:
        """Lesson ids that must be mastered first. Default: the previous lesson in the module."""
        ref = self.lesson_refs.get(lesson_id)
        module = self.module_of(lesson_id)
        if ref is None or module is None:
            return []
        if ref.requires is not None:
            return list(ref.requires)
        ids = [l.id for l in module.lessons]
        index = ids.index(lesson_id)
        return [ids[index - 1]] if index > 0 else []

    def capstone_requires(self, lesson_id: str) -> list[str] | None:
        """Module ids a capstone needs mastered before it opens; None when the lesson is not a capstone."""
        capstone = self.capstones.get(lesson_id)
        return list(capstone.requires) if capstone else None

    def environment_of(self, lesson_id: str) -> str:
        """The workstation backdrop for a lesson: its module's, else its track's. A capstone takes the track
        of the most advanced module it requires (the last listed on a tie), unless projects.yaml names one."""
        tracks = {t["id"]: t for t in self.meta.get("tracks", [])}
        capstone = self.capstones.get(lesson_id)
        if capstone is not None:
            if capstone.environment:
                return capstone.environment
            required = [self.modules[m] for m in capstone.requires if m in self.modules]
            if not required:
                return "programming"
            lead = max(enumerate(required), key=lambda pair: (pair[1].tier, pair[0]))[1]
            return lead.environment or tracks.get(lead.track, {}).get("environment", "programming")
        module = self.module_of(lesson_id)
        if module is None:
            return "programming"
        return module.environment or tracks.get(module.track, {}).get("environment", "programming")

    def concept_name(self, concept_id: str) -> str:
        entry = self.concepts.get(concept_id)
        if entry:
            return entry["name"]
        return concept_id.split(".", 1)[-1].replace("_", " ").capitalize()

    def lesson_concepts(self, lesson_id: str) -> list[str]:
        """Concepts a lesson gives mastery evidence for: declared in the map, plus those its challenges tag."""
        found: list[str] = []
        ref = self.lesson_refs.get(lesson_id)
        if ref:
            found.extend(ref.concepts.keys())
        lesson = self.lessons.get(lesson_id)
        if lesson:
            for challenge in lesson.challenges.values():
                for concept_id in challenge.concepts:
                    if concept_id not in found:
                        found.append(concept_id)
        return found

    def drills_for(self, concept_id: str) -> list[Challenge]:
        return [d for d in self.reviews.values() if concept_id in d.concepts]

    def xp_for(self, challenge: Challenge) -> int:
        if challenge.xp is not None:
            return challenge.xp
        table = self.rules.get("xp", {})
        if challenge.stage.startswith("part"):
            lesson = self.lessons.get(challenge.lesson_id or "")
            if lesson is not None and lesson.kind == "capstone":
                parts = [stage.id for stage in lesson.stages if stage.kind == "challenge"] or [challenge.stage]
                total = int(table.get("capstone", 450))
                share = total // len(parts)
                # The last part takes the remainder, so that the parts add up to the capstone's XP exactly.
                return total - share * (len(parts) - 1) if challenge.stage == parts[-1] else share
            return int(table.get("boss", 150) // 3)
        return int(table.get(challenge.stage, 30))


_store: ContentStore | None = None
_lock = threading.Lock()


def get_store() -> ContentStore:
    global _store
    with _lock:
        if _store is None:
            _store = ContentStore()
        return _store


def reload_store() -> ContentStore:
    global _store
    with _lock:
        _store = ContentStore()
        return _store
