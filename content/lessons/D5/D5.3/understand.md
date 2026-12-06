# Temporal validation

## The forecast question

Temporal validation is a simulation of availability, not merely a sorted train-test split. Every transform, parameter search and baseline must be recomputed at an origin. The final origin's horizon is the audit boundary; later rows must not be used to tune the model's release-time state.

A temporal fold is a rehearsal of what a meeting knew. The forecast origin, horizon, publication cutoff and model selection date are as important as the metric.

## Mechanism

Temporal validation forecasts only from an origin after the training history. Rolling-origin folds move a fixed training window, while expanding folds retain history. Purging removes rows whose label interval overlaps a validation boundary, and an embargo prevents near-time observations from entering through adjacency.

For origin $t$, fit on $i\leq t$, predict target realised at $t+h$, then advance to the next origin. A scaled forecast skill score can be $$1-\frac{\operatorname{Loss}_{model}}{\operatorname{Loss}_{baseline}}.$$ A value above zero beats the baseline on this loss; it remains conditional on the chosen dates.

In an expanding 24-month fold with a three-month target, training ends before the target begins. If the target spans three months, purge any prior label whose realisation overlaps that boundary and add the agreed embargo.

## Private-wealth example

A rate or cash-flow forecast should be as it would have been at each allocation meeting. Use only released information on that date. A good average hides a period when liquidity needs were high, so report whether each fold beat the current seasonal-naive process.

Six origin MAEs 0.2, 0.3, 0.1, 0.4, 0.2 and 0.3 average to 0.25. Reporting only the best 0.1 fold removes the uncertainty that the operational process actually faced.

## Diagnostics

Retain every fold's MAE or log score, not only an average. Inspect training-to-test gaps, changing variance, fold concentration and uncertainty across origins. A one-step model may look strong while multi-step errors compound.

Report every fold, the train end, test start, model loss and baseline loss. Rolling and expanding scores can differ during a regime change; neither should be averaged across non-comparable horizons without labels.

## Python workflow

```python
train_end = 24
test_dates = [25, 26, 27]
assert train_end < min(test_dates)
```

The assertion checks order only. A non-zero label horizon may still require purging dates earlier than 24, so the label construction must be audited alongside the index order.

## Failure modes

Shuffling dates trains on future calendar conditions. Grouping by company but not time still leaks aggregate regimes. Features such as rolling means can read a holdout row when the transformation is fitted outside the fold, and overlapping labels can contaminate both sides of a cut.

A global scaler sees later range and a shuffled fold includes future rate regimes. The walk-forward split can look chronological while preprocessing and hyperparameter search have already crossed its boundary.

## Baseline and interpretation

The release-time last value or same-season value is recalculated at every origin. A candidate's skill uses that same exact target vector, not a baseline fitted after seeing the test.

Out-of-sample in historical simulation is not future out-of-sample. Structural breaks, revisions and implementation delay can change the score. A skill score does not become profitability without a use rule, costs and risk constraints.

A positive walk-forward skill supports this historical simulation. It says nothing about a new publication delay or future data revision until those events are represented in the validation process.

## Delivery checklist

Verify origin order, target horizon, purge, embargo, fold-local transformations, parameter grid and baseline availability. Keep the final origin untouched until the model procedure is fixed.

A worked origin table records the day a transform was fitted, the first target day and the embargo rows removed. Reproducing one fold from that table proves the sequence; reproducing only an aggregate score does not. The table is therefore the primary validation evidence before any skill number.

Change a test origin by one week while keeping the horizon fixed. If a different future regime now enters training, the resulting score change is a boundary sensitivity to report, not a reason to select the better-looking week.

The fold ledger should show every training start, purge boundary, test target and baseline input. A reviewer can then reconstruct a disputed origin rather than accept a convenient average across incomparable windows. Each target carries its named forecast horizon.
