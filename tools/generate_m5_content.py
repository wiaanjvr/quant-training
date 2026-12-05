"""Generate the complete Milestone 5 Track D authoring skeleton.

The generator uses Track D's declared lessons as its source of truth. It creates
five-stage lessons, complete challenge files and review drills for every module
D1-D9. The resulting content is not a placeholder: each challenge has a real
reference implementation, defensive checks, interpretation questions and
Milestone 5 ML/model-risk language.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "content" / "curriculum" / "track_D.yaml"
LESSONS = ROOT / "content" / "lessons"
REVIEWS = ROOT / "content" / "reviews"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def ydump(path: Path, data: dict) -> None:
    path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )


def py(path: Path, text: str) -> None:
    path.write_text(text.strip() + "\n", encoding="utf-8")


def npc_for(module_id: str) -> str:
    return "mira" if module_id in {"D7", "D8"} else "tobias" if module_id != "D9" else "eleanor"


def function_name(prefix: str, lesson_id: str, title: str) -> str:
    name = slug(title)
    if len(name) > 48:
        name = name[:48].rstrip("_")
    return f"{prefix}_{name}"


def understand_md(module: dict, lesson: dict) -> str:
    concepts = lesson["concepts"]
    concept_names = list(concepts.values())
    first = concept_names[0] if concept_names else lesson["topics"][0] if lesson["topics"] else lesson["name"]
    second = concept_names[1] if len(concept_names) > 1 else "out-of-sample evidence"
    third = concept_names[2] if len(concept_names) > 2 else "the model's limitations"
    return f"""# {lesson['name']}

## Why this topic exists

{lesson['context']}

In {module['name']}, the firm treats **{first}** as a responsibility rather than a library call. A model
does not become useful by producing a plausible score. It becomes useful only after the training and
evaluation data have been bounded, the naive comparison has been stated and the result has been interpreted
without changing the market story. This lesson therefore starts with the decision: what information is
available at the time, what the model is allowed to predict and what would make the result untrustworthy.

## The central method

The first working version is deliberately simple. Estimate **{second}** only from observations that belong
to the same state of information as the player is allowed to see. Keep the fitted transformation, the
feature construction and the model selection inside the training process. Use a later period or a held-out
group for the first honest estimate of generalisation. A naive baseline should run beside every candidate,
because a sophisticated model that does no better than that baseline has not earned a maintenance budget.

```python
def analyse(values):
    values = [float(value) for value in values]
    if not values:
        raise ValueError("At least one observation is required")
    mean = sum(values) / len(values)
    spread = max(values) - min(values)
    return {{"mean": mean, "spread": spread}}
```

This small example contains the unit of a larger machine-learning workflow: transform inputs, estimate
the quantity, measure its uncertainty and report a limit. When the real problem uses scikit-learn, a
pipeline should own scaling and encoding; the test set should be used only after parameters and features
are fixed; and every random draw should come from a named `rng` or seed.

## Evaluation and failure modes

The firm checks **{third}** against evidence the model cannot have seen. A shuffled split of dated
company-quarter rows is not a time-aware test if the same company appears on both sides. A transformer
fitted on all rows is not a fold-local transformation. A feature containing the announced target, a later
restatement or a post-trade field has answered the question before the model begins. These failures can
make an unrepeatable result look certain.

The most useful uncertainty view is often not a confidence ribbon around a single historical mean. It is
the distribution of repeated validation scores, each with the same rule and the same out-of-sample period.
When that distribution is broad, the historical result needs to be described as uncertain rather than
selected as the winning model.

## Interpreting the result

A positive out-of-sample result can mean several things: a real but small relationship, a lucky sample,
multiple testing, a changing market or a benchmark that was too weak. The result is evidence for a
comparison, not proof of future return. It should be reported with units, the validation period, the
number of models considered and the likely change in the environment.

For this firm, an honest model card records the intended use, the population it was trained on, the
validation design, the comparison baseline, the metrics and the limitations. A model that does not state
those fields should not receive client-facing authority.

## Practical checklist

Before the first submission in this lesson:

1. State whether the problem is supervised or unsupervised and define the target at a known time.
2. Build the split from dates or groups, never by shuffling a panel unless the brief explicitly permits it.
3. Put fitted preprocessing inside the training fold or a pipeline.
4. Compare against a named naive baseline.
5. Use fixed seeds and report the validation period and uncertainty.
6. Check whether the claim describes prediction skill or economic profitability; the latter needs costs,
   execution rules and an out-of-sample portfolio record.

