"""Play every authored lesson through the HTTP API, in prerequisite order, with the reference answers.

    cd backend && uv run python ../tools/playthrough.py [--url http://127.0.0.1:8765] [--name "Playthrough"]

Proves end to end that each lesson can be accepted, completed stage by stage and mastered, and that
mastery opens the next lessons. Leaves a save with everything authored mastered.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.content.loader import ContentStore  # noqa: E402


# Player-facing text has pound signs, euro signs and dashes; a Windows console or redirected pipe defaults to cp1252.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--name", default="Playthrough")
    parser.add_argument("--stop-before", default=None, help="leave this lesson available, unplayed")
    args = parser.parse_args()
    base = args.url.rstrip("/") + "/api"

    def call(method: str, path: str, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(base + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"} if data else {})
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read())

    store = ContentStore()
    state = call("POST", "/profiles", {"name": args.name})
    pid = state["profile"]["id"]
    call("POST", f"/profiles/{pid}/flags", {"key": "intro", "value": True})
    failures: list[str] = []
    played: list[str] = []
    started = time.perf_counter()

    while True:
        state = call("GET", f"/profiles/{pid}/state")
        available = [lid for lid, info in state["lessons"].items()
                     if info["status"] in ("available", "active") and lid not in failures and lid != args.stop_before]
        if not available:
            break
        lesson_id = sorted(available, key=lambda l: (l.split(".")[0], [int(p) if p.isdigit() else 0 for p in l.replace("B", "90.").replace("P", "80.").split(".")[1:]]))[0]
        lesson = store.lessons[lesson_id]
        try:
            call("POST", f"/profiles/{pid}/lessons/{lesson_id}/accept")
            if lesson.questions:
                for question in lesson.questions:
                    reply = call("POST", f"/profiles/{pid}/lessons/{lesson_id}/answer",
                                 {"question_id": question.id, "answer": question.answer})
                    if not reply["correct"]:
                        raise AssertionError(f"concept check {question.id}: the answer key is not accepted")
            else:
                call("POST", f"/profiles/{pid}/lessons/{lesson_id}/understand/complete")
            if lesson.explore is not None:
                call("POST", f"/profiles/{pid}/lessons/{lesson_id}/explore/skip")
            for stage in lesson.stages:
                if stage.kind != "challenge":
                    continue
                challenge = lesson.challenges[stage.id]
                reply = call("POST", f"/profiles/{pid}/challenges/{challenge.id}/submit", {"code": challenge.solution})
                if not reply["report"]["passed"]:
                    failed = [c["id"] for c in reply["report"]["checks"] if not c["passed"]]
                    raise AssertionError(f"{challenge.id}: reference solution failed {failed or reply['report']['execution']['error']}")
                for question in challenge.understanding:
                    answer = call("POST", f"/profiles/{pid}/challenges/{challenge.id}/answer",
                                  {"question_id": question.id, "answer": question.answer})
                    if not answer["correct"]:
                        raise AssertionError(f"{challenge.id} {question.id}: the answer key is not accepted")
            status = call("GET", f"/profiles/{pid}/state")["lessons"][lesson_id]["status"]
            if status != "mastered":
                raise AssertionError(f"finished every stage but the lesson is {status}")
            played.append(lesson_id)
            print(f"  mastered {lesson_id:6} {lesson.title}", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append(lesson_id)
            print(f"  FAILED   {lesson_id:6} {exc}", flush=True)

    # Firm stages: every completed stage is signed off by the Managing Partner, as a player would.
    state = call("GET", f"/profiles/{pid}/state")
    for stage in state.get("stages", []):
        if stage["complete"] and not stage["signed_off"]:
            call("POST", f"/profiles/{pid}/stages/{stage['id']}/sign-off")
            print(f"  signed off stage {stage['id']} {stage['name']}", flush=True)

    state = call("GET", f"/profiles/{pid}/state")
    for stage in state.get("stages", []):
        if any(m["mastered"] for m in stage["modules"]) or stage["complete"]:
            missing = [m["id"] for m in stage["modules"] if not m["mastered"]] + [c["id"] for c in stage["capstones"] if not c["done"]]
            print(f"stage {stage['id']} {stage['name']}: {'signed off' if stage['signed_off'] else 'open'}"
                  + (f", still to master: {missing}" if missing else ""))
    unreached = sorted(l for l, info in state["lessons"].items() if info["status"] == "locked")
    print(f"\nsave {pid} '{args.name}': {len(played)} lessons mastered in {time.perf_counter() - started:.0f}s, "
          f"{state['profile']['xp']} XP, rank {state['profile']['rank']['name']}, stage {state['profile']['stage']['name']}")
    print(f"capabilities: {[c['id'] for c in state['capabilities']]}")
    print(f"modules mastered: {[m for m, info in state['modules'].items() if info['mastered']]}")
    if unreached:
        print(f"authored but never unlocked: {unreached}")
    if failures:
        print(f"FAILED: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
