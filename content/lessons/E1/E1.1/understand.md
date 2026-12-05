# AI, machine learning and deep learning: what is what

## Why this topic exists

Three vendors use AI for different products. Mira wants the firm to classify claims, bound capability and keep outputs in a research-support role.

In the firm, a model result is not a private-bank decision. It is an engineering and research artefact whose assumptions can be checked by another analyst. This lesson starts from that distinction.

## What the mechanism is

**AI, machine learning and deep learning: what is what** is a set of decisions about representation, transformation, evidence and information boundaries. First name the mechanism and make the input and output explicit. Next compare a candidate with a baseline or existing process. Finally state failure modes that remain even when the calculation is correct.

A firm implementation should have a small, runnable interface rather than a hidden chain of assumptions. It validates usable inputs, computes a deterministic result and returns named fields. Another analyst can test, log and interpret it.

```python
def explain_result(observations):
    if not observations:
        raise ValueError("At least one observation is required")
    return {"mean": sum(observations) / len(observations), "count": len(observations)}
```

This example validates its input and names the output. The same pattern applies to the mechanisms in this lesson.

## How it works in the controlled environment

The sandbox runs ordinary Python and controlled library code deterministically. These lessons make no external model call and use no network. That restriction is useful: it forces us to test the structure of an AI system without borrowing certainty from a remote service. Token approximations, softmax calculations, cosine similarity, Pydantic validation, caching arithmetic and routing rules can all be pure functions.

Keep these questions separate:

| Question | Meaning in the firm |
|---|---|
| What is the input? | Information available at the time the function runs |
| What transformation occurs? | The representation or calculation turning input into output |
| What evidence supports it? | A held-out test, baseline, rule check or measured example |
| What remains uncertain? | Numbers, negation, recency, data drift or sample uncertainty |
| What authority does it have? | It supports analysis, never advice or execution |

## Failure modes

Vocabulary without mechanism is the first failure. Calling an ordinary rules engine AI does not prove that it learned from data. The second is a candidate without a baseline. A score can improve on an unavailable benchmark while losing to a simple house rule. The third is a clean implementation over a contaminated workflow. A held-out result is not held out if preprocessing, feature selection or model choice saw it first. The fourth is over-confidence in a fluent number. A deterministic calculation can be repeated exactly and still answer the wrong question.

For language work, tokenisation changes the fragments received by the model. Embeddings preserve some geometric relations but can miss exact numbers, negation and recency. Attention weights describe context use inside a run, but a weight is not an investment conclusion. Sampling can turn a probable continuation into a fluent falsehood. Context windows limit what is visible. A cache can improve cost but can serve stale or sensitive results unless invalidation and scope are explicit.

## Practical interpretation

Report both the quantity and the evidence for that quantity. State the unit, validation population, date, baseline and uncertainty. Do not convert a small increase in a test metric into profitability or a client recommendation. Historical performance cannot establish future performance. A system must also respect data permissions, audit trails and human authority.

Useful evidence can still justify a controlled pilot. The decision is whether evidence is sufficient for the specified role, not whether the system is perfect.

## Practical checklist

1. Name the input, output and transformation.
2. Keep preprocessing, feature selection and model choice inside the evidence boundary.
3. Compare against a named baseline.
4. Use fixed seeds or deterministic settings where reruns matter.
5. Validate structured fields and tool arguments before use.
6. Record cost, latency and uncertainty when they affect the decision.
7. State that outputs support research and do not execute or advise autonomously.

**AI, machine learning and deep learning: what is what** is complete only when code, evidence and limitation are visible together. Implement builds the core interface, Apply places it in a firm task and Master asks for an independent bounded result.
