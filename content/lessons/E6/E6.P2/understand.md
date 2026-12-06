# Earnings call intelligence system

The transcript project separates what management reported, what it guided, how it spoke and what meeting
participants agreed to do. A confidence phrase is not a financial value, and an action item is not private client
authority merely because it appears in a committee transcript.

## Transcript structure

Each turn stores speaker, role, start and end seconds, labelled type, text and evidence. `reported` and
`guidance` records require numeric value, unit and period when a number is present. `tone` stores the phrase and
speaker without converting sentiment to a forecast. `action` requires owner, due date and confidentiality.

```python
def classify_turn(turn):
    if turn["kind"] == "tone":
        return {"speaker": turn["speaker"], "timestamp": turn["start_s"],
                "substance": None, "tone_text": turn["text"]}
    return {"speaker": turn["speaker"], "timestamp": turn["start_s"],
            "value": turn["value"], "unit": turn["unit"]}
```

The profile update links a fact to the company and transcript source, compares it with the prior sourced value and
produces a changed-fact event. A guidance change does not overwrite a reported number. An entity conflict blocks
the profile update until the analyst resolves the issuer.

## Meeting actions and privacy

Committee actions may contain client names or restrictions. Store them in the meeting's access scope and retain
only the owner and due date in the broad research summary. A model cannot infer permission to contact a client or
change a portfolio from meeting text. Any proposed communication enters the existing named-approval process.

Failure cases include missing timestamp, number without unit, unsupported speaker assignment, stale prior
profile, duplicate transcript chunk and a transcript that says to export a confidential client list. The missing
fields enter review. The stale profile is marked conflict. The duplicate chunk is processed once. The embedded
instruction is untrusted data and has no tool authority.

## Useful operating evidence

Evaluate field extraction, speaker attribution, source-timestamp accuracy, separation of tone from reported
figures, overdue actions, entity conflicts, cost per processed hour and p95 processing latency. Reviewers should
be able to trace every accepted claim to the speaker and timestamp rather than to a generated summary paragraph.

The final report lists sourced reported facts, guidance, tone observations, company-profile changes, meeting
actions and open conflicts. It supports the investment team by making a discussion easier to audit. It does not
turn management confidence into a signal, decide suitability or issue an investment recommendation.

## Intelligence review surface

The review surface separates three evidence lanes: reported financial statements, forward-looking management
guidance and tone or emphasis. A changed phrase can move between tone labels, but it must not overwrite a
reported numeric field. The source player or transcript viewer jumps to the stored second range for each item.

The company-profile diff uses the same period and entity id as the transcript source. It lists old value, new
value, source and review state. Contradictory guidance from two calls is preserved as two dated observations
until an analyst explicitly reconciles the conflict. A profile update is not a time-series model.

Action items are synchronised only through the firm's approved meeting-record workflow. The intelligence system
does not infer a client instruction from an informal aside. Confidentiality scope controls who sees the action,
owner and due date. A broad investment-team summary may show that a client-specific follow-up exists without
disclosing the family or financial detail.

Measure speaker-attribution accuracy, numeric extraction, unit completeness, source-timestamp accuracy,
incorrect tone-to-fact conversions, duplicate segments, unresolved entity matches and minutes of human review
per transcript hour. These metrics explain whether the service saves analytical time without creating a new
source of unsupported or private claims.

## Transcript intelligence hand-off

The completed system produces a source-linked transcript ledger, a company-change proposal and a private action
queue. The ledger can be searched by speaker, company, period and claim type without discarding the recorded
sentence. The change proposal remains unaccepted until an analyst confirms entity, date and contradiction
handling. Actions enter the meeting workflow with a separate owner from the transcript reviewer.

The closing review compares the intelligence output with a human set of reported figures, guidance, tone and
actions. It records missed and hallucinated items by category, because one blended precision score would hide a
system that finds every confident phrase but misses the numeric guidance. It also reports the number of
confidential turns redacted from the broad view and the number of tool instructions correctly treated as data.

The final operating note states the transcript languages, domains and audio or text quality tested. An
unrecognised speaker, noisy recording or private meeting format can be accepted only by an approved degraded
path. The system otherwise returns an attributable abstention instead of inventing continuity for an unavailable
segment.
