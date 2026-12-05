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

from pathlib import Path

from app.content.loader import ContentStore
from app.content.models import Challenge, Question
from app.engine import error_tutor, market_environments, quality
from app.engine.executor import ExecutionResult, Executor, Job, Limits
from app.engine.ml_lab import LeakageAuditor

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


def workspace_files(store: ContentStore, datasets: list[str], support: dict[str, str]) -> dict:
    """Everything a run finds in its workspace: declared datasets, then the challenge's own files."""
    files = {}
    for name in datasets:
        source = store.root / "datasets" / name
        if source.exists():
            files[source.name] = source
    for name, source in support.items():
        files[name] = Path(source)
    return files


def dataset_files(store: ContentStore, challenge: Challenge | None) -> dict:
    if challenge is None:
        return {}
    return workspace_files(store, challenge.datasets, challenge.files)


def database_for(files: dict) -> str | None:
    """The SQLite file a SQL challenge runs against: the first database among its workspace files."""
    return next((name for name in files if name.endswith((".db", ".sqlite"))), None)


def explore_job(store: ContentStore, explore, code: str) -> Job:
    """The job for a lesson's playground: its datasets and files, with experiment detection as checks."""
    files = workspace_files(store, explore.datasets, explore.files)
    return Job(
        code=code,
        checks=explore.checks_source or None,
        files=files,
        language=explore.language,
        database=database_for(files) if explore.language == "sql" else None,
        setup_sql=explore.setup_sql or None,
        allow_processes=bool(explore.sandbox.get("processes")),
        check_after_error=True,  # an experiment may be "make Python raise X": detect it from s.error
    )


def job_for(
    store: ContentStore,
    challenge: Challenge,
    code: str,
    with_checks: bool,
    environment: str | None = None,
) -> Job:
    files = dataset_files(store, challenge)
    if environment is not None:
        if not market_environments.supported(challenge):
            raise ValueError("This challenge has no standard market data to replace.")
        files.update(market_environments.source_files(store, environment))
    return Job(
        code=code,
        checks=challenge.checks_source if with_checks else None,
        files=files,
        limits=limits_for(challenge),
        language=challenge.language,
        database=database_for(files) if challenge.language == "sql" else None,
        setup_sql=challenge.setup_sql or None,
        allow_processes=bool(challenge.sandbox.get("processes")),
        check_after_error=challenge.check_after_error,
        market_environment=environment,
    )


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


def ml_contract_checks(challenge: Challenge, code: str) -> list[dict]:
    """Harness-level ML requirements that must hold in addition to authored checks."""
    contracts: dict[str, bool] = {}
    messages: dict[str, str] = {}

    if challenge.quality.get("baseline_required"):
        lowered = code.lower()
        has_baseline = (
            "baseline" in lowered
            or "naive" in lowered
            or "0.70" in lowered
            or "0.700" in lowered
        )
        contracts["ml_baseline_required"] = has_baseline
        messages["ml_baseline_required"] = (
            "No named naive baseline comparison is visible. Compare the candidate metric with a baseline."
        )

    if challenge.quality.get("model_card_required"):
        lowered = code.lower()
        has_card = "model_card" in lowered or "limitations" in lowered
        has_future_limit = "future" in lowered and ("not proof" in lowered or "not a promise" in lowered or "limitations" in lowered)
        contracts["ml_model_card_required"] = has_card and has_future_limit
        messages["ml_model_card_required"] = (
            "No investment-honest model-card limitations are visible. State the baseline, validation and future-performance limits."
        )

    if challenge.quality.get("leakage_audit"):
        issues = LeakageAuditor().audit_source(code)
        contracts["ml_leakage_audit"] = not issues
        messages["ml_leakage_audit"] = (
            "Potential information leakage: " + "; ".join(issues)
            if issues else "No source-visible leakage pattern was found."
        )

    if not contracts:
        return []

    out = []
    for check_id, passed in contracts.items():
        out.append({
            "id": check_id,
            "title": "Milestone 5 ML contract",
            "category": "quality",
            "hidden": True,
            "concept": "ml.validation_discipline",
            "points": 1,
            "passed": passed,
            "kind": "pass" if passed else "assert",
            "message": "The harness contract passed." if passed else messages[check_id],
            "duration_ms": 0.0,
        })
    return out


def judge(store: ContentStore, executor: Executor, challenge: Challenge, code: str) -> dict:
    """Run a submission against a challenge's checks and assemble the full report."""
    result: ExecutionResult = executor.run(job_for(store, challenge, code, with_checks=True))
    checks = result.checks or []
    ml_contracts = ml_contract_checks(challenge, code)
    if ml_contracts:
        checks = [*checks, *ml_contracts]
    notes = quality.review(code, challenge.quality) if challenge.language == "python" else []
    ran = (result.status == "ok" or (challenge.check_after_error and result.status == "error")) \
        and result.checks is not None and not result.checks_error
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
        "plotly": result.plotly,
        "documents": result.documents,
        "duration_ms": result.duration_ms,
        "sandbox": result.sandbox,
    }
