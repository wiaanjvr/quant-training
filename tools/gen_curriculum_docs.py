"""Generate docs/03-curriculum-map.md from content/curriculum/*.yaml.

    cd backend && uv run python ../tools/gen_curriculum_docs.py

The curriculum data is the single source of truth; this document is a rendering of it and
should never be edited by hand.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.content.loader import ContentStore  # noqa: E402


# Player-facing text has pound signs, euro signs and dashes; a Windows console or redirected pipe defaults to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    store = ContentStore()
    meta = store.meta
    ranks = {r["tier"]: r["name"] for r in meta["ranks"]}
    stages = {s["id"]: s for s in meta["stages"]}
    locations = {l["id"]: l["name"] for l in meta["locations"]}
    tracks = meta["tracks"]
    modules = list(store.modules.values())
    lesson_total = sum(len(m.lessons) for m in modules)
    out: list[str] = []
    add = out.append

    add("# QUANTUM: Curriculum Map and Skill Tree")
    add("")
    add("> Generated from `content/curriculum/` by `tools/gen_curriculum_docs.py`. Do not edit by hand.")
    add("> For the reasoning behind the sequence, read [Curriculum architecture](02-curriculum-architecture.md).")
    add("")
    add(
        f"**{len(tracks)} tracks · {len(modules)} modules · {lesson_total} lessons "
        f"({sum(1 for m in modules for l in m.lessons if l.kind == 'boss')} bosses, "
        f"{sum(1 for m in modules for l in m.lessons if l.kind == 'project')} firm-build projects) · "
        f"{len(store.concepts):,} concepts · {len(store.capstones)} capstones.** "
        f"Authored and playable today: {len(store.lessons)} lessons, {len(store.challenges)} graded challenges and drills."
    )
    add("")

    add("## 1. Skill tree: module dependency graph")
    add("")
    add("An arrow means \"must be mastered before\". Modules open on mastery of their prerequisites, never on XP.")
    add("")
    add("```mermaid")
    add("flowchart TD")
    for track in tracks:
        add(f"  subgraph {track['id']}[\"Track {track['id']}: {track['name']}\"]")
        for module in modules:
            if module.track == track["id"]:
                add(f"    {module.id}[\"{module.id} {module.name}\"]")
        add("  end")
    for module in modules:
        for required in module.requires:
            add(f"  {required} --> {module.id}")
    for track in tracks:
        add(f"  style {track['id']} fill:#11151C,stroke:{track['colour']},color:#E9E3D5")
    add("```")
    add("")

    add("## 2. Modules by firm stage")
    add("")
    add("| Stage | Name | Modules | The firm builds |")
    add("|---|---|---|---|")
    for stage in meta["stages"]:
        add(f"| {stage['id']} | {stage['name']} | {', '.join(stage['modules']) or 'capstone only'} | {'; '.join(stage['builds'])} |")
    add("")

    add("## 3. Rank gates")
    add("")
    add("| Tier | Rank | Brief independence | Modules to master | Capstones |")
    add("|---|---|---|---|---|")
    for rank in meta["ranks"]:
        gate = rank.get("gate", {})
        add(
            f"| {rank['tier']} | {rank['name']} | {rank['independence']} | "
            f"{', '.join(gate.get('modules', [])) or 'none (starting rank)'} | {', '.join(gate.get('capstones', [])) or 'none'} |"
        )
    add("")

    add("## 4. Module index")
    add("")
    add("| Id | Module | Tier | Stage | Milestone | Requires | Lessons | Concepts |")
    add("|---|---|---|---|---|---|---|---|")
    for module in modules:
        add(
            f"| [{module.id}](#{module.id.lower()}-{module.name.lower().replace(' ', '-').replace(',', '')}) | {module.name} | "
            f"{module.tier} {ranks[module.tier]} | {module.stage} | {module.milestone} | {', '.join(module.requires) or 'none'} | "
            f"{len(module.lessons)} | {sum(len(l.concepts) for l in module.lessons)} |"
        )
    add("")

    add("## 5. Lessons")
    add("")
    add("Status: **playable** means authored with all five stages and passing the content tests; a number is the")
    add("development milestone in which the lesson is planned. ↺ lists earlier concepts a lesson deliberately re-tests.")
    for track in tracks:
        add("")
        add(f"### Track {track['id']}: {track['name']}")
        for module in modules:
            if module.track != track["id"]:
                continue
            add("")
            add(f"#### {module.id} {module.name}")
            add("")
            add(f"{module.summary}")
            add("")
            add(
                f"*Tier {module.tier} ({ranks[module.tier]}) · Stage {module.stage} ({stages[module.stage]['name']}) · "
                f"{locations.get(module.location, module.location)} · briefs: {module.independence} · "
                f"requires {', '.join(module.requires) or 'nothing'}*"
            )
            if module.outcome:
                add("")
                add(f"**Outcome.** {module.outcome}")
            add("")
            add("| Lesson | Kind | Firm context | Concepts introduced | ↺ | Status |")
            add("|---|---|---|---|---|---|")
            for lesson in module.lessons:
                status = "**playable**" if lesson.id in store.lessons else f"M{lesson.milestone or module.milestone}"
                concepts = ", ".join(lesson.concepts.values()) or "integrates earlier concepts"
                context = lesson.context.replace("|", "/")
                add(
                    f"| **{lesson.id}** {lesson.name} | {lesson.kind} | {context} | {concepts} | "
                    f"{len(lesson.revisits) or ''} | {status} |"
                )

    add("")
    add("## 6. Capstone projects")
    add("")
    add("| Id | Capstone | Stage | Tier | Independence | Requires | Later upgraded with |")
    add("|---|---|---|---|---|---|---|")
    for capstone in store.capstones.values():
        add(
            f"| {capstone.id} | {capstone.name} | {capstone.stage} | {capstone.tier} {ranks[capstone.tier]} | "
            f"{capstone.independence} | {', '.join(capstone.requires)} | {', '.join(capstone.improves_with) or ''} |"
        )
    for capstone in store.capstones.values():
        add("")
        add(f"### {capstone.id} {capstone.name}")
        add("")
        add(capstone.brief)
        if capstone.deliverables:
            add("")
            add("**Deliverables**")
            add("")
            out.extend(f"- {item}" for item in capstone.deliverables)
        if capstone.constraints:
            add("")
            add("**Constraints**")
            add("")
            out.extend(f"- {item}" for item in capstone.constraints)
        if capstone.assessed_on:
            add("")
            add("**Assessed on** (criteria are hidden from the player until submission)")
            add("")
            out.extend(f"- {item}" for item in capstone.assessed_on)

    target = ROOT / "docs" / "03-curriculum-map.md"
    target.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {target.relative_to(ROOT)}: {len(out)} lines, {lesson_total} lessons")


if __name__ == "__main__":
    main()
