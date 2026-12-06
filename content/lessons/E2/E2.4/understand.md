# Function calling and tool calling

## The firm problem

The model guesses a return on equity although a tested calculator already exists. Mira wants the model to request a narrow, typed tool call and the runtime, not the model, to decide whether that request is safe.

The deliverable is a bounded engineering function, not a chat trick. The tool-dispatch loop turns a model-proposed tool name, argument object and trusted allow-list into a structured OK, denied or invalid-arguments observation only after the application has identified the task, configuration and authorised consumer. This lesson makes that contract concrete.

## The mechanism

A tool definition advertises a name, purpose and JSON argument schema to the model. The model emits a tool request; application code validates it, enforces permissions, executes the function and returns a structured observation. The loop may repeat before a final answer. Tool use is therefore a protocol between an untrusted proposal and a trusted implementation.

The sandbox isolates the tool-dispatch loop in ordinary Python so the player can test a seemingly well-formed `delete_file` request reaching a state-changing handler without a remote provider deciding the result. The local boundary must remain correct when equity of zero, extra arguments, a missing tool name and a call-loop overflow; a future API adapter may add variability but cannot repair the contract. A provider adapter may later fill the model call, yet the application should still receive the same a structured OK, denied or invalid-arguments observation.

```python
def roe(net_income, equity):
    if equity <= 0:
        raise ValueError("equity must be positive")
    return net_income / equity

proposal = {"name": "roe", "arguments": {"net_income": 12, "equity": 80}}
tool = {"roe": roe}
result = tool[proposal["name"]](**proposal["arguments"])
print(round(result, 3))
```

Run the tool-dispatch loop and then change one input at a time. Reconstruct the exact a structured OK, denied or invalid-arguments observation from a model-proposed tool name, argument object and trusted allow-list, tool name, schema version and application implementation and the documented rates or rules. If another analyst cannot replay tool-dispatch loop from tool name, schema version and application implementation, its a structured OK, denied or invalid-arguments observation remains a demo rather than service evidence.

## Implement the production boundary

The pure function should turn validated a model-proposed tool name, argument object and trusted allow-list into a structured OK, denied or invalid-arguments observation. Keep provider, clock, cache or tool dependencies around the pure tool-dispatch loop rather than hidden inside its validated transformation. Its audit row needs the task identifier, tool name, schema version and application implementation, validation state and a safe failure reason. An adapter may add a model response or timing value, but it must not change the downstream shape of the tool-dispatch loop.

For the private-wealth tool-dispatch loop, absent evidence, prohibited intent and malformed a structured OK, denied or invalid-arguments observation require different response paths. An absent source can produce abstention. A recommendation or execution request can produce a policy refusal. Malformed data enters the bounded repair or review route. Never coerce one of these states into a normal a structured OK, denied or invalid-arguments observation merely to satisfy a JSON shape.

## Test the failure that matters

Use equity of zero, extra arguments, a missing tool name and a call-loop overflow as the main edge set. Include a seemingly well-formed `delete_file` request reaching a state-changing handler as a regression with an expected safe state, not as a screenshot. The tool-dispatch loop test must state which of its refusal, repair, route or review states occurred and preserve the record ID that produced it. A contract that passes only one attractive response is a prototype.

Evaluate tool-dispatch loop against the prior process on comparable cases, especially where a seemingly well-formed `delete_file` request reaching a state-changing handler appears. For this lesson, measure correct dispatch, denial rate for forbidden actions and argument validity and inspect its task slices; do not replace a dangerous failure with a higher average. Version tool name, schema version and application implementation whenever an input, model, schema, tool or source dependency changes.

## Cost, latency and release

Keep tool calls, observations, retries and downstream latency visible with the relevant token, request, USD, second or cache unit. Include the retries, tool calls, cache behaviour, queueing or concurrency that materially affect the tool-dispatch loop workload. A cheaper tool-dispatch loop is ineligible after a failed boundary, and a faster one is useless if the reviewer must reconstruct a model-proposed tool name, argument object and trusted allow-list.

A release record should contain the measured correct dispatch, denial rate for forbidden actions and argument validity, sample, configuration, operating budget and named human owner. successful ratio arithmetic does not authenticate the net-income and equity inputs. The returned a structured OK, denied or invalid-arguments observation from tool-dispatch loop may support research, but it cannot determine suitability or act autonomously.

Implement establishes the smallest contract. Apply uses it over realistic firm records and exposes the task's failure state. Master asks for a defensible release or refusal using correct dispatch, denial rate for forbidden actions and argument validity, tool calls, observations, retries and downstream latency and the stated boundary. The release question for tool-dispatch loop is whether correct dispatch, denial rate for forbidden actions and argument validity survives the named edge and cost tests, not whether generated wording sounds confident.
