# Structured outputs, JSON schemas and Pydantic

## The firm problem

Dev cannot load a prose summary into the research database without rekeying it. The service needs typed fields, explicit units and a validation loop that rejects malformed numbers rather than coercing the unknown into a false value.

The deliverable is a bounded engineering function, not a chat trick. The structured extraction contract turns a JSON-like fund record with `fund_id`, fee basis points and currency into a strictly validated record or a bounded repair/review event only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

A JSON Schema describes required fields, types, formats and constraints. A structured-output API can guide generation toward that shape; application validation still checks the result. Pydantic models parse JSON into typed objects and enforce validators such as bounded scores, ISO dates and currency codes. A repair loop reports the validation failure, asks for a corrected representation and stops at a strict attempt limit.

The sandbox isolates the structured extraction contract in ordinary Python so the player can test the string `"65"` or a boolean being coerced into a fee without a remote provider deciding the result. The local boundary must remain correct when unknown fields, `-1` basis points, unsupported currency and an empty fund ID; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same a strictly validated record or a bounded repair/review event.

```python
from pydantic import BaseModel, Field

class FactSheet(BaseModel):
    fund_id: str = Field(min_length=1)
    management_fee_bps: int = Field(ge=0, le=1000)
    currency: str = Field(pattern=r"^[A-Z]{3}$")

fact = FactSheet(fund_id="VH-14", management_fee_bps=65, currency="GBP")
print(fact.model_dump())
```

Run the structured extraction contract and then change one input at a time. Reconstruct the exact a strictly validated record or a bounded repair/review event from a JSON-like fund record with `fund_id`, fee basis points and currency, JSON schema/Pydantic model version and source record ID and the documented rates or rules. If another analyst cannot replay structured extraction contract from JSON schema/Pydantic model version and source record ID, its a strictly validated record or a bounded repair/review event remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated a JSON-like fund record with `fund_id`, fee basis points and currency into a strictly validated record or a bounded repair/review event. Keep provider, clock, cache or tool dependencies around the pure structured extraction contract rather than hidden inside its validated transformation. Its audit row needs the task identifier, JSON schema/Pydantic model version and source record ID, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the structured extraction contract.

For the private-wealth structured extraction contract, absent evidence, prohibited intent and malformed a strictly validated record or a bounded repair/review event require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal a strictly validated record or a bounded repair/review event merely to satisfy a JSON shape.

## Test the failure that matters

Use unknown fields, `-1` basis points, unsupported currency and an empty fund ID as the main edge set. Include the string `"65"` or a boolean being coerced into a fee as a regression with an expected safe state, not as a screenshot. The structured extraction contract test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate structured extraction contract against the prior process on comparable cases, especially where the string `"65"` or a boolean being coerced into a fee appears. For this lesson, measure schema pass rate, field accuracy and bounded-retry failure rate and inspect its task slices; do not replace a dangerous failure with a higher average. Version JSON schema/Pydantic model version and source record ID whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep output retries and validation time for malformed structures visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the structured extraction contract workload. A cheaper structured extraction contract is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct a JSON-like fund record with `fund_id`, fee basis points and currency.

A release record should contain the measured schema pass rate, field accuracy and bounded-retry failure rate, sample, configuration, operating budget and named human owner. a valid shape cannot show that the fee came from the right source page. The returned a strictly validated record or a bounded repair/review event from structured extraction contract may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using schema pass rate, field accuracy and bounded-retry failure rate, output retries and validation time for malformed structures and the stated boundary. The release question for structured extraction contract is whether schema pass rate, field accuracy and bounded-retry failure rate survives the named edge and cost tests, not whether generated wording sounds confident.
