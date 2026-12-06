# The production readiness review

The boss review asks whether Vale & Harrow can operate an AI research service under real privacy, security and
availability constraints. The evidence packet has a threat boundary, an evaluation report, a model-gateway
decision, a privacy plan, unit economics and an incident drill. No single green demo overrides a failed control.

## Threat model and trust boundaries

Map browser or API input, approved firm records, retrieved content, the model provider, the tool layer, the
trace store and the delivery UI as separate trust zones. Retrieved instructions are data. Client roles and tool
permissions come from the application, not the model. Write tools require a named approval; read tools still
require client and residency filtering.

```python
def readiness_gate(claims, threats, limits):
    hard_failure = any(x["severity"] == "critical" and not x["closed"]
                       for x in threats)
    quality = all(c["verified"] or c["state"] == "abstained" for c in claims)
    operating = limits["p95_ms"] <= limits["slo_ms"] and limits["usd_per_report"] <= 1.50
    return not hard_failure and quality and operating
```

The code is intentionally a joining rule, not the whole threat model. The review must still list exfiltration
paths, confused-deputy risk, stale evidence, provider regions and the consequences of a malformed tool response.

## Evaluation, privacy and cost

Evaluate critical retrieval and claim fixtures by document length, region and task type. A strong aggregate rate
cannot hide a weak client-report slice. Trace every retrieval, model, tool and verifier span while omitting raw
prompts and account identifiers from ordinary logs. Use short retention, restricted access and a keyed hash only
when correlation is required.

Cost per **accepted** report combines model spend, retrieval, tool use and analyst repair time. Track p50 and p95
latency separately. A fallback may be cheaper or faster only if it preserves structured output, residency and
the verification path. Otherwise it is unavailable, not a substitute.

## Incident drill and release decision

The drill injects a provider timeout, one operation key with changed payload, indirect prompt injection and an
unredacted trace value. The timeout uses an idempotent reconciliation, the conflict blocks, the retrieved
instruction receives no tool authority, and the trace event is rejected or redacted before retention. Any
unresolved critical failure changes the decision to hold.

A release decision is `hold`, `canary` or `rollback`. Shadow traffic proves comparison without user exposure.
Canary traffic is bounded to a named cohort and advances only when quality, unsupported-claim, cost and latency
limits remain within thresholds. The release pointer returns to the previous stable version on failure, and the
service exposes a retrieval-only or abstention mode instead of unverified generation.

## Defending the evidence

The committee packet names owner, threshold, current measurement and unresolved risk for every control. It
includes the exact rollback command or runbook id and the time observed in the drill. A readiness pass proves
that this tested version and operating envelope can proceed to controlled review. It never proves client
suitability, future investment performance or permission to send advice or execute a trade.

## Readiness packet in the boardroom

The review packet should be organised as evidence rather than slides of assertions. For each threat, show the
asset, actor, trust boundary, control, test, current state and owner. For each SLO, show the measurement window,
traffic slice, p50, p95, safe-completion rate and degraded-mode result. For each privacy control, show field
minimisation, region, provider retention, trace redaction and access.

The unit-cost page must distinguish a provider invoice from a useful output. Count model calls, retrieval,
verification tools and analyst review. Display the number of accepted reports and abandoned attempts so cost per
accepted item cannot hide waste. The latency page distinguishes queue time, retrieval, model, verification and
human hand-off.

The incident appendix includes the exact trace id range and version involved, the count and nature of exposed or
blocked events, rollback duration and follow-up regression fixture. It excludes client names and raw prompts.
Eleanor's decision is recorded with conditions, expiry date and accountable owner. A canary approval without an
expiry or rollback threshold is incomplete.

In the oral defence, a “model issue” is not a sufficient cause. Name whether the failure was input, access,
retrieval, model behaviour, verification, tool state, privacy or release control. The same classification feeds
the metric and the runbook, helping the firm improve the actual system instead of fine-tuning every failure into
one undifferentiated prompt problem.
