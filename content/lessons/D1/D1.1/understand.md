# The learning problem

## Begin with the firm's decision, not the algorithm

Eleanor has four apparently unrelated requests. Risk wants companies most likely to breach a covenant, Research wants groups of businesses with similar economics, Dev wants a system to spot an unusual settlement message, and Operations wants to choose an action when each response changes later queues. The phrase "use machine learning" does not choose a method for any of them. The first task is to state the decision, the observation time and the evidence that will exist when that decision must be made.

A useful framing document contains five fields: population, unit of observation, target or reward, decision date and permitted action. For the covenant request, the unit can be one company-quarter and the target is whether a defined covenant measure will fall below its threshold during the next two quarters. For the settlement request, the row can be a message and the target is a reviewed urgent-or-routine label. Those are testable outcomes. "Find a better company" is not a target.

## Four learning contracts

**Supervised learning** has labels supplied for examples. It learns $f(x)\mapsto y$, where $x$ is available at the prediction time and $y$ is observed later. The example is a labelled history of dividend cuts. **Unsupervised learning** has no target: it estimates structure such as clusters or distances in $x$. It can group companies by balance-sheet shape, but a cluster is not by itself a risk rating. **Semi-supervised learning** uses both labelled and unlabelled observations, which is appropriate only when many observations share a defensible population and the extra unlabelled structure helps rather than hides label drift.

**Reinforcement learning** has no fixed row-to-label task. An agent chooses actions $a_t$, sees state transitions and receives a reward $r_t$. It is only appropriate for a repeated sequential decision in which the reward and constraints can be specified. A classifier that flags a failed trade is not reinforcement learning merely because a person responds to the flag.

## Construct a target and a baseline

The target definition must be observable after the decision and reproducible from data. It needs a horizon, exact event rule and treatment of missing outcomes. A dividend "concern" is ambiguous; "ordinary cash dividend per share reduced by more than 25% within 365 days" is auditable. The target must not be reconstructed from fields that were only known after the event.

The baseline is the current decision made simply. For a rare covenant event it may be the analyst rule "interest cover below 2.0 and cash conversion below 0.8". For a continuous margin forecast it may be last year's margin. For classification it may be the training prior. A model's score is meaningful only against the same dates, rows and metric. The naive comparison is not there to be weak. It is there to measure whether extra machinery changes the firm's decision.

```python
def choose_paradigm(label_coverage, sequential_actions):
    if sequential_actions:
        return "reinforcement"
    return {
        "all": "supervised",
        "some": "semi-supervised",
        "none": "unsupervised",
    }[label_coverage]
```

## Four worked tickets

The covenant ticket becomes supervised learning only after the exact breach definition and 24-month as-of target are fixed. Client clustering remains unsupervised and should be described as segmentation, not creditworthiness. The urgent-message detector is supervised because reviewed historical labels exist, but its base-rate baseline matters more than raw accuracy. If Operations proposes an action system for queues, reinforcement learning needs a safe simulator, transition model, costed reward and hard limits before any policy is trained.

Common failure modes are an outcome label that has already been revised into the feature row, a target that would not exist at model-run time, a metric that ignores the intended action and an unmeasured population shift. Semi-supervised learning is not a remedy for a wrong target, and more data do not rescue an impossible decision boundary.

## What the firm may conclude

A framing exercise can rule a request in or out without fitting a single model. If Research cannot define a stable company-quarter outcome, the honest next step is data work, not a model. If a cluster is useful as a way to organise review, that is its use: it does not establish a future return. The notebook should therefore state one intended action, one prohibited action, a baseline, an information cut-off and the principal limitation.

None of these paradigms authorise trades or advice. A prediction or cluster enters Vale & Harrow's research process; analysts remain responsible for the economic interpretation and every client-specific decision. The output of this lesson is a model contract strong enough for a colleague to challenge before data science begins.
