"""Typeset every piece of Markdown in the authored content the way the client does, and report problems.

    cd backend && uv run python ../tools/check_maths.py [lesson-or-drill-prefix ...]

Reports maths that KaTeX cannot typeset, and inline maths that reads like prose: almost always money
written with a dollar sign ($100 and $200 becomes one formula). Write amounts as USD 100.
Exit status 1 when anything is found.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "backend"))

from app.content.loader import ContentStore  # noqa: E402


def texts(store: ContentStore, prefixes: list[str]) -> list[dict]:
    wanted = lambda ident: not prefixes or any(ident.startswith(p) for p in prefixes)
    out = []

    def add(where: str, text: str | None) -> None:
        if text and text.strip():
            out.append({"where": where, "text": text})

    for lesson in store.lessons.values():
        if not wanted(lesson.id):
            continue
        add(f"{lesson.id} understand.md", lesson.understand)
        add(f"{lesson.id} ticket", lesson.ticket.summary)
        for line in [*lesson.ticket.dialog, *lesson.debrief]:
            add(f"{lesson.id} dialogue", line.text)
        if lesson.explore:
            add(f"{lesson.id} explore intro", lesson.explore.intro)
            for e in lesson.explore.experiments:
                add(f"{lesson.id} experiment {e.id}", f"{e.prompt}\n\n{e.insight}")
        for q in lesson.questions:
            add(f"{lesson.id} question {q.id}", "\n\n".join([q.prompt, *(q.options or []), q.explain]))
    for challenge in store.challenges.values():
        if not wanted(challenge.id) and not wanted(challenge.id.removeprefix("R.")):
            continue
        add(f"{challenge.id} brief", challenge.brief)
        add(f"{challenge.id} acceptance", "\n".join(challenge.acceptance))
        add(f"{challenge.id} debrief", challenge.debrief)
        for level, hint in enumerate(challenge.hints, start=1):
            add(f"{challenge.id} hint {level}", hint)
        for q in challenge.understanding:
            add(f"{challenge.id} question {q.id}", "\n\n".join([q.prompt, *(q.options or []), q.explain]))
    return out


# Player-facing text has pound signs, euro signs and dashes; a Windows console or redirected pipe defaults to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    store = ContentStore()
    items = texts(store, sys.argv[1:])
    result = subprocess.run(
        ["node", "scripts/check-maths.mjs"], cwd=REPO / "frontend", input=json.dumps(items), capture_output=True, text=True, encoding="utf-8", check=False
    )
    if result.returncode != 0:
        print(result.stderr)
        return 2
    report = json.loads(result.stdout)
    for problem in report["problems"]:
        print(f"{problem['where']}: {problem['kind']}: {problem['tex'][:120]}")
    print(f"{report['items']} texts, {report['maths']} formulas, {len(report['problems'])} problems")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
