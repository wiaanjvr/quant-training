# Ensemble optimisation

## The committee's job

Ensemble optimisation estimates non-negative model weights under a sum-to-one constraint. Pruning removes models that do not improve held-out loss enough to justify compute, latency and governance cost.

An ensemble is not a complexity reward. The eleven-model committee has a maintenance budget. Ensemble optimisation asks which non-negative weights and which removals materially change locked prediction error after visible cost.

## Mechanism

For held-out prediction matrix $P$ and target $y$, convex ensemble weight optimisation solves $$\min_w\lVert Pw-y\rVert_2^2\quad\text{s.t. }w_m\ge0,\ \mathbf1^\top w=1.$$ Diversity can support zero or small weights. Add a cost term $\lambda c^\top w$ only when cost and loss share defensible units.

Weights are estimated on designated selection folds; the final period receives only the locked result. No test target is allowed to re-optimise the materiality or cost scale.

## Private-wealth use

Ingrid wants models that earn maintenance cost. An ensemble with two retraining-hour models and a negligible loss gain should not replace a single transparent model without a materiality rule.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. Prediction columns may achieve a one-unit weight on model A and zero on B with zero loss. A 0.01 cost on A can still be acceptable if equal weighting loses 0.05, but immaterial pruning should not remove a stable alternative.

## Diagnostics

Use a fold-local estimate, compare the convex solution with equal weight and the best single model, and repeat the selection under bootstrap or fold perturbations. Report selected models, zero weights, loss, complexity cost and runtime.

Repeat the simplex fit across folds, inspect active weights and compare the pruned committee with equal weight and the best single model. Report latency, retraining time and dependency count beside loss.

## Implementation pattern

```python
import numpy as np
p=np.array([[.8,.2],[.2,.8]]); y=np.array([.8,.2])
weights=np.array([1.,0.])
loss=np.mean((p@weights-y)**2)

```

The weights define a convex forecast and sum to one. They are a point-in-time optimisation result, so their zeros do not prove that another fold or regime cannot use those models.

## Failure modes

Optimising eleven weights on a tiny holdout produces a fit rather than stable selection. A model with zero weight can still be needed in a future regime, so pruning is conditional. Treating training seconds and predictive loss as directly interchangeable requires an explicit utility scale.

Small holdout periods can fit extreme weights to accidents. Treating compute minutes and predictive loss as if they share a unit also manufactures a costed optimum without an agreed materiality scale.

## Decision and limit

A pruned committee is a point-in-time operational decision. Keep a rollback model, monitor newly sparse regimes and do not claim the selected weights transfer across market states.

Prune a model only when the locked loss remains within the materiality rule, the weight is consistently negligible and the cost saving is operationally real. Retain rollback coverage for sparse regimes.

## Audit checklist

Persist model versions, fold weights, active set, equal and best-single losses, materiality, latency, dependency cost, rollback model and the evidence that would reopen pruning.

A worked optimisation compares the pairwise convex weights, records the minimum-loss simplex point and adds a materiality-scaled cost. Removing a zero-weight model is tested by recomputing locked loss rather than assuming that the optimiser's zero is operationally harmless.

A model with a positive weight only in the selected fold may be compensating for one regime event. Recompute neighbouring fold weights and test a held-out adjacent period; retain rollback when the active set changes more than the business decision allows.

The optimisation report should state active weights, removed model, predictive gain, added or saved retraining cost and the retained rollback. Those fields turn pruning from a numerical zero into an operational decision. A future regime review can then reopen the same materiality rule rather than rebuild the committee from memory, preserving the original utility units and active-set threshold, and matching the cost to one common reporting period. The locked period should be rerun without the removed model to prove the loss remains inside the accepted margin, with the neighbouring active set shown beside it. Show the cost contribution of every active weight so a zero-loss prune is not confused with a cost-free system. The removed model's vendor and monitoring dependencies should remain in the audit.
