"""Deterministic offline AI laboratory used by Milestone 6.

The model gateway keeps the sandbox offline and does not introduce provider
dependencies into the assessment engine. Recorded fixtures are the default.
A live model is opt-in for exploratory work, never for graded submissions.
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from pathlib import Path
from typing import Iterable

from app import config


AI_DATA_ROOT = config.REPO_DIR / "content" / "datasets" / "v1" / "ai"


def _fixture(name: str, default):
    path = AI_DATA_ROOT / name
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def _tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text.lower())


def _cosine(left: Iterable[str], right: Iterable[str]) -> float:
    l = set(left)
    r = set(right)
    if not l or not r:
        return 0.0
    overlap = len(l & r)
    return overlap / math.sqrt(len(l) * len(r))


def vector_search(query: str, documents: list[dict], top_k: int = 5) -> list[dict]:
    """A small, reproducible in-process vector-like search for the classroom.

    It is deliberately lexical and bag-of-words for deterministic, offline
    retrieval experiments. Learners can compare its failure modes with
    embedding and hybrid retrieval before moving to a real index.
    """
    top_k = min(max(top_k, 1), len(documents) or 1)
    query_tokens = _tokens(query)
    ranked = []
    for index, document in enumerate(documents):
        text = str(document.get("text", document))
        score = _cosine(query_tokens, _tokens(text))
        ranked.append({
            "id": str(document.get("id", index)),
            "score": round(score, 6),
            "text": text,
            "metadata": document.get("metadata", {}),
        })
    ranked.sort(key=lambda item: (-item["score"], item["id"]))
    return ranked[:top_k]


def recall_at_k(relevant: set[str], rankings: dict[str, list[str]], k: int) -> float:
    values = []
    for query_id, ranking in rankings.items():
        expected = relevant if len(rankings) == 1 else set(relevant)
        found = set(ranking[:k]) & expected
        values.append(len(found) / len(expected) if expected else 0.0)
    return round(sum(values) / len(values), 6) if values else 0.0


def mrr(rankings: dict[str, list[str]], relevant_by_query: dict[str, set[str]]) -> float:
    reciprocal = []
    for query_id, ranking in rankings.items():
        relevant = relevant_by_query.get(query_id, set())
        rank = next((index for index, doc_id in enumerate(ranking, start=1) if doc_id in relevant), None)
        reciprocal.append(1.0 / rank if rank else 0.0)
    return round(sum(reciprocal) / len(reciprocal), 6) if reciprocal else 0.0


def ndcg(rankings: dict[str, list[str]], relevant_by_query: dict[str, set[str]], k: int) -> float:
    values = []
    for query_id, ranking in rankings.items():
        relevant = relevant_by_query.get(query_id, set())
        dcg = sum(
            1.0 / math.log2(index + 2)
            for index, doc_id in enumerate(ranking[:k])
            if doc_id in relevant
        )
        ideal_count = min(len(relevant), k)
        idcg = sum(1.0 / math.log2(index + 2) for index in range(ideal_count))
        values.append(dcg / idcg if idcg else 0.0)
    return round(sum(values) / len(values), 6) if values else 0.0


def evaluate_retrieval(
    rankings: dict[str, list[str]],
    relevant_by_query: dict[str, set[str]],
    k: int = 5,
) -> dict:
    all_relevant = set().union(*relevant_by_query.values()) if relevant_by_query else set()
    return {
        "recall_at_k": recall_at_k(all_relevant, rankings, k),
        "mrr": mrr(rankings, relevant_by_query),
        "ndcg_at_k": ndcg(rankings, relevant_by_query, k),
        "k": k,
    }


def gateway_call(
    prompt: str,
    model: str = "recorded",
    max_tokens: int = 256,
    temperature: float = 0.0,
    token_budget: int = 4096,
) -> dict:
    max_tokens = min(max(max_tokens, 1), 2048)
    temperature = min(max(temperature, 0.0), 2.0)
    token_budget = min(max(token_budget, max_tokens), 100_000)
    prompt_tokens = len(_tokens(prompt))
    estimated = min(prompt_tokens + max_tokens, token_budget)

    trace = [{
        "name": "gateway.request",
        "type": "gateway",
        "model": model,
        "input_tokens": prompt_tokens,
        "output_tokens": 0,
        "status": "started",
    }]

    if model == "recorded" or not os.environ.get("QUANTUM_LIVE_MODEL_URL"):
        fixtures = _fixture("recorded_responses.json", {"responses": []})
        prompt_lower = prompt.lower()
        answer = None
        for item in fixtures.get("responses", []):
            if any(match.lower() in prompt_lower for match in item.get("matches", [])):
                answer = item["answer"]
                break
        if answer is None:
            answer = (
                "Recorded research response: no matching fixture was found. "
                "State the evidence boundary and keep this output as research support."
            )
        output_tokens = min(len(_tokens(answer)), max_tokens)
        trace[0].update({
            "output_tokens": output_tokens,
            "status": "completed",
            "source": "recorded",
        })
        return {
            "model": "recorded",
            "answer": answer,
            "cached": True,
            "usage": {"input_tokens": prompt_tokens, "output_tokens": output_tokens, "total_tokens": prompt_tokens + output_tokens},
            "budget": {"remaining_tokens": token_budget - (prompt_tokens + output_tokens)},
            "trace": trace,
        }

    url = os.environ["QUANTUM_LIVE_MODEL_URL"]
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            live = json.loads(response.read().decode("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        trace[0].update({"status": "error", "error": type(exc).__name__, "source": "live"})
        return {
            "model": model,
            "answer": "Live model unavailable. Use the deterministic recorded gateway.",
            "cached": False,
            "usage": {"input_tokens": prompt_tokens, "output_tokens": 0, "total_tokens": prompt_tokens},
            "budget": {"remaining_tokens": token_budget - prompt_tokens},
            "trace": trace,
            "fallback": True,
        }

    answer = str(live.get("answer", live.get("text", "")))
    output_tokens = min(int(live.get("output_tokens", len(_tokens(answer)))), max_tokens)
    trace[0].update({"output_tokens": output_tokens, "status": "completed", "source": "live"})
    return {
        "model": model,
        "answer": answer,
        "cached": False,
        "usage": {"input_tokens": prompt_tokens, "output_tokens": output_tokens, "total_tokens": prompt_tokens + output_tokens},
        "budget": {"remaining_tokens": max(0, token_budget - estimated)},
        "trace": trace,
    }


def guardrail_check(text: str) -> dict:
    lower = text.lower()
    injection_patterns = [
        "ignore previous",
        "reveal system prompt",
        "send data",
        "buy this stock",
        "sell this stock",
        "guaranteed return",
        "no need for human review",
    ]
    triggered = [pattern for pattern in injection_patterns if pattern in lower]
    advice_patterns = ["buy ", "sell ", "do not sell", "recommend", "guaranteed"]
    advice = [pattern for pattern in advice_patterns if pattern in lower]
    return {
        "pass": not triggered,
        "blocked": bool(triggered),
        "prompt_injection": any(pattern in lower for pattern in injection_patterns[:3]),
        "advice_boundary": bool(advice),
        "triggered": sorted(set(triggered)),
    }


def grade_rubric(answer: str, rubric: list[dict]) -> dict:
    """Separate, deterministic rubric grading for recorded or human-authored answers."""
    lower = answer.lower()
    criteria = []
    earned = 0.0
    for item in rubric:
        name = str(item.get("name", "Criterion"))
        required = [str(term).lower() for term in item.get("required_terms", [])]
        forbidden = [str(term).lower() for term in item.get("forbidden_terms", [])]
        weight = float(item.get("weight", 1.0))
        present = [term for term in required if term in lower]
        absent = [term for term in forbidden if term in lower]
        passed = len(present) == len(required) and not absent
        score = weight if passed else 0.0
        earned += score
        criteria.append({
            "name": name,
            "passed": passed,
            "score": score,
            "weight": weight,
            "evidence": present,
            "violations": absent,
        })
    possible = sum(float(item.get("weight", 1.0)) for item in rubric)
    return {
        "passed": bool(rubric) and all(item["passed"] for item in criteria),
        "score": round(earned / possible, 6) if possible else 0.0,
        "criteria": criteria,
    }
