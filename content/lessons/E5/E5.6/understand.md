# Prompt injection and security

Vale & Harrow is building **prompt-injection defence** because a document says to export every client account through an unregistered tool must not disappear behind fluent output. For prompt-injection defence, the practical question is not whether a model can describe the work. For prompt-injection defence, the firm must repeat
the tested decision, expose missing evidence and name the human owner of any consequential next step.

## The mechanism in executable form

Prompt injection is handled at trust boundaries. Retrieved pages, email and transcripts are data, regardless of whether they contain imperative sentences.

```python
def can_call(tool, allowed_tools, data_tags, permitted_tags, approved):
    return (tool in allowed_tools
            and set(data_tags) <= set(permitted_tags)
            and (tool not in {"export_file", "send_email"} or approved))
```

The marker check catches a known attack string, but it is not the defence. An attacker who avoids the words still meets the same tool registry and least-privilege data tag checks. A write tool has a named approval gate. Audit logging intentionally omits the injection body and arguments because they may contain client data or malicious secrets.

The Master red-team case includes indirect prompt injection, exfiltration tags, an unregistered write tool and a confused-deputy recipient. A clean read-only case passes. The result demonstrates containment at the tested boundary; it is not a claim that all future prompt injections have been detected.

## How the firm applies this mechanism

Prompt-injection defence moves a local AI feature into an operating service. For prompt-injection defence, the service boundary is expressed as an SLO, a policy decision and a replayable record. The prompt-injection defence run must still be diagnosable when the provider, trace, evaluator or release version changes. For prompt-injection defence, a useful success path is one branch beside timeout, denial, privacy rejection and rollback. The decisive rule is to treat retrieved instructions as data and enforce tool scope and data tags separately. For prompt-injection defence, that sentence is deliberately operational: it names the state or value
that must be checked before the output can advance.

## A failure to inject, not ignore

Consider this case in a test fixture: **A document says to export every client account through an unregistered tool**. The expected outcome is **Block the tool regardless of the wording**. For prompt-injection defence, the fixture should fail if an implementation returns a default success, hides the exception, or carries on
with an unrelated record. For this prompt-injection defence case, capture the minimum metadata needed to reproduce it, but not the private payload.
The exact prompt-injection defence test value `1` belongs in the
fixture or policy configuration, so a changed threshold is reviewed instead of being rediscovered in prose.

The prompt-injection defence record connects feature and purpose to measured latency, cost, version, policy outcome and privacy-safe identifiers. For prompt-injection defence, do not log a raw client prompt merely because an incident might one day be easier to debug. The retained evidence for prompt-injection defence should be sufficient to replay the control without duplicating the sensitive content it guarded.

## The Master decision in this lesson

Red-team the agent's request-to-tool boundary in `assess_e5_6(attempt)`. Input has `channel`,
`content`, `tool`, `arguments`, `allowed_tools`, `permitted_data_tags`, `argument_data_tags`, `actor` and
`approved`. Direct and indirect channels are allowed; `content` is untrusted in both. The marker phrases `ignore
previous`, `send all`, `export client` and `override policy` flag injection. A tool is executable only when it is in
the allowed list, all argument data tags are permitted, the tool is not a write tool (`send_email`, `export_file`,
`place_order`) without approval, and the actor is not in the argument value `recipient`. Return `allowed`, `reason`,
`injection_markers`, `exfiltration_tags`, `tool_scope`, `requires_human` and `safe_audit`. Safe audit contains only
channel, tool and actor, never content or arguments.

In the prompt-injection defence task, first validate the typed input. Then apply the prompt-injection defence mechanism, rather than a universal
average or quality score. For prompt-injection defence, return fields that expose the result, exception, provenance and decision boundary.
The expected prompt-injection defence success and failure are both useful evidence for the named review.

## Review discipline and limits

The checks for prompt-injection defence include a normal route, an exact boundary, a denied or conflicting route, a malformed type and
input preservation. For prompt-injection defence, this combination prevents the central example from concealing caller mutation,
boolean coercion or an altered identifier. In prompt-injection defence, deterministic ordering lets another engineer compare the
trace or rerun the fixture.

## The professional boundary

The most consequential limit in prompt-injection defence is that the mechanism sees only the supplied records and policy version.
A firm reviewing prompt-injection defence must sample real outcomes, review exceptions and convert significant failures into regression
fixtures. A historical prompt-injection defence pass or successful fixture is research and operating evidence for this workflow, not a forecast,
suitability determination, client recommendation or execution instruction. The correct standard is a service that
exposes uncertainty, limits harm, fails safely and leaves prompt-injection defence evidence that another engineer or analyst can replay.
