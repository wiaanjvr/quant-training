"""Assessment: turn one execution into a judgement the player can learn from.

A submission is judged on more than "did it run":

    correctness   does it do what the brief asks
    edge          does it survive the inputs real data will throw at it
    numerical     is it right to the precision finance needs
    efficiency    does it scale
    quality       would a colleague be happy to maintain it (review notes)
    understanding can the player interpret what they built (questions after a pass)
"""

from __future__ import annotations

from app.content.loader import ContentStore
from app.content.models import Challenge, Question
from app.engine import error_tutor, quality
from app.engine.executor import ExecutionResult, Executor, Job, Limits

WEIGHTS = {"correctness": 0.50, "edge": 0.20, "numerical": 0.15, "efficiency": 0.05, "quality": 0.10}
CATEGORY_LABELS = {
    "correctness": "Correctness",
    "edge": "Edge cases",
    "numerical": "Numerical accuracy",
    "efficiency": "Efficiency",
    "quality": "Code quality",
}


def limits_for(challenge: Challenge | None) -> Limits:
    if challenge is None or not challenge.limits:
        return Limits()
    base = Limits()
    values = {name: challenge.limits.get(name, getattr(base, name)) for name in base.__dataclass_fields__}
    values["cpu_s"] = int(values["cpu_s"])
    values["memory_mb"] = int(values["memory_mb"])
    values["output_chars"] = int(values["output_chars"])
    values["file_mb"] = int(values["file_mb"])
    return Limits(**values)


def dataset_files(store: ContentStore, challenge: Challenge | None) -> dict:
    files = {}
    for name in (challenge.datasets if challenge else []):
        source = store.root / "datasets" / name
        if source.exists():
            files[source.name] = source
    return files


def grade_question(question: Question, answer) -> bool:
    if question.type == "mcq":
        try:
            return int(answer) == int(question.answer)
        except (TypeError, ValueError):
            return False
    if question.type == "numeric":
        try:
            value = float(str(answer).replace(",", "").replace("%", "").strip())
        except (TypeError, ValueError):
            return False
        return abs(value - float(question.answer)) <= question.tolerance
    # predict: the exact text Python would print, ignoring surrounding whitespace on each line
    def normalise(text) -> list[str]:
        return [line.strip() for line in str(text).strip().splitlines()]

    return normalise(answer) == normalise(question.answer)


def public_question(question: Question) -> dict:
    return {
        "id": question.id,
        "type": question.type,
        "prompt": question.prompt,
        "code": question.code,
        "options": question.options,
        "concept": question.concept,
    }


def score_checks(checks: list[dict], notes: list[dict]) -> tuple[float, dict]:
    """Weighted score in [0, 1] and a per-category breakdown."""
    categories: dict[str, dict] = {}
    for item in checks:
        entry = categories.setdefault(
            item["category"], {"label": CATEGORY_LABELS.get(item["category"], item["category"]), "earned": 0, "total": 0}
        )
        entry["total"] += item.get("points", 1)
        if item["passed"]:
            entry["earned"] += item.get("points", 1)
    if checks:
        # review notes feed the quality category alongside any explicit quality checks
        entry = categories.setdefault("quality", {"label": CATEGORY_LABELS["quality"], "earned": 0, "total": 0})
        entry["total"] += 4
        entry["earned"] += max(0, 4 - len(notes))
    weight_sum = sum(WEIGHTS.get(name, 0.05) for name in categories) or 1.0
    score = 0.0
    for name, entry in categories.items():
        entry["ratio"] = entry["earned"] / entry["total"] if entry["total"] else 1.0
        score += WEIGHTS.get(name, 0.05) * entry["ratio"]
    return round(score / weight_sum, 4), categories


def judge(store: ContentStore, executor: Executor, challenge: Challenge, code: str) -> dict:
    """Run a submission against a challenge's checks and assemble the full report."""
    result: ExecutionResult = executor.run(
        Job(
            code=code,
            checks=challenge.checks_source,
            files=dataset_files(store, challenge),
            limits=limits_for(challenge),
        )
    )
    checks = result.checks or []
    notes = quality.review(code, challenge.quality)
    ran = result.status == "ok" and result.checks is not None and not result.checks_error
    required_ok = ran and all(c["passed"] for c in checks) and bool(checks)
    if challenge.quality.get("required") and notes:
        required_ok = False
    score, categories = score_checks(checks, notes) if ran else (0.0, {})

    return {
        "passed": required_ok,
        "score": score,
        "categories": categories,
        "checks": checks,
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["passed"]),
        "review_notes": notes,
        "execution": execution_payload(result, code),
        "internal_error": result.checks_error,
    }


def execution_payload(result: ExecutionResult, code: str) -> dict:
    return {
        "status": result.status,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "stdout_truncated": result.stdout_truncated,
        "error": result.error,
        "explanation": error_tutor.explain(result.error, code),
        "variables": result.variables,
        "figures": result.figures,
        "duration_ms": result.duration_ms,
        "sandbox": result.sandbox,
    }
