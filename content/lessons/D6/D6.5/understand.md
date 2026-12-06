# Blending

## The committee's job

Blending reserves a clean chronological hold-out period for fitting a simple combiner. It spends less data and is easier to audit than full stacking when time ordering and a short panel prevent many cross-validation folds.

An ensemble is not a complexity reward. Blending uses an earlier clean hold-out period to estimate a small combiner before the final locked test. It is the practical alternative when the temporal history cannot support many stacking folds.

## Mechanism

A blend on a clean hold-out period finds a weight $w$ for $p_w=wp_1+(1-w)p_2$. With several models, convex blending constrains $w_m\geq0$ and $\sum_mw_m=1$. Time order means the combiner period follows all base-model training and precedes the final test.

Base models finish training before the blend period. Their blend predictions determine weights, then those weights remain fixed when the model processes the later test period.

## Private-wealth use

Short histories may not support cross-validation stacking; a blend can use the latest clean period and then lock weights for the next report. The blend must never see the performance period it claims to evaluate.

A downgrade warning or analyst recommendation is a research aid. It does not execute a trade. If the first model predicts [0.9,0.2] and the second [0.1,0.7], the convex weight for target [0.8,0.1] lies toward the first model. The weight is clipped between zero and one rather than allowed to extrapolate.

## Diagnostics

Report how many blend observations estimate the weights, the chosen weights, their sensitivity and the untouched final loss. Compare with equal weights and the best single base model. A selected weight of zero can be a useful pruning signal.

Report blend-window size, fitted weight, adjacent-window sensitivity, equal-weight loss and best-single loss. A weight estimated from two rows cannot be treated like one estimated from two hundred.

## Implementation pattern

```python
import numpy as np
a=np.array([.9,.2]); b=np.array([.1,.7]); y=np.array([.8,.1])
d=a-b
w=np.dot(y-b,d)/np.dot(d,d)
w=min(1.,max(0.,w))
```

The constrained scalar projects the least-squares two-model combination onto the unit interval. The resulting w belongs to the first model and 1-w to the second.

## Failure modes

A random blend split breaks calendar order. Tuning weights on the final test makes the apparent blend a form of selection. Free signed weights can offset extrapolation badly in a new regime.

A random split crosses time, while fitting w on the final test makes the locked result another training result. Signed weights can extrapolate sharply in a new market regime.

## Decision and limit

Blending is simple and auditable, but a short weight-estimation window creates unstable estimates. A materially tied result should retain equal weight or the best single model rather than a fragile precision.

Use a non-equal blend only if its later locked loss beats equal weight and the best single by a material amount. Otherwise the operational simplicity of equal weight is the decision.

## Audit checklist

Record the base-training end, blend dates, locked test dates, scalar or vector weights, constraints, neighbouring-window stability and comparison losses.

A worked blend fits w on the earlier validation period, clips it to the unit interval, and applies the same value to the locked month. Its result table retains blend loss, test loss, equal-weight loss and the best single prediction so the operational gain is visible.

If one blend observation moves w from zero to one, the weight is not stable enough to automate. Retain equal weight, report the single-row leverage and wait for another clean period rather than choosing the endpoint because it fits the newest signal.

The handover must distinguish the weight-estimation period from the locked test with dates. It then reports w, equal-weight loss and the chosen baseline for both periods, showing that the combiner was learned once and not retuned after its result became visible. A one-row blend leverage check belongs beside the locked weight, including the candidate weight and loss when that observation is removed. A neighbouring blend period should give a second weight so the narrow-window uncertainty cannot disappear. Retain the probability or forecast unit through both periods, because changing scale would invalidate the convex interpretation of the combined prediction and weight. The blend's fitted and locked targets must also carry matching horizons and the same target definition for valid comparative loss.
