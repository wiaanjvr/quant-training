"""Milestone 5 ML laboratory helpers and leakage controls."""

from __future__ import annotations

import pytest

from app.engine.ml_lab import ExperimentTracker, LeakageAuditor, LeakageError, TimeSplit


def test_time_split_rejects_overlap():
    auditor = LeakageAuditor()
    with pytest.raises(LeakageError):
        auditor.ordered_split(
            [2024, 2025, 2026],
            [2026, 2027],
        )


def test_time_split_accepts_later_test_period():
    auditor = LeakageAuditor()
    split = auditor.ordered_split([2024, 2025], [2026, 2027])
    assert isinstance(split, TimeSplit)
    assert split.train_end == 2025
    assert split.test_start == 2026


def test_pipeline_preprocessing_is_recognised_in_fold():
    auditor = LeakageAuditor(target_columns={"cut"})
    assert auditor.preprocessing_is_in_fold(
        "split = train_test_split(X, y)\npipeline = Pipeline([('scale', StandardScaler()), ('model', LogisticRegression())])"
    )
    assert not auditor.preprocessing_is_in_fold(
        "scaler.fit(X)\nX_scaled = scaler.transform(X)\ntrain_test_split(X_scaled, y)"
    )


def test_target_column_is_not_a_feature():
    auditor = LeakageAuditor(target_columns={"future_cut", "label"})
    with pytest.raises(LeakageError):
        auditor.audit_feature_names(["sector", "future_cut", "margin"])


def test_experiment_tracker_compares_to_naive_baseline():
    tracker = ExperimentTracker()
    tracker.set_baseline("majority class", 0.72)
    tracker.record("model a", {"depth": 3}, {"accuracy": 0.79}, seed=2026)
    comparison = tracker.compare(
        "model a",
        metric="accuracy",
        baseline_name="majority class",
    )
    assert comparison["beats_baseline"] is True
    assert comparison["difference"] == pytest.approx(0.07)


def test_model_card_requires_usable_sections():
    tracker = ExperimentTracker()
    card = tracker.model_card(
        "Dividend cut watch",
        intended_use="Research support for the income team",
        limitations="Historical performance is not proof of future profitability",
        metrics={"brier": 0.12},
        baseline="majority class",
        validation="Time-ordered rolling validation",
        seed=2026,
    )
    assert card["baseline"] == "majority class"
    assert card["seed"] == 2026


def test_source_auditor_catches_random_split_and_pre_split_fit():
    auditor = LeakageAuditor()
    issues = auditor.audit_source(
        "scaler.fit(X)\nX_scaled = scaler.transform(X)\n"
        "train_test_split(X_scaled, y, shuffle=True)"
    )
    assert any("random shuffling" in issue for issue in issues)
    assert any("before the validation split" in issue for issue in issues)


def test_source_auditor_accepts_pipeline_inside_time_split():
    auditor = LeakageAuditor()
    issues = auditor.audit_source(
        "TimeSeriesSplit(n_splits=5)\n"
        "pipeline = Pipeline([('scale', StandardScaler()), ('model', LogisticRegression())])"
    )
    assert issues == []
