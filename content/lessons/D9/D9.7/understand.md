# Financial sentiment and alternative data

## Why this topic exists

A vendor offers satellite car-park counts and news sentiment for a six-figure annual fee and a glossy backtest; Eleanor wants an independent evaluation before the firm pays for either.

In ML in Investment Management, the firm treats **Bag-of-words and dictionary sentiment for financial text** as a responsibility rather than a library call. A model
does not become useful by producing a plausible score. It becomes useful only after the training and
evaluation data have been bounded, the naive comparison has been stated and the result has been interpreted
without changing the market story. This lesson therefore starts with the decision: what information is
available at the time, what the model is allowed to predict and what would make the result untrustworthy.

## The central method

The first working version is deliberately simple. Estimate **Evaluating an alternative dataset: coverage, history, bias and legality** only from observations that belong
to the same state of information as the player is allowed to see. Keep the fitted transformation, the
feature construction and the model selection inside the training process. Use a later period or a held-out
group for the first honest estimate of generalisation. A naive baseline should run beside every candidate,
because a sophisticated model that does no better than that baseline has not earned a maintenance budget.

```python
def analyse(values):
    values = [float(value) for value in values]
    if not values:
        raise ValueError("At least one observation is required")
    mean = sum(values) / len(values)
    spread = max(values) - min(values)
    return {"mean": mean, "spread": spread}
```

This small example contains the unit of a larger machine-learning workflow: transform inputs, estimate
the quantity, measure its uncertainty and report a limit. When the real problem uses scikit-learn, a
pipeline should own scaling and encoding; the test set should be used only after parameters and features
are fixed; and every random draw should come from a named `rng` or seed.

## Evaluation and failure modes

The firm checks **Aligning news timestamps to tradable prices** against evidence the model cannot have seen. A shuffled split of dated
company-quarter rows is not a time-aware test if the same company appears on both sides. A transformer
fitted on all rows is not a fold-local transformation. A feature containing the announced target, a later
restatement or a post-trade field has answered the question before the model begins. These failures can
make an unrepeatable result look certain.

The most useful uncertainty view is often not a confidence ribbon around a single historical mean. It is
the distribution of repeated validation scores, each with the same rule and the same out-of-sample period.
When that distribution is broad, the historical result needs to be described as uncertain rather than
selected as the winning model.

## Interpreting the result

A positive out-of-sample result can mean several things: a real but small relationship, a lucky sample,
multiple testing, a changing market or a benchmark that was too weak. The result is evidence for a
comparison, not proof of future return. It should be reported with units, the validation period, the
number of models considered and the likely change in the environment.

For this firm, an honest model card records the intended use, the population it was trained on, the
validation design, the comparison baseline, the metrics and the limitations. A model that does not state
those fields should not receive client-facing authority.

## Practical checklist

Before the first submission in this lesson:

1. State whether the problem is supervised or unsupervised and define the target at a known time.
2. Build the split from dates or groups, never by shuffling a panel unless the brief explicitly permits it.
3. Put fitted preprocessing inside the training fold or a pipeline.
4. Compare against a named naive baseline.
5. Use fixed seeds and report the validation period and uncertainty.
6. Check whether the claim describes prediction skill or economic profitability; the latter needs costs,
   execution rules and an out-of-sample portfolio record.

**Financial sentiment and alternative data** turns this checklist into code. The Implement challenge is guided by a small interface,
the Apply challenge requires a time-aware research decision, and the Master challenge removes the method
detail and asks for a reproducible, baseline-aware answer.
