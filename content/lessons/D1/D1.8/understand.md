# Hyperparameter optimisation

## Choosing settings is part of the model

The model has 500 candidate settings and the best validation score is 0.79. Ingrid asks whether the validation fold has now become training data. The answer is yes for the purpose of tuning: choosing the maximum of noisy estimates consumes validation evidence. The procedure to assess is the search itself, not one score produced by the winning setting.

Grid search enumerates a deliberate set $\Theta$. Random search samples settings, which is often more efficient when only a few hyperparameters matter. Bayesian optimisation uses a surrogate and past trial scores to target promising regions. Those methods differ in where trials are placed; none removes the need for an information-safe split, a comparable budget or uncertainty.

For inner fold score $S_{k}(\theta)$ the selected setting is

$$
\hat\theta=
\underset{\theta\in\Theta}{\arg\max}
\frac{1}{K}\sum_{k=1}^{K} S_k(\theta).
$$

The apparent inner mean is upward selected. It is not an untouched estimate of future performance.

## Nested cross-validation answers two questions

Inner CV asks which setting should be used on a given outer training side. Outer CV asks how the entire "search, select and refit" procedure performs on an outer test fold. In code, every outer train fold owns a complete search object and pipeline. The corresponding outer test remains untouched. The final model can be refit on all permitted data only after this assessment, but its final production performance is not known from the outer training folds.

A held-out final calendar period is another useful boundary. Even nested CV on earlier data cannot tell how a 500-trial search behaves in a later regime. A report should contain both the nested procedure and the final test convention when enough history exists.

## A two-setting worked case

One regularisation setting scores 0.61 and 0.63 on inner folds, for mean 0.62. Another scores 0.67 and 0.65, for mean 0.66. The second setting wins on the inner evidence. Suppose the untouched outer fold scores 0.64. The honest nested assessment for that fold is 0.64, not 0.66. The 0.02 optimism is the result of selection; the number is not itself a defect.

Random and Bayesian searches need a fixed seed and trial cap so the procedure can be reproduced. A later analyst cannot claim equivalence if one model receives 50 trials and another 500. Early stopping is a selection rule too: validation used to stop training cannot later be called the final test.

## Search without fooling yourself

First define a finite, relevant domain. Log-spaced penalties, shallow-to-moderate depth and constrained learning rates are usually more meaningful than a decorative grid of thousands. Use a metric aligned with the decision and a same-fold baseline. Track failed trials, runtime and memory as part of the search.

Multiple comparisons remain. More settings make at least one lucky score more likely. A one-standard-error rule can prefer the simplest setting whose mean is within the best mean plus uncertainty, but the standard error does not solve correlation among folds. A Bayesian optimiser can focus search but can also stop in an early high-scoring region. The acquisition rule and budget need to be recorded.

Nested CV costs time and may have too few outer periods for stable inference. If the outer evidence is limited, report that limitation rather than adding more inner settings until a number looks decisive.

## What to report to Risk

Report the search space, number of successful trials, seed, chosen setting per outer fold, inner and outer scores, baseline, fold dispersion and runtime. A stable penalty chosen across periods says something different from a setting that swings by orders of magnitude.

Tuning can identify a predictive model for the observed regime. It cannot prove that the optimised relationship will persist or that a higher score yields net economic return. Transaction costs, availability and changed accounting practices remain outside the selection statistic. The final deliverable is an optimised and bounded procedure, not an assertion that the winning parameter is an economic truth.

## What a tuning log must preserve

Keep a compact record for every trial: parameter dictionary, seed, inner-fold scores, the final mean, runtime and any failure. When random search samples a broad log range, a later reader must be able to distinguish a large alpha space from ten repeated nearby values. A Bayesian optimiser must also record its initial design, acquisition choices and stopping budget. If the model selector cannot replay the search that produced the outer result, the score is no longer an auditable procedure. This audit is especially useful when two contractor reports quote the same headline but hide different numbers of attempts.
