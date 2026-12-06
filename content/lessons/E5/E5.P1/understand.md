# Automated research workflows

This project turns the production AI lessons into a deployable research workflow. The system accepts an analyst
request, filters permitted records, retrieves sources, calls a model through one gateway, verifies claims,
assembles a draft and places it in human review. It is an engineering product with queues, traces, controls and
cost limits, not a chain of prompts.

## Reference architecture

The request enters through a synchronous API with an interactive deadline or an asynchronous job with a stable
id. Access filtering and the company or client scope happen before retrieval. The model gateway authenticates
the team, reserves quota, routes by region and capability, and records the provider version. A verification
worker binds every draft number and material claim to evidence. Delivery stores the draft, omissions and
decision owner.

```python
def route_job(request):
    if request["interactive"]:
        return ("sync", min(request["deadline_ms"], 5000))
    return ("async", "job:" + request["idempotency_key"])
```

The synchronous route includes verification and delivery overhead in its deadline. The async path persists its
state after retrieval, after tool reconciliation and after verification. Either path returns a safe degraded
notice when a required provider or evidence step cannot be completed.

## Gateway and observability contract

Each provider record names region, schema capability, health, unit cost and latency. Fallback occurs only among
records that satisfy the same task requirements. Gateway metrics carry request id, team, feature, model version,
tokens, cost and route without raw prompts. A trace span links retrieval, generation and verification with
redacted source ids, then expires under the retention policy.

Unit economics include analyst repair. A model call that saves 4p but requires ten more minutes of review has a
higher cost per accepted research job. Record p50 and p95 latency, throttles, timeouts, retries, unsupported
claims, privacy blocks, accepted drafts and abandoned drafts.

## Failure tests and release path

Inject provider timeout, quota exhaustion, indirect prompt injection, stale source, malformed structured output
and trace-field leakage. A timeout retries only through the job's stable key. Quota and region failures block
without borrowing another team or location. A retrieved instruction never grants tool access. A stale claim is
abstained rather than replaced. Malformed output enters the verification failure queue.

Run fixtures in CI, then shadow traffic, then a small canary. Release gates cover overall and slice quality,
critical claim errors, privacy events, cost per accepted job and p95 latency. The canary can advance, hold or
point back to the previous version. Incident response records the affected release, exposure, owner and runbook.

## Final operating decision

The project ends with an architecture decision record and a working path through the workflow. It states which
jobs are synchronous, which are queued, what data leaves the firm, what the trace retains and where the analyst
must sign off. A controlled pipeline can prepare research faster; it cannot make a client decision or send an
investment instruction.

## Production workflow evidence

The project dashboard links each job to team, purpose, route, model provider, prompt version and verification
state. It shows queue age for asynchronous work, deadline pressure for synchronous work, token and retrieval
cost, retries and the release cohort. A job can be fast and still fail because a claim is unsupported or a region
policy is violated.

The gateway's audit record never stores raw provider credentials. Credentials remain in the secret system; the
trace stores only provider id and a key version. The verifier emits claim ids and evidence ids, allowing an
incident reviewer to inspect the disputed source without copying every passage into general logging.

Capacity tests cover a burst of interactive requests and a large batch job. The interactive test checks that a
quota error or slow provider degrades to a bounded notice. The batch test checks queue retention, checkpoints and
resume after a worker restart. Both measure safe completion and abandonment, not only HTTP status.

The final cost model should evaluate a smaller model, cached retrieval and route-specific batching on the same
fixture set. A change is accepted only if quality, privacy and p95 latency remain inside policy. The architecture
decision record explains what was not automated, especially regulated communication, client suitability and any
irreversible external operation.

## Operational handover

The handover names support ownership, provider quota owner, privacy contact and incident commander. It includes
how to pause intake, inspect a queued job, invalidate a model release and verify that no protected prompt was
written to the ordinary trace store.
