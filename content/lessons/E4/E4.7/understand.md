# Guardrails and human-in-the-loop

Vale & Harrow needs this capability because a draft agent was given a tool that could email clients, and during testing it tried to; Ingrid requires that nothing leaves the firm, and no recommendation is phrased as advice, without a named person approving it.

## A firm-level problem

The team cannot treat guardrails and human-in-the-loop as a one-off demonstration. It is part of an evidence chain that must preserve inputs, reveal failures, limit access and leave consequential decisions with a named person. Start with the business question, define the permitted evidence and output, then test the system before relying on it.

## Core ideas

### Input, output and action guardrails

Input, output and action guardrails gives the firm a named control around an important part of the workflow. The implementation must state what enters, what leaves and what remains uncertain. In a small test, that can be a validated Python value. In the real system, the same rule can cover a retrieval filter, a tool, a state transition or an approval gate.

```python
def checked_record(record):
    if not isinstance(record, dict):
        raise ValueError("a record is required")
    return {"record": record, "checked": True}
```

This sketch is not a complete implementation of input, output and action guardrails, but it makes the rule inspectable. The firm can test the boundary, attach an audit trail and decide whether an edge case is an abstention, an error or a retry.

### Human approval gates for consequential actions

Human approval gates for consequential actions gives the firm a named control around an important part of the workflow. The implementation must state what enters, what leaves and what remains uncertain. In a small test, that can be a validated Python value. In the real system, the same rule can cover a retrieval filter, a tool, a state transition or an approval gate.

```python
def checked_record(record):
    if not isinstance(record, dict):
        raise ValueError("a record is required")
    return {"record": record, "checked": True}
```

This sketch is not a complete implementation of human approval gates for consequential actions, but it makes the rule inspectable. The firm can test the boundary, attach an audit trail and decide whether an edge case is an abstention, an error or a retry.

### The research-support boundary: no advice, no execution

The research-support boundary: no advice, no execution gives the firm a named control around an important part of the workflow. The implementation must state what enters, what leaves and what remains uncertain. In a small test, that can be a validated Python value. In the real system, the same rule can cover a retrieval filter, a tool, a state transition or an approval gate.

```python
def checked_record(record):
    if not isinstance(record, dict):
        raise ValueError("a record is required")
    return {"record": record, "checked": True}
```

This sketch is not a complete implementation of the research-support boundary: no advice, no execution, but it makes the rule inspectable. The firm can test the boundary, attach an audit trail and decide whether an edge case is an abstention, an error or a retry.

## How the pieces fit

This concept belongs to a chain. Earlier lessons provide the model behaviour or data contract; later lessons add scale, cost and operational controls. Keep one metric tied to one test and one system boundary. A pass on the main example is not evidence that the whole task works.

A professional workflow is to state the input, create a deterministic baseline, run positive and negative cases, compare the candidate on the same data and record where the evidence stops. That record should let another analyst rerun the check and understand why a failure is retrieval, generation, planning or a product decision.

## Worked example

Suppose four passages are candidate evidence, three are retrieved and two of the retrieved passages are relevant. Relevant retrieved passages divided by relevant candidate passages is a recall-style calculation:

```python
retrieved_relevant = 2
candidate_relevant = 3
recall = retrieved_relevant / candidate_relevant
print(f"{recall:.2f}")
```

The output 0.67 is useful only for the chosen question set. It does not show whether the generated answer is faithful, whether the citation supports the statement or whether the next question will retrieve the same evidence.

## Operational caveats

Missing evidence should lead to an abstention or escalation, not a confident guess. Stale evidence needs a date. Restricted evidence needs a test against the asker's permissions. The final answer should show which passage or record supported the result and what operation was not performed.

Historical scores and successful demonstrations are evidence about a tested system. They are not evidence of future profitability or client suitability. Every investment-facing output remains research support for a named person to review.
