# The dividend-cut early warning

## A probability for a watch list

Camille wants holdings that may cut an ordinary dividend to reach adviser review before an income client is surprised. The model does not choose whether to sell, reduce income assumptions or contact a client. Its allowed job is to rank a bounded list of holdings for analyst review. That business use determines the target, metric and final decision.

Define a cut as a published ordinary dividend reduction by the specified percentage within the chosen horizon. Each row is a company-quarter with sector, payout cover, leverage, cash conversion, publication date and the target as it becomes known. Current statements cannot overwrite values unavailable on the quarter's decision date. Part 1 constructs a design row with an intercept, financial features and a reference-coded sector.

## Regularisation and the analyst rule

Correlated payout and leverage fields can produce unstable ordinary coefficients. Ridge can stabilise a group and Elastic Net can give a sparse candidate, but neither removes sector confounding or selection risk. Tune them inside time-aware folds, and compare with the simple analyst payout-cover rule on the same holdings and periods.

A score without class cost is incomplete. Accuracy can hide cuts in an imbalanced universe. Part 2 computes F1 and Brier score for a named threshold and the baseline classifications. In a real report, recall and alert count set the watch-list capacity; Brier and probability bins test calibration. A classifier that has an attractive F1 but predicts 40 false alerts per quarter can be operationally unusable.

## Fit the probability to the action

Choose thresholds on inner or validation evidence, never on the final later test. If the model has 0.80 in a positive-probability bucket but only half of comparable cases cut, the class threshold may still rank companies while the probability number is overconfident. Calibration must be fixed or qualified before an adviser hears a percentage.

The three-part boss makes the distinction visible. Part 1 rejects bad feature definitions. Part 2 returns the candidate and analyst metrics. Part 3 decides `adviser_review` only when F1 improves by a material amount, calibration is acceptable and the false-alert capacity is large enough. Otherwise the existing analyst rule remains the operating baseline.

## Failure cases to preserve

A missing or zero payout denominator cannot silently become strong cover. A later filing cannot be pulled backward. A company's many quarters cannot be treated as independent samples if the same firm is in train and test. A regularised coefficient of zero is a fitted selection, not a p-value or proof that the fundamental is irrelevant.

The threshold also changes the client workflow. Lowering it increases false alerts and can create review congestion; raising it misses more cuts. The decision is cost-aware, so the code returns a review policy rather than just the cut label.

## Final communication

The adviser-facing sentence can say: "For this later validation period, the model supplied a calibrated warning list with 0.78 F1 and did not exceed the eight-alert review capacity; the analyst payout rule scored 0.65 F1." It cannot say: "This company will cut its dividend."

Keep the limitation attached to every output. The event definition, base rate, company circumstances, filing timeliness and regime can change. Historical calibration is not future certainty, and the model never recommends a sale or suitability action. Its useful authority ends at a documented research review trigger.