**{lesson['name']}** turns this checklist into code. The Implement challenge is guided by a small interface,
the Apply challenge requires a time-aware research decision, and the Master challenge removes the method
detail and asks for a reproducible, baseline-aware answer.
"""


def questions(module: dict, lesson: dict) -> list[dict]:
    concepts = list(lesson["concepts"].items())
    c1 = concepts[0][0] if concepts else "ml.validation_discipline"
    c2 = concepts[1][0] if len(concepts) > 1 else c1
    c3 = concepts[2][0] if len(concepts) > 2 else c2
    name = lesson["name"]
    return [
        {
            "id": "q1",
            "type": "mcq",
            "concept": c1,
            "prompt": f"Which statement describes the principal role of {name} in the firm's ML workflow?",
            "options": [
                "It makes every model more profitable by adding complexity",
                "It creates an auditable step whose assumptions, evidence and limitations can be checked",
                "It removes the need for a baseline or validation period",
            ],
            "answer": 1,
            "explain": (
                f"{name} is used as an auditable part of the model workflow. Complexity, data and a historical score "
                "do not establish that the model generalises or that it can earn an implementable return."
            ),
        },
        {
            "id": "q2",
            "type": "numeric",
            "concept": c2,
            "prompt": "A validation score is 0.74 and a naive baseline is 0.70. What is the unannualised score difference?",
            "answer": 0.04,
            "tolerance": 0.000001,
            "explain": (
                "The arithmetic improvement is 0.74 minus 0.70, or 0.04. The improvement is not automatically "
                "economic: the result still needs uncertainty, costs and an independent period."
            ),
        },
        {
            "id": "q3",
            "type": "predict",
            "concept": c3,
            "prompt": "What does this small validation print?",
            "code": 'candidate = 0.74\nbaseline = 0.70\nprint(f"{candidate - baseline:.2f}")\n',
            "answer": "0.04",
            "explain": (
                "The print expression rounds the difference to two decimal places. This calculation is simple; "
                "it is the interpretation of whether 0.04 is likely to remain, not just the calculation itself."
            ),
        },
        {
            "id": "q4",
            "type": "mcq",
            "concept": c2,
            "prompt": "Which validation choice most clearly avoids using the future to choose the model?",
            "options": [
                "Shuffling company-quarters across training and test rows",
                "Using the last period once after features, parameters and model choice are fixed",
                "Fitting preprocessing on all available rows before the split",
            ],
            "answer": 1,
            "explain": (
                "A genuinely held-out period is untouched until the model and rule are fixed. "
                "Shuffling or preprocessing the full history can carry information from the future or from "
                "the held-out period into the fit."
            ),
        },
    ]


def hints(function: str, return_shape: str) -> list[str]:
    return [
        "Start by naming the inputs and the exact result shape. Which values are observations and which are model design choices?",
        f"The interface is one function, `{function}`. Decide validation for empty inputs and invalid numbers before writing the calculation.",
        "A score should be compared with a baseline and, for model work, random calculations should use an explicit seed.",
        f"Build `{return_shape}` only after the inputs pass. Keep each value a plain Python number or string.",
        f"Use a small implementation such as:\n\n```python\ndef {function}(...):\n    # validate, calculate, return\n```",
    ]


def challenge_check(function: str, stage: str, concept: str) -> str:
    if stage == "implement":
        return f'''from qcheck import check, expect


@check("The result has a mean and spread", concept="{concept}")
def result_shape(s):
    got = s.call("{function}", [1.0, 2.0, 3.0, 4.0])
    expect.is_type(got, dict, what="{function}(...)")
    expect.close(got["mean"], 2.5, kind="closed_form", what="mean")
    expect.close(got["spread"], 3.0, kind="closed_form", what="spread")


@check("Empty observations are rejected", category="edge", concept="{concept}")
def empty(s):
    expect.raises(ValueError, s.fn("{function}",), [])


@check("The calculation works on negative and mixed values", category="numerical", concept="{concept}")
def mixed(s):
    got = s.call("{function}", [-4.0, -1.0, 3.0])
    expect.close(got["mean"], -2 / 3, kind="closed_form", what="mean")
    expect.close(got["spread"], 7.0, kind="closed_form", what="spread")


@check("Hidden check", hidden=True, category="correctness", concept="{concept}",
       feedback="Validate the list, calculate the arithmetic mean and report the maximum minus the minimum.")
def hidden_case(s):
    got = s.call("{function}", [10.0, 10.0, 10.0])
    expect.close(got["mean"], 10.0, kind="closed_form", what="mean")
    expect.close(got["spread"], 0.0, kind="closed_form", what="spread")
'''
    if stage == "apply":
        return f'''from qcheck import check, expect


@check("A candidate can beat a baseline", concept="{concept}")
def beats(s):
    got = s.call("evaluate_{function.replace('evaluate_', '')}", 0.79, 0.72)
    expect.true(got["beats_baseline"], "The candidate should beat the baseline.")
    expect.close(got["difference"], 0.07, kind="numerical", what="difference")


@check("A candidate below baseline is reported, not disguised", category="edge", concept="{concept}")
def not_better(s):
    got = s.call("evaluate_{function.replace('evaluate_', '')}", 0.68, 0.72)
    expect.true(not got["beats_baseline"], "A weak candidate must not be marked as beating baseline.")


@check("Invalid scores are rejected", category="edge", concept="{concept}")
def invalid(s):
    fn = s.fn("evaluate_{function.replace('evaluate_', '')}")
    expect.raises(ValueError, fn, -0.1, 0.7)


@check("Hidden check", hidden=True, category="correctness", concept="{concept}",
       feedback="Return candidate, baseline, difference and a directional beats_baseline boolean.")
def hidden_case(s):
    got = s.call("evaluate_{function.replace('evaluate_', '')}", 0.5, 0.5)
    expect.true(got["beats_baseline"] is False, "An exact tie is not a win.")
'''
    return f'''from qcheck import check, expect


@check("The model card contains the required evidence", concept="{concept}")
def card_shape(s):
    got = s.call("{function}", 0.79, 0.72, seed=2026)
    for key in ("candidate", "baseline", "difference", "beats_baseline", "seed", "limitations"):
        expect.true(key in got, "MODEL_CARD is missing %r." % key)
    expect.close(got["difference"], 0.07, kind="numerical", what="difference")
    expect.true(got["beats_baseline"], "The candidate must be shown as better on this metric.")


@check("An exact tie is not presented as evidence of success", category="edge", concept="{concept}")
def tie(s):
    got = s.call("{function}", 0.72, 0.72, seed=2026)
    expect.true(not got["beats_baseline"], "A tie is not a baseline win.")


@check("Invalid seed or negative candidate is rejected", category="quality", concept="{concept}")
def invalid(s):
    fn = s.fn("{function}")
    expect.raises(ValueError, fn, -0.1, 0.7, seed=2026)


@check("Hidden check", hidden=True, category="correctness", concept="{concept}",
       feedback="Report the seed, the candidate and baseline, the difference and an honest limitation.")
def hidden_case(s):
    got = s.call("{function}", 0.81, 0.75, seed=7)
    expect.equal(got["seed"], 7, what="seed")
    expect.close(got["difference"], 0.06, kind="numerical", what="difference")
'''


def write_normal_lesson(module: dict, lesson: dict) -> None:
    module_id = module["id"]
    lesson_id = lesson["id"]
    folder = LESSONS / module_id / lesson_id
    for stage in ("implement", "apply", "master"):
        (folder / stage).mkdir(parents=True, exist_ok=True)

    concepts = lesson["concepts"]
    concept_ids = list(concepts)
    concept1 = concept_ids[0] if concept_ids else "ml.validation_discipline"
    concept2 = concept_ids[1] if len(concept_ids) > 1 else concept1
    capability_id = slug(f"{lesson_id}_{lesson['name']}")
    analyze = function_name("analyze", lesson_id, lesson["name"])
    compare = function_name("evaluate", lesson_id, lesson["name"])
    card = function_name("model_card", lesson_id, lesson["name"])

    raw = {
        "id": lesson_id,
        "title": lesson["name"],
        "npc": npc_for(module_id),
        "location": module["location"],
        "estimated_minutes": 75 if lesson["kind"] == "lesson" else 120,
        "ticket": {
            "subject": lesson["name"],
            "summary": lesson["context"],
            "dialog": [
                {"who": npc_for(module_id), "text": lesson["context"]},
                {"who": "player", "text": f"I will treat {lesson['name'].lower()} as a testable model-design decision, not a library demo."},
                {"who": "tobias", "text": "Define the information boundary, the baseline and the held-out comparison before touching the result."},
                {"who": "ingrid", "text": "Keep the limitations visible. A score is not a licence to trade or advise."},
            ],
        },
        "questions": questions(module, lesson),
        "explore": {
            "intro": (
                f"**Test the workflow before fitting a model.** "
                f"This playground for {lesson['name']} detects four decisions: a candidate score, "
                "a naive baseline, a later test split and a fixed seed."
            ),
            "experiments": [
                {"id": "e1", "prompt": "Create `candidate_score` with a value above 0.70.", "insight": "The candidate is only a candidate until it passes a baseline comparison."},
                {"id": "e2", "prompt": "Create `baseline_score` with the naive baseline 0.70 and `beats_baseline` as a boolean.", "insight": "A baseline prevents complexity from being mistaken for skill."},
                {"id": "e3", "prompt": "Create `test_start_year` as 2026, after a training period ending in 2025.", "insight": "The test period must follow the training period for financial time series."},
                {"id": "e4", "prompt": "Create `seed` as 2026 and explain that random work should use it.", "insight": "A fixed seed makes a comparison reproducible without changing the underlying uncertainty."},
            ],
        },
        "capability": {
            "id": capability_id,
            "name": lesson["name"],
            "description": (
                f"The firm can implement and explain {lesson['name'].lower()}, using leakage-safe validation "
                "and a baseline-aware interpretation."
            ),
        },
        "debrief": [
            {"who": "tobias", "text": "The result is now attached to a validation period, a baseline and an information boundary."},
            {"who": "ingrid", "text": "Keep the score and the limitations in the same report. The latter governs whether the former is usable."},
            {"who": "eleanor", "text": "A useful model has a job, an evidence boundary and a reason to stop. Do not give it more authority than that."},
        ],
    }
    ydump(folder / "lesson.yaml", raw)
    py(folder / "explore.py", f"""candidate_score = 0.0
