# Stock classification models

## The quarterly research filter

Research wants every company in the universe placed into a provisional quality tier each quarter. Analysts will use the tier to prioritise files, not to execute a portfolio change. The project therefore needs a point-in-time feature contract, a time-grouped evaluation, calibrated probabilities and a monitored handoff. A simple model card without these operating parts is not a complete project.

Part 1 creates a quality feature record from debt/equity, return on equity and payout cover. Every source has an `available_on` date. A record published after the decision date is rejected, and zero denominators remain visible as data-quality failures. Train-only scaling belongs in the pipeline rather than being computed over the final quarter.

## Targets and class imbalance

Quality tiers are ordered research labels, not objective market outcomes. Define the rule that produced each historic tier, the analyst population and the period. A forest or boosting model can estimate these labels, but a later analyst's changed rubric creates target drift. Keep the class prior and count for each tier in every fold.

Part 2 evaluates accuracy, Brier score and rare-class recall. Accuracy can be strong while the least common tier is never predicted. The probability associated with a tier must also be calibrated for a later quarter. If A is the rare high-quality tier, zero recall is a direct reason to qualify the output even when average accuracy improves.

## Honest validation and reasons

Hold each later quarter and company group out according to the stated generalisation claim. Fit scaling, imputation, selection and tuning in the fold's training side. Compare the candidate with a naive prior-tier rule or analyst screening rule. Report paired differences and dispersion; a small mean lift with wide period variation does not justify a platform change.

Use permutation importance on the held-out period, not training impurity, to check the reasons. A forest's gain-based importance may favour a high-cardinality field, while a boosted model can overfit a residual pattern. Keep the top reasons, their source dates and analyst plausibility in the handoff. PDP or an SVM distance is a model description and cannot be presented as a causal quality mechanism.

## Decision and monitoring

Part 3 chooses `pilot_review_filter` only if accuracy improves materially, calibration stays inside the specified limit and no named group falls below rare-class recall. Otherwise it returns `research_only`. A later low-recall sector remains a blocker; hiding it inside aggregate accuracy violates the project use.

The production-facing handoff stores the model version, feature definitions, filing cut-off, class counts, score thresholds, subgroup metrics and analyst override count. Reproduce one historic quarter before release. A late filing should be versioned or rejected, not silently pulled into the old quarter.

## What the analyst may do

A returned tier can reorder a reading queue and explain which measurable ratios drove the model. It cannot state that a class-A company is suitable, will outperform or has no fundamental risk. Analysts can override the filter, and the project should monitor why they do.

The deliverable is a research process with an evidence boundary and a maintenance contract. It is successful when a future quarter can be replayed, a bad subgroup is visible and the firm can return to the baseline. It is not successful merely because the last historic score is high.
