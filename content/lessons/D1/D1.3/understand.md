# The bias-variance tradeoff

## Diagnose the shape of error

The training score of the dividend model rises whenever Tobias adds depth, while the held-out score eventually falls. This is the practical symptom of a model moving from bias to variance. Bias is the systematic error of the model class even with abundant data. Variance is the change in fitted predictions caused by drawing a different finite sample. Irreducible noise remains even for an ideal rule: a later dividend decision can depend on an unobserved board choice.

At a point $x$, squared prediction error can be decomposed as

$$
\mathbb E[(y-\hat f(x))^2]
=
\big(f(x)-\mathbb E[\hat f(x)]\big)^2
+
\mathbb E[(\hat f(x)-\mathbb E[\hat f(x)])^2]
+
\sigma^2.
$$

The first term is squared bias, the second is variance and $\sigma^2$ is irreducible observation noise. These are expectations across hypothetical training samples, not quantities a single notebook can observe directly. We use patterns in learning and validation curves as evidence about them.

## What underfitting and overfitting look like

A too-rigid model has both high training and high validation loss. The curves meet at an error that remains above a plausible noise floor: additional examples cannot let the fixed model represent the missing relationship. A overly flexible model has low training loss but a persistent train-validation gap. Its coefficients, split thresholds or local predictions depend on small details of the training panel.

Neither diagnosis is completed by one point. A learning curve holds model class fixed and increases training size. If both errors remain high and close, the model is too rigid. If training error stays small while validation error approaches a larger plateau, more observations or stronger regularisation may help variance. If the validation curve changes sharply between quarters, the issue can be regime drift rather than conventional overfitting.

Validation curves vary complexity: tree depth, polynomial degree, neighbourhood size or regularisation strength. Choose complexity on held-out folds, not on training error. Prefer a simpler point when differences are indistinguishable from fold dispersion and the business interpretation remains stable.

## A numerical pattern

Consider a model at four training sizes:

| training rows | train loss | validation loss |
|---|---:|---:|
| 50 | 0.04 | 0.20 |
| 100 | 0.03 | 0.16 |
| 200 | 0.02 | 0.14 |
| 400 | 0.01 | 0.13 |

Training loss is low and the gap narrows as data increases, from 0.16 to 0.12. The model still has excess variance, and more representative data may help. Contrast this with a linear rule whose train and validation loss are both 0.18 at 400 rows. The gap is small but performance is weak: making a deeper version of the same rule is not enough; the representation must change.

For a final pair of losses 0.01 train and 0.09 validation, diagnose high variance. For 0.18 and 0.20 the train-validation gap is small but both errors are high, so the better diagnosis is underfitting. A raw 0.08 gap is not automatically bad unless the scale, direction and curve have been checked.

## Financial panels complicate the picture

Company-quarter rows are correlated. A learning curve built from random rows can move the same issuers between each successive sample. The apparent improvement may be more familiarity with company identities. Use issuer-grouped and time-aware folds, and ask what "more data" means: a longer history, more companies or more characteristics. Those samples support different generalisation claims.

Regime change can mimic bias, because the historic relationship no longer fits the later market. A flexible model can chase that change and raise both gap and instability. Report results by period and consider whether the target itself changed.

## Model selection is a controlled tradeoff

The firm should not select the deepest or most regularised setting from a single last-period score. It should compare a predefined set across the same folds, report fold dispersion, then retest the whole selection procedure. The chosen model should be simple enough to monitor, with a tolerance for how often its output changes.

The bias-variance explanation is not a claim that the selected model will forecast profit. It explains why errors arose in the sample. A dividend prediction can generalise statistically and still be economically unusable after costs, missing filings or a changed payout policy. Use the curve to improve a research workflow, not to infer an automatic investment decision.
