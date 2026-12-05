"""Milestone 5 machine-learning laboratory helpers.

These helpers are deliberately small: they add auditable structure to experiments
without replacing scikit-learn or pretending that a score is proof of profit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import threading
import time
import uuid
from typing import Any, Iterable, Mapping


class LeakageError(ValueError):
    """A proposed validation or feature design crosses an information boundary."""


@dataclass(frozen=True)
class TimeSplit:
    """One chronological train/test boundary."""

    train_end: Any
    test_start: Any

    def validate(self) -> None:
        try:
            if self.test_start <= self.train_end:
                raise LeakageError(
                    "The test boundary is not after the training boundary; a time split may not overlap."
                )
        except TypeError as exc:
            raise LeakageError("Time-split boundaries must be comparable.") from exc


@dataclass
class JobRecord:
    id: str
    profile_id: int
    kind: str
    status: str = "queued"
    progress: int = 0
    cancel_event: threading.Event = field(default_factory=threading.Event)
    result: Any = None
    error: str | None = None
    created_at: float = field(default_factory=time.time)


class JobRegistry:
    """A bounded in-memory long-job registry for development and local play."""

    def __init__(self, max_jobs: int = 64) -> None:
        self.max_jobs = max_jobs
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}

    def start(self, profile_id: int, kind: str, fn) -> JobRecord:
        with self._lock:
            if len(self._jobs) >= self.max_jobs:
                oldest = sorted(
                    (row for row in self._jobs.values() if row.status in {"completed", "cancelled", "error"}),
                    key=lambda row: row.created_at,
                )
                if oldest:
                    del self._jobs[oldest[0].id]
                else:
                    raise RuntimeError("Too many active ML jobs.")

            job_id = uuid.uuid4().hex
            record = JobRecord(
                id=job_id,
                profile_id=profile_id,
                kind=kind,
                status="running",
                progress=10,
                created_at=time.time(),
            )
            self._jobs[job_id] = record

        def run() -> None:
            try:
                record.result = fn(record.cancel_event)
                record.progress = 100
                if record.cancel_event.is_set():
                    record.status = "cancelled"
                else:
                    record.status = "completed"
            except Exception as exc:  # noqa: BLE001 - expose job failures as data
                record.status = "error"
                record.error = f"{type(exc).__name__}: {exc}"

        thread = threading.Thread(target=run, daemon=True, name=f"quantum-job-{job_id}")
        thread.start()
        return record

    def get(self, job_id: str, profile_id: int) -> JobRecord:
        row = self._jobs.get(job_id)
        if row is None or row.profile_id != profile_id:
            raise KeyError(job_id)
        return row

    def cancel(self, job_id: str, profile_id: int) -> JobRecord:
        row = self.get(job_id, profile_id)
        if row.status in {"completed", "error", "cancelled"}:
            return row
        row.cancel_event.set()
        row.status = "cancelled"
        row.progress = 100
        return row

    def payload(self, row: JobRecord) -> dict:
        payload = {
            "id": row.id,
            "kind": row.kind,
            "status": row.status,
            "progress": row.progress,
            "error": row.error,
        }
        if row.result is not None:
            payload["result"] = getattr(row.result, "to_dict", lambda: row.result)()
        return payload


@dataclass
class Experiment:
    name: str
    parameters: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, float] = field(default_factory=dict)
    seed: int | None = None
    tags: list[str] = field(default_factory=list)


class ExperimentTracker:
    """A deterministic, in-memory experiment and model-card tracker."""

    def __init__(self) -> None:
        self.runs: list[Experiment] = []
        self.baselines: dict[str, float] = {}

    def set_baseline(self, name: str, metric: float) -> None:
        if not name:
            raise ValueError("Baseline name cannot be empty.")
        self.baselines[name] = float(metric)

    def record(
        self,
        name: str,
        parameters: Mapping[str, Any] | None = None,
        metrics: Mapping[str, float] | None = None,
        *,
        seed: int | None = None,
        tags: Iterable[str] = (),
    ) -> Experiment:
        run = Experiment(
            name=name,
            parameters=dict(parameters or {}),
            metrics={key: float(value) for key, value in (metrics or {}).items()},
            seed=seed,
            tags=list(tags),
        )
        self.runs.append(run)
        return run

    def compare(
        self,
        run_name: str,
        *,
        metric: str,
        baseline_name: str,
        higher_is_better: bool = True,
        tolerance: float = 1e-12,
    ) -> dict[str, Any]:
        run = next((item for item in reversed(self.runs) if item.name == run_name), None)
        if run is None:
            raise KeyError(f"No experiment named {run_name!r}.")
        if metric not in run.metrics:
            raise KeyError(f"Experiment {run_name!r} has no metric {metric!r}.")
        if baseline_name not in self.baselines:
            raise KeyError(f"No baseline named {baseline_name!r}.")
        candidate = float(run.metrics[metric])
        baseline = float(self.baselines[baseline_name])
        difference = candidate - baseline
        beats = difference > tolerance if higher_is_better else difference < -tolerance
        return {
            "run": run_name,
            "metric": metric,
            "candidate": candidate,
            "baseline": baseline_name,
            "baseline_value": baseline,
            "difference": difference,
            "beats_baseline": beats,
        }

    def model_card(
        self,
        name: str,
        *,
        intended_use: str,
        limitations: str,
        metrics: Mapping[str, float],
        baseline: str,
        validation: str,
        seed: int | None = None,
    ) -> dict[str, Any]:
        card = {
            "name": name,
            "intended_use": intended_use,
            "limitations": limitations,
            "metrics": dict(metrics),
            "baseline": baseline,
            "validation": validation,
            "seed": seed,
        }
        required = ("name", "intended_use", "limitations", "metrics", "baseline", "validation")
        if any(not card[key] for key in required):
            raise ValueError("A model card must not contain empty required fields.")
        if not baseline.strip():
            raise ValueError("A model card requires a named comparison baseline.")
        return card


class LeakageAuditor:
    """Checks the structural boundaries of a proposed time-ordered model evaluation."""

    def __init__(self, *, target_columns: Iterable[str] = ()) -> None:
        self.target_columns = set(target_columns)

    def ordered_split(
        self,
        train_dates: Iterable[Any],
        test_dates: Iterable[Any],
        *,
        sort_key=None,
    ) -> TimeSplit:
        train = list(train_dates)
        test = list(test_dates)
        if not train or not test:
            raise LeakageError("Both train and test partitions must contain observations.")
        key = sort_key
        train_end = max(train, key=key) if key else max(train)
        test_start = min(test, key=key) if key else min(test)
        split = TimeSplit(train_end=train_end, test_start=test_start)
        split.validate()
        return split

    def preprocessing_is_in_fold(self, source: str) -> bool:
        lowered = source.lower()
        pipeline_markers = ("pipeline(", "make_pipeline(", "columntransformer(")
        if any(marker in lowered for marker in pipeline_markers):
            return True
        fit_calls = [line for line in lowered.splitlines() if ".fit(" in line or ".fit_transform(" in line]
        split_calls = [line for line in lowered.splitlines() if "train_test_split" in line or "time" in line and "split" in line]
        if not fit_calls:
            return False
        if not split_calls:
            return False
        first_fit = min(lowered.find(line) for line in fit_calls if line)
        first_split = min(lowered.find(line) for line in split_calls if line)
        return first_fit > first_split

    def audit_feature_names(self, feature_columns: Iterable[str]) -> list[str]:
        features = set(feature_columns)
        leaked = sorted(features & self.target_columns)
        if leaked:
            raise LeakageError(
                "Target-derived columns are present in the feature set: " + ", ".join(leaked)
            )
        return sorted(features)

    def audit_source(self, source: str) -> list[str]:
        """Return human-readable structural risks visible in submitted source."""
        lowered = source.lower()
        issues: list[str] = []

        if "train_test_split" in lowered:
            split_at = lowered.find("train_test_split")
            pipeline_at = min(
                (at for at in (
                    lowered.find("pipeline("),
                    lowered.find("make_pipeline("),
                    lowered.find("columntransformer("),
                ) if at >= 0),
                default=-1,
            )
            if "shuffle=true" in lowered or "shuffle = true" in lowered:
                issues.append("train_test_split uses random shuffling for ordered financial rows")
            if split_at >= 0 and pipeline_at >= 0 and pipeline_at < split_at:
                issues.append("a pipeline is constructed after the split, which can hide fold-local preprocessing")

        for marker in (
            "next_return",
            "future_label",
            "future_target",
            "post_trade",
            "effective_stake",
        ):
            if marker in lowered:
                issues.append(f"source references a likely target/future-only field: {marker}")

        lines = lowered.splitlines()
        fit_lines = [i for i, line in enumerate(lines) if ".fit(" in line or ".fit_transform(" in line]
        split_lines = [i for i, line in enumerate(lines) if "train_test_split" in line or "timeseriessplit" in line]
        if fit_lines and split_lines and min(fit_lines) < min(split_lines):
            issues.append("preprocessing appears to fit before the validation split")

        return issues
