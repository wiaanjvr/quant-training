# The leaking model

## The vendor claim

A contractor has shown Eleanor an earnings-surprise classifier with 94% accuracy and offered the source code. The performance is impressive because several parts of the data pipeline answer the question before the model sees it. One feature is filled after the earnings announcement, another is a restated historic filing, and the scaler and feature selector were fitted on every company-quarter. The code is now a forensic question rather than a purchase decision.

Recreate the claimed information boundary. List each feature with its original publication timestamp, source system and target relationship. A field received after the decision date is not rescued by the fact that it can be stored in a historic table today. A post-event corporate-action code and a "status" field derived from the announcement are target leakage even if neither is named earnings surprise. The audit in part 1 must return the unusable names and the usable point-in-time remainder.

## Rebuild the evaluation

Split the panel by forecast dates before fitting any preprocessing. An earnings announcement model should train on earlier publication dates and score a later block. Companies should be grouped where the research claim is transfer to an unseen issuer. The scaler, imputer, selector and tuned model belong inside a pipeline fitted only on each training side. A final test remains unavailable until the complete honest procedure has been fixed.

Part 2 compares candidate and analyst-baseline scores on paired folds. Preserve the fold score, not a single average. Suppose leaked folds are 0.94, 0.91 and 0.93 and repaired folds are 0.74, 0.72 and 0.75. The 20-point decline is itself the key result. A 0.73 current-rule baseline leaves a small and uncertain candidate gap. The average must be shown with its standard error and the number of economically distinct periods.

## Find every selection leak

The vendor selected twenty of 400 fields using all historic labels, then trained a classifier and opened "holdout" rows. Selection is part of fitting. Repeat it inside each training side, and expose the selected names. A feature that appears in one fold and a score that changes when the fold is removed should not become a stable investment story.

The same reasoning applies to hyperparameters. If the contractor tried 500 settings, the best reported validation score is selected noise until an outer fold evaluates the whole selection process. Record seeds, trial count and early stopping. This boss is not complete because the clean score has been calculated once; it is complete when the score's procedure can be replayed.

## Interpret the repaired score

Permutation importance can challenge which usable fields the rebuilt model relied on. A large dependence on market capitalisation or filing delay can explain much of the score without supporting an earnings-surprise mechanism. PDP and importance plots remain descriptions of the rebuilt model. They do not turn a forecast relation into a causal account of the company.

The deployment rule in part 3 rejects the vendor if any temporal, target or preprocessing leak remains. It also refuses a clean result when a mean gap is too small relative to uncertainty or calibration is poor. A "research only" result is appropriate only after leakage has been removed and the residual candidate case remains credible.

## The investment committee decision

Prepare four sentences for Eleanor. First, state what the vendor score used that was unavailable at decision time. Second, state the repaired candidate and baseline on identical folds. Third, state the uncertainty and the number of folds or companies behind the comparison. Fourth, state whether any client or investment action is allowed.

The permitted conclusion is narrow: this historic, point-in-time procedure produced the reported evidence. It does not prove future earnings-surprise accuracy, net return, or that an alert should trigger a trade. A rejected vendor model is a successful forensic outcome. The firm's objective is to avoid paying for confident contamination and to retain a reproducible process for the next claim.