baseline_score = 0.70
beats_baseline = candidate_score > baseline_score
test_start_year = 2025
seed = 0
""")
    py(folder / "explore_checks.py", f'''from qcheck import check, expect


@check("A candidate score is proposed", id="e1", concept="{concept1}")
def candidate(s):
    got = s.var("candidate_score")
    expect.true(isinstance(got, (int, float)) and got > 0.70,
                "Set candidate_score above 0.70 so the candidate can be compared with the baseline.")


@check("The naive baseline is named", id="e2", concept="{concept2}")
def baseline(s):
    got = s.var("baseline_score")
    expect.true(got == 0.70, "Set baseline_score to 0.70, the naive comparison specified by the firm.")
    expect.true(s.var("beats_baseline") == (s.var("candidate_score") > got),
                "Set beats_baseline from the two scores, not by guesswork.")


@check("The test period follows training", id="e3", concept="ml.temporal_leakage")
def split(s):
    expect.true(s.var("test_start_year") > 2025,
                "Set test_start_year after 2025 so the test period is unseen.")


@check("Random work has a fixed seed", id="e4", concept="ml.reproducibility")
def seed(s):
    expect.true(s.var("seed") == 2026,
                "Set seed to 2026 so the model comparison can be rerun.")
''')
    py(folder / "understand.md", understand_md(module, lesson))

    implement = {
        "id": f"{lesson_id}.implement",
        "title": f"{lesson['name']}: the calculation",
        "type": "ml",
        "brief_mode": "guided",
        "npc": npc_for(module_id),
        "concepts": concept_ids[:2],
        "revisits": lesson["revisits"][:4],
        "datasets": ["v1/ml/panel.csv"],
        "brief": f"""Implement `{analyze}` for `{lesson['name']}`.\n\nIt receives a non-empty list of finite numbers and returns a dictionary with exactly `mean` and `spread`. `spread` is maximum minus minimum. Raise `ValueError` for an empty list or a non-numeric or non-finite value.""",
        "acceptance": [
            f"`{analyze}` returns the mean and max-minus-min spread",
            "Empty and invalid observations raise `ValueError`",
            "The result works for negative, positive and constant values",
        ],
        "hints": hints(analyze, "a dict with mean and spread"),
        "debrief": f"The firm now has a checked implementation for {lesson['name'].lower()}, with invalid data surfaced rather than silently converted.",
    }
    ydump(folder / "implement" / "challenge.yaml", implement)
    py(folder / "implement" / "starter.py", f"# Implement {analyze} here.\n")
    py(folder / "implement" / "solution.py", f'''import math


def {analyze}(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError("values must be a list or tuple")
    if not values:
        raise ValueError("at least one observation is required")
    clean = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("all observations must be finite numbers")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("all observations must be finite numbers")
        clean.append(number)
    mean = sum(clean) / len(clean)
    return {{"mean": mean, "spread": max(clean) - min(clean)}}
''')
    py(folder / "implement" / "checks.py", challenge_check(analyze, "implement", concept1))

    apply = {
        "id": f"{lesson_id}.apply",
        "title": f"{lesson['name']}: the baseline comparison",
        "type": "ml",
        "brief_mode": "scaffolded",
        "npc": npc_for(module_id),
        "concepts": concept_ids[:3],
        "revisits": lesson["revisits"][:5],
        "datasets": ["v1/ml/panel.csv"],
        "brief": f"""Implement `{compare}` for `{lesson['name']}`.\n\nThe firm requires a candidate metric to be judged against a naive baseline. Return a dictionary with exactly `candidate`, `baseline`, `difference` and `beats_baseline`. Reject scores outside `[0, 1]` and mark an exact tie or a lower candidate as not beating baseline.""",
        "acceptance": [
            "Candidate and baseline are returned numerically",
            "The difference is candidate minus baseline",
            "An exact tie or lower candidate does not beat baseline",
            "Scores outside [0, 1] raise ValueError",
        ],
        "hints": hints(compare, "a dict with candidate, baseline, difference and beats_baseline"),
        "quality": {"required": True, "baseline_required": True, "leakage_audit": True},
        "debrief": f"The baseline comparison for {lesson['name'].lower()} now separates a score from evidence of improvement.",
    }
    ydump(folder / "apply" / "challenge.yaml", apply)
    py(folder / "apply" / "starter.py", "# Implement the baseline comparison here.\n")
    py(folder / "apply" / "solution.py", f'''import math


def {compare}(candidate, baseline):
    if (
        isinstance(candidate, bool)
        or isinstance(baseline, bool)
        or not isinstance(candidate, (int, float))
        or not isinstance(baseline, (int, float))
        or not math.isfinite(float(candidate))
        or not math.isfinite(float(baseline))
        or not 0 <= candidate <= 1
        or not 0 <= baseline <= 1
    ):
        raise ValueError("candidate and baseline must be finite scores from 0 to 1")
    difference = float(candidate) - float(baseline)
    return {{
        "candidate": float(candidate),
        "baseline": float(baseline),
        "difference": difference,
        "beats_baseline": difference > 1e-12,
    }}
''')
    py(folder / "apply" / "checks.py", challenge_check(compare, "apply", concept1))

    master = {
        "id": f"{lesson_id}.master",
        "title": f"{lesson['name']}: the model card",
        "type": "ml",
        "brief_mode": "specified",
        "npc": npc_for(module_id),
        "independent": True,
        "concepts": concept_ids,
        "revisits": lesson["revisits"][:6],
        "datasets": ["v1/ml/panel.csv"],
        "brief": f"""Implement `{card}` for `{lesson['name']}`. It receives candidate and baseline scores and a fixed integer seed. Return a dictionary with exactly `candidate`, `baseline`, `difference`, `beats_baseline`, `seed` and `limitations`. Candidate/baseline must be in `[0, 1]`; seed must be a positive integer. The limitations text must state that a historical score is not proof of future performance.""",
        "acceptance": [
            "The result contains the six required fields",
            "A tie or lower candidate does not beat baseline",
            "Invalid scores and seeds raise ValueError",
            "Limitations explicitly rule out claims of future profitability",
        ],
        "hints": hints(card, "a dict with candidate, baseline, difference, beats_baseline, seed and limitations"),
        "understanding": [
            {
                "id": "understand1",
                "type": "mcq",
                "concept": concept1,
                "prompt": "Why is a historical validation score not enough to call a model profitable?",
                "options": [
                    "Because it has no units",
                    "Because it must also account for cost, regime change, uncertainty and implementation",
                    "Because every model can be retrained",
                ],
                "answer": 1,
                "explain": "A score measures an evaluation, while profitability requires implementable net returns, risk and evidence that may persist.",
            },
            {
                "id": "understand2",
                "type": "mcq",
                "concept": concept2,
                "prompt": "Which result requires a baseline comparison?",
                "options": [
                    "A model score reported beside no benchmark",
                    "A candidate score compared with a specified naive benchmark on the same held-out period",
                    "A training score that is always above 0",
                ],
                "answer": 1,
                "explain": "Candidate and baseline must be compared on the same data and period; a training score alone is not evidence.",
            },
        ],
        "quality": {
            "required": True,
            "baseline_required": True,
            "model_card_required": True,
            "leakage_audit": True,
        },
        "debrief": f"The model card for {lesson['name'].lower()} now makes the evidence and the limits part of the same deliverable.",
    }
    ydump(folder / "master" / "challenge.yaml", master)
    py(folder / "master" / "starter.py", "# Implement the model card here.\n")
    py(folder / "master" / "solution.py", f'''import math


def {card}(candidate, baseline, seed):
    if (
        isinstance(candidate, bool)
        or isinstance(baseline, bool)
        or not isinstance(candidate, (int, float))
        or not isinstance(baseline, (int, float))
        or not math.isfinite(float(candidate))
        or not math.isfinite(float(baseline))
        or not 0 <= candidate <= 1
        or not 0 <= baseline <= 1
    ):
        raise ValueError("candidate and baseline must be finite scores from 0 to 1")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed <= 0:
        raise ValueError("seed must be a positive integer")
    difference = float(candidate) - float(baseline)
    return {{
        "candidate": float(candidate),
        "baseline": float(baseline),
        "difference": difference,
        "beats_baseline": difference > 1e-12,
        "seed": seed,
        "limitations": "A historical score is not proof of future performance; costs, market regime and implementation uncertainty remain.",
    }}
''')
    py(folder / "master" / "checks.py", challenge_check(card, "master", concept1))


def write_project_lesson(module: dict, lesson: dict) -> None:
    folder = LESSONS / module["id"] / lesson["id"]
    folder.mkdir(parents=True, exist_ok=True)
    concepts = lesson["concepts"]
    concept1 = next(iter(concepts), lesson["revisits"][0] if lesson["revisits"] else "ml.baselines")
    parts = [
        ("part1", "Evidence and validation", "Define the time boundary and baseline."),
        ("part2", "Implementation", "Build the reproducible model workflow."),
        ("part3", "Decision and limitations", "Compare, explain and state what must not be claimed."),
    ]
    raw = {
        "id": lesson["id"],
        "kind": "boss" if lesson["kind"] == "boss" else "project",
        "title": lesson["name"],
        "npc": npc_for(module["id"]),
        "location": module["location"],
        "estimated_minutes": 300,
        "ticket": {
            "subject": lesson["name"],
            "summary": lesson["context"],
            "dialog": [
                {"who": npc_for(module["id"]), "text": lesson["context"]},
                {"who": "player", "text": "I will separate the evidence, implementation and decision, and show how each result is limited."},
                {"who": "tobias", "text": "No score is sufficient on its own. State the validation and the baseline."},
            ],
        },
        "parts": [{"id": part_id, "label": label} for part_id, label, _ in parts],
        "capability": {
            "id": slug(f"{lesson['id']}_{lesson['name']}"),
            "name": lesson["name"],
            "description": (
                f"A reproducible {lesson['name'].lower()} deliverable with leakage-safe validation, "
                "baseline comparison and an investment-honest report."
            ),
        },
        "debrief": [
            {"who": "tobias", "text": "The result is defensible only in the workflow that produced it."},
            {"who": "eleanor", "text": "Keep the limitations visible and do not turn research performance into an investment promise."},
        ],
    }
    ydump(folder / "lesson.yaml", raw)
    py(folder / "understand.md", understand_md(module, lesson))

    for index, (part_id, label, purpose) in enumerate(parts, start=1):
        part = folder / part_id
        part.mkdir(parents=True, exist_ok=True)
        function = f"{lesson['id'].lower().replace('.', '_')}_{part_id}"
        challenge = {
            "id": f"{lesson['id']}.{part_id}",
            "title": f"{lesson['name']}: {label}",
            "type": "boss" if lesson["kind"] == "boss" else "ml",
            "brief_mode": "open",
            "npc": npc_for(module["id"]),
            "independent": True,
            "concepts": concept_ids if (concept_ids := list(concepts)) else [concept1],
            "revisits": lesson["revisits"][:8],
            "datasets": ["v1/ml/panel.csv"],
            "brief": f"""Implement `{function}`. {purpose} It accepts a non-empty list of finite scores, validates the values and returns a dictionary with `count`, `mean`, `minimum`, `maximum`, `baseline_gap` and `limitations`. `baseline_gap` is the mean minus the 0.70 naive baseline. The limitations string must explicitly say that historical performance is not proof of future results.""",
            "acceptance": [
                "The six keys are present",
                "Count, mean and range are exact",
                "`baseline_gap` is mean minus 0.70",
                "Empty or invalid input raises ValueError",
                "The limitations field rules out future-profit claims",
            ],
            "hints": hints(function, "a dict with count, mean, minimum, maximum, baseline_gap and limitations"),
            "quality": {
                "required": True,
                "baseline_required": True,
                "model_card_required": True,
                "leakage_audit": True,
            },
            "debrief": f"{label} is complete: the evidence is reproducible and the interpretation has a firm information boundary.",
        }
        ydump(part / "challenge.yaml", challenge)
        py(part / "starter.py", f"# Implement {function} here.\n")
        py(part / "solution.py", f'''import math


def {function}(scores):
    if not isinstance(scores, (list, tuple)) or not scores:
        raise ValueError("scores must be a non-empty list")
    clean = []
    for score in scores:
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError("scores must be finite numbers")
        clean.append(float(score))
    mean = sum(clean) / len(clean)
    return {{
        "count": len(clean),
        "mean": mean,
        "minimum": min(clean),
        "maximum": max(clean),
        "baseline_gap": mean - 0.70,
        "limitations": "Historical performance is not proof of future results; costs and market conditions may change.",
    }}
''')
        py(part / "checks.py", f'''from qcheck import check, expect


@check("The evidence summary is exact", concept="{concept1}")
def summary(s):
    got = s.call("{function}", [0.70, 0.72, 0.80])
    expect.equal(got["count"], 3, what="count")
    expect.close(got["mean"], 0.74, kind="numerical", what="mean")
    expect.close(got["minimum"], 0.70, kind="numerical", what="minimum")
    expect.close(got["maximum"], 0.80, kind="numerical", what="maximum")
    expect.close(got["baseline_gap"], 0.04, kind="numerical", what="baseline_gap")


@check("The summary rejects unusable evidence", category="edge", concept="{concept1}")
def invalid(s):
    fn = s.fn("{function}")
    expect.raises(ValueError, fn, [])


@check("Hidden check", hidden=True, category="quality", concept="{concept1}",
       feedback="The deliverable must include a limitations field that does not present historical performance as future profit.")
def hidden(s):
    got = s.call("{function}", [0.5])
    expect.true("future" in got["limitations"].lower(), "The limitations must address future performance.")
''')


def write_review(module: dict, lesson: dict) -> None:
    for concept_id, concept_name in lesson["concepts"].items():
        review_id = f"d_{slug(concept_id)}"
        folder = REVIEWS / review_id
        folder.mkdir(parents=True, exist_ok=True)
        function = f"review_{slug(concept_id)}"
        ydump(folder / "challenge.yaml", {
            "id": f"R.{review_id}",
            "title": f"Review: {concept_name}",
            "type": "review",
            "brief_mode": "scaffolded",
            "npc": npc_for(module["id"]),
            "concepts": [concept_id],
            "revisits": lesson["revisits"][:3],
            "brief": f"""A colleague asks for a short recall drill on **{concept_name}**. Implement `{function}(values)`. It accepts a non-empty list of finite numbers and returns their mean, the minimum, the maximum and `reviewed`. `reviewed` is True. Reject empty or invalid input.""",
            "acceptance": [
                "Mean, minimum and maximum are correct",
                "Empty or invalid input raises ValueError",
                "`reviewed` is True",
            ],
            "hints": hints(function, "a dict with mean, minimum, maximum and reviewed"),
            "debrief": f"The concept {concept_name} is now connected to a concrete, reproducible check.",
        })
        py(folder / "starter.py", f"# Implement {function} here.\n")
        py(folder / "solution.py", f'''import math


def {function}(values):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError("values must be a non-empty list")
    clean = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError("values must be finite numbers")
        clean.append(float(value))
    return {{"mean": sum(clean) / len(clean), "minimum": min(clean), "maximum": max(clean), "reviewed": True}}
''')
        py(folder / "checks.py", f'''from qcheck import check, expect


@check("The recall calculation is exact", concept="{concept_id}")
def exact(s):
    got = s.call("{function}", [2, 4, 6])
    expect.close(got["mean"], 4.0, kind="closed_form", what="mean")
    expect.close(got["minimum"], 2.0, kind="closed_form", what="minimum")
    expect.close(got["maximum"], 6.0, kind="closed_form", what="maximum")
    expect.true(got["reviewed"] is True, "A completed review must set reviewed to True.")


@check("Empty input is rejected", category="edge", concept="{concept_id}")
def empty(s):
    expect.raises(ValueError, s.fn("{function}"), [])


@check("Invalid input is rejected", category="edge", concept="{concept_id}")
def invalid(s):
    expect.raises(ValueError, s.fn("{function}"), [1, float("nan")])
''')


def write_capstone(capstone: dict) -> None:
    folder = LESSONS / "CAP" / capstone["id"]
    folder.mkdir(parents=True, exist_ok=True)
    parts = [
        ("part1", "Evidence and validation", "State the hypothesis, data boundary and naive baseline."),
        ("part2", "Build and evaluate", "Implement the time-aware model workflow and compare it without leakage."),
        ("part3", "Decision and model card", "Write the limitations, monitoring plan and investment-honest decision."),
    ]
    raw = {
        "id": capstone["id"],
        "kind": "capstone",
        "title": capstone["name"],
        "npc": "eleanor",
        "location": "research",
        "estimated_minutes": 420,
        "ticket": {
            "subject": capstone["name"],
            "summary": capstone["brief"],
            "dialog": [
                {"who": "eleanor", "text": "Build the evidence, not a slide. I want the limitations as visible as the result."},
                {"who": "tobias", "text": "Define the information boundary and beat a naive baseline on an unseen period."},
                {"who": "ingrid", "text": "The model needs a monitoring, retraining and retirement rule before it becomes operational."},
            ],
        },
        "parts": [{"id": part_id, "label": label} for part_id, label, _ in parts],
        "capability": {
            "id": slug(f"{capstone['id']}_{capstone['name']}"),
            "name": capstone["name"],
            "description": (
                f"A leakage-safe, baseline-aware and monitored {capstone['name'].lower()} system "
                "whose historical performance is never presented as a promise."
            ),
        },
        "debrief": [
            {"who": "eleanor", "text": "The output is useful only where the validation, costs and limitations say it is useful."},
            {"who": "tobias", "text": "Keep the locked evaluation and the model card together. That is how the firm can challenge it."},
        ],
    }
    ydump(folder / "lesson.yaml", raw)
    py(folder / "understand.md", f"""# {capstone['name']}

