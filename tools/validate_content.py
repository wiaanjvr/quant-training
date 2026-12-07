"""Validate everything under content/ and report problems.

    cd backend && uv run python ../tools/validate_content.py

Structural validation only (ids, references, required files). Whether each reference solution
passes its own checks is proved by `uv run pytest tests/test_content.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.content.loader import ContentStore  # noqa: E402


# Player-facing text has pound signs, euro signs and dashes; a Windows console or redirected pipe defaults to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    store = ContentStore()
    modules = store.modules
    introduced_at: dict[str, tuple[str, int]] = {}
    for module in modules.values():
        for index, lesson in enumerate(module.lessons):
            for concept_id in lesson.concepts:
                introduced_at[concept_id] = (module.id, index)

    def ancestors(module_id: str, seen: set[str] | None = None) -> set[str]:
        seen = seen if seen is not None else set()
        for required in modules[module_id].requires:
            if required in modules and required not in seen:
                seen.add(required)
                ancestors(required, seen)
        return seen

    problems = list(store.problems)
    for module in modules.values():
        upstream = ancestors(module.id)
        if module.id in upstream:
            problems.append(f"module {module.id} is part of a dependency cycle")
        for index, lesson in enumerate(module.lessons):
            for concept_id in lesson.revisits:
                origin = introduced_at.get(concept_id)
                if origin is None:
                    problems.append(f"{lesson.id} revisits unknown concept {concept_id}")
                elif not (origin[0] in upstream or (origin[0] == module.id and origin[1] < index)):
                    problems.append(f"{lesson.id} revisits {concept_id} before it has been introduced ({origin[0]})")
    for rank in store.meta.get("ranks", []):
        for module_id in rank.get("gate", {}).get("modules", []):
            if module_id not in modules:
                problems.append(f"rank {rank['id']} gates on unknown module {module_id}")
        for capstone_id in rank.get("gate", {}).get("capstones", []):
            if capstone_id not in store.capstones:
                problems.append(f"rank {rank['id']} gates on unknown capstone {capstone_id}")
    for capstone in store.capstones.values():
        for module_id in capstone.requires:
            if module_id not in modules:
                problems.append(f"capstone {capstone.id} requires unknown module {module_id}")

    # A misspelt dataset is skipped silently at run time, so catch it here.
    datasets = store.root / "datasets"
    for challenge in store.challenges.values():
        for name in challenge.datasets:
            if not (datasets / name).is_file():
                problems.append(f"{challenge.id} declares dataset {name}, which does not exist under content/datasets/")
    for lesson in store.lessons.values():
        explore = getattr(lesson, "explore", None)
        for name in getattr(explore, "datasets", None) or []:
            if not (datasets / name).is_file():
                problems.append(f"{lesson.id} (explore) declares dataset {name}, which does not exist under content/datasets/")

    lessons = sum(len(m.lessons) for m in modules.values())
    print(
        f"{len(modules)} modules, {lessons} lessons mapped, {len(store.concepts)} concepts, "
        f"{len(store.capstones)} capstones; {len(store.lessons)} lessons authored, "
        f"{len(store.challenges)} challenges and drills."
    )
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("No problems found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
