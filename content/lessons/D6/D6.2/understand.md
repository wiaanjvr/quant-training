# Boosting revisited

## The committee's job

Boosting trains weak learners sequentially. Each new learner is directed at the errors of the existing committee, reducing bias but retaining a route to noisy-label overfit. Shrinkage and early stopping constrain that path.

An ensemble is not a complexity reward. Boosting is a sequence of weak corrections to downgrade predictions. Each weak learner receives the current sample weights, so a disputed vendor label can steer many later trees.

## Mechanism

AdaBoost selects weight $\alpha_m=\tfrac12\log((1-\epsilon_m)/\epsilon_m)$ for weak classifier error $\epsilon_m$. Misclassified row weights multiply by $e^{\alpha_m}$ and correct rows by $e^{-\alpha_m}$, then normalise. Gradient boosting instead fits each learner to a negative-loss gradient.

At round m, the learner sees training rows only. Its weighted error produces alpha, then training weights update for round m+1. The validation loss curve chooses stopping without reading test labels.

## Private-wealth use

A model should not become certain that a disputed downgrade is true merely because it appears unusual. A boost audit exposes which rows acquire the largest weights and whether clean-label evidence survives.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. With four equal weights and two wrong rows, weak error is 0.5 and alpha is zero. At error 0.25, alpha is half the log of 3 and the wrong rows become twice as likely as a group before re-normalisation.

## Diagnostics

Track train and untouched validation loss by tree, inspect the first early-stopping point, and compare performance on known clean and disputed labels. Learning rate, depth and rounds must be tuned together. A small validation set can make the stopping rule itself unstable.

Plot train and validation loss by round, inspect largest sample weights, and repeat with disputed labels removed. Early stopping is a stopping point, not proof that the clean-label graph is stable.

## Implementation pattern

```python
import numpy as np
weights = np.array([.25,.25,.25,.25])
wrong = np.array([0,1,0,1], dtype=bool)
error = weights @ wrong
alpha = .5*np.log((1-error)/error)
updated = weights*np.exp(alpha*np.where(wrong,1,-1))
```

The update requires non-trivial weak error between zero and one. It must be normalised after exponentiation so the next round still interprets the values as sample probabilities.

## Failure modes

Boosting can dedicate many learners to label noise or rare conflicts. Large weights on uncertain vendor labels increase sensitivity. A late stopping point often leaves a low training loss and a deteriorating holdout loss.

A boosted model can spend rounds on label conflicts, outliers and a small disagreement between vendor feeds. More depth and smaller shrinkage can delay the visible overfit without removing the evidence problem.

## Decision and limit

Boosting reduces bias by sequential correction, not by producing trustworthy labels. Report learning rate, stopping round and sensitivity to label quality before use.

Retain an early-stopped ensemble only when the validation curve improves the simple baseline and the selected round remains sensible after disputed rows are removed. A clean model is not created by fitting noise harder.

## Audit checklist

Record learner error, alpha, row weights, learning rate, depth, stop round, disputed-label sensitivity and held-out loss. Check the hardest rows before approving a vendor-dependent model.

A worked weak learner with error 0.25 receives alpha about 0.549 and increases the relative weight of each wrong row. The next tree is trained on those new weights, while the accumulated validation loss determines where the sequence stops. The final vote is the signed sum of per-round alpha and weak prediction.

If disputed labels become the highest-weight rows for every later round, stopping at the smallest validation loss can still memorialise vendor error. Refit after correcting or excluding a documented sample and report the changed weights before interpreting the downgrade probability.

The handover should show the weak learner, its weighted error, the new alpha and the top changed row at stopping. That sequence makes boosting bias reduction visible and prevents the final probability from becoming detached from its noisy-label sensitivity. A later review can reproduce the chosen round and its row-level evidence, including the disputed label status. Compare the same stopping round on a clean-label subset and keep any changed probability visible in the model card, with the affected company identifier, reporting quarter and selected boosting round, shrinkage value and seed attached.