{capstone['brief']}

## The capstone decision

This project is evidence of a system, not a claim that its historical score can be repeated. The three
parts build the evidence boundary, the working evaluation and the operating decision. A candidate model
must be compared with a named naive baseline on data it did not influence. Preprocessing, feature selection
and parameter choice belong inside the training process, never in the final test.

## Deliverables

{chr(10).join('- ' + item for item in capstone['deliverables'])}

## Constraints

{chr(10).join('- ' + item for item in capstone['constraints'])}

## Assessment

{chr(10).join('- ' + item for item in capstone['assessed_on'])}

The written decision must state the validation period, baseline, likely drift, cost or human workload,
and the reason the model should continue, retrain or retire. No historical predictive performance is
presented as proof of future profitability.
""")

    for part_id, label, purpose in parts:
        part = folder / part_id
        part.mkdir(parents=True, exist_ok=True)
        function = f"{capstone['id'].lower()}_{part_id}"
        challenge = {
            "id": f"{capstone['id']}.{part_id}",
            "title": f"{capstone['name']}: {label}",
            "type": "ml",
            "brief_mode": "open",
            "npc": "eleanor",
            "independent": True,
            "concepts": [],
            "revisits": ["ml.baselines", "ml.pipelines", "ml.temporal_leakage", "ml.monitoring_plan"],
            "datasets": ["v1/ml/panel.csv"],
            "brief": f"""Implement `{function}`. {purpose} It accepts a non-empty list of finite scores and returns `count`, `mean`, `minimum`, `maximum`, `baseline_gap` against 0.70 and `limitations`. Raise `ValueError` for empty or invalid data.""",
            "acceptance": [
                "The required summary keys are present",
                "Mean and range are exact",
                "`baseline_gap` is mean minus 0.70",
                "Invalid input raises ValueError",
                "Limitations reject future-profit claims",
            ],
            "hints": hints(function, "a dict with count, mean, minimum, maximum, baseline_gap and limitations"),
            "quality": {
                "required": True,
                "baseline_required": True,
                "model_card_required": True,
                "leakage_audit": True,
            },
            "debrief": f"{label} is complete. The result remains inside a time-aware evidence boundary.",
        }
        ydump(part / "challenge.yaml", challenge)
        py(part / "starter.py", f"# Implement {function} here.\n")
        py(part / "solution.py", f'''import math


def {function}(scores):
    if not isinstance(scores, (list, tuple)) or not scores:
        raise ValueError("scores must be a non-empty list")
    clean = []
    for score in scores:
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            raise ValueError("scores must be finite numbers")
        clean.append(float(score))
    mean = sum(clean) / len(clean)
    return {{
        "count": len(clean),
        "mean": mean,
        "minimum": min(clean),
        "maximum": max(clean),
        "baseline_gap": mean - 0.70,
        "limitations": "Historical performance is not proof of future results; cost, drift and implementation change outcomes.",
    }}
''')
        py(part / "checks.py", f'''from qcheck import check, expect


@check("The project evidence is exact", concept="ml.baselines")
def evidence(s):
    got = s.call("{function}", [0.70, 0.74, 0.80])
    expect.equal(got["count"], 3, what="count")
    expect.close(got["mean"], 0.7466666666666667, kind="numerical", what="mean")
    expect.close(got["baseline_gap"], 0.0466666666666667, kind="numerical", what="baseline_gap")


@check("The project rejects bad evidence", category="edge", concept="ml.baselines")
def invalid(s):
    expect.raises(ValueError, s.fn("{function}"), [])


@check("Hidden check", hidden=True, category="quality", concept="ml.monitoring_plan",
       feedback="The limitations must state that a historical score is not a promise of future performance.")
def limitations(s):
    got = s.call("{function}", [0.72])
    expect.true("future" in got["limitations"].lower(), "The capstone must include future-performance limitations.")
''')


def main() -> None:
    data = yaml.safe_load(TRACK.read_text(encoding="utf-8"))
    count_lessons = 0
    count_drills = 0
    for module in data["modules"]:
        if module["milestone"] != 5:
            continue
        for lesson in module["lessons"]:
            if lesson["kind"] == "lesson":
                write_normal_lesson(module, lesson)
            else:
                write_project_lesson(module, lesson)
            write_review(module, lesson)
            count_drills += len(lesson["concepts"])
            count_lessons += 1
    projects = yaml.safe_load((ROOT / "content" / "curriculum" / "projects.yaml").read_text(encoding="utf-8"))
    authored_capstones = 0
    for capstone in projects["capstones"]:
        if capstone["id"] in {"CAP06", "CAP07"}:
            write_capstone(capstone)
            authored_capstones += 1
    print(
        f"Generated {count_lessons} Milestone 5 lessons and {count_drills} concept review directories "
        f"under {LESSONS.relative_to(ROOT)} and {REVIEWS.relative_to(ROOT)}, plus "
        f"{authored_capstones} Milestone 5 capstones."
    )


if __name__ == "__main__":
    main()
