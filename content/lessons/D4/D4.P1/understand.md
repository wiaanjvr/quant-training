# Financial anomaly detection

## Briefing

Operations and research need one controlled system with two different populations: transaction rows and
reported-fundamentals rows. The task is not to label fraud or broken filings. It is to rank records for
human review, explain the fields that made them unusual, and demonstrate that the queue is more useful
than a named rule-based baseline. A detector may be accurate on known labels and still overload Dev if it
produces fifty opaque alerts every morning.

The project has three gates. First, lock the point-in-time evidence boundary, reviewed labels and alert
capacity. Second, fit a robust, leakage-safe detector and retain field-level reasons. Third, compare the
model and baseline on the untouched review period and make a deploy, monitor or reject decision. No
component may read the final period's labels or feature statistics during fitting.

## Scale and population

Transactions contain amount, quantity, instrument liquidity and booking time. Fundamental statements
contain financial ratios, growth rates and disclosure dates. A single standardisation is unsafe across
those populations. Fit separate train-only medians and scales, retain the versioned transformation, and
apply exactly the same transformation to validation rows. A later correction must not leak through a row
that was unavailable at the original decision time.

Feature values can be individually plausible while combinations are impossible. A capital-intensive
company may have high receivables and high revenue, while an abrupt large receivables balance can stand
out only after sector or scale has been considered. Joint detectors such as local-density models and
autoencoder residuals are therefore compared with transparent univariate rules.

## Ranking and capacity

The operational output is an ordered queue. For a labelled review set and alert capacity $k$, precision
at $k$ is

$$
\mathrm{precision}(k) = \frac{\mathrm{confirmed\ issues\ in\ the\ first}\ k}{k}.
$$

Recall at $k$ divides those confirmed issues by all confirmed issues in the period. The appropriate
denominator is business dependent: an unattended false negative in a large trade can be more serious than
many harmless low-value cases. Base rate must accompany precision because ten correct alerts among
fifteen reviewed means something different in a period with 1% and 20% issues.

Use stable tie-breaking and preserve the model score. Report the baseline's precision at the same
capacity. A gain is deployment evidence only if the exact queue is reproducible, the reviewed labels are
complete enough to support the metric and the held-out period is representative.

## Alert explanation

A useful explanation identifies which standardised feature moved the score. For a local model, distance
and neighbour density reveal the context. For a reconstruction model, per-feature residuals reveal the
parts that the normal manifold could not reproduce. The explanation is a reason to inspect, not a
verdict. A large amount can be an unusual but correctly documented capital call.

Dev needs the record id, score, baseline score, rank, triggering fields and review outcome. Do not return
only an index: an operational queue without context encourages the reviewer to reproduce the whole
pipeline by hand. Store a concise limitations string in the result.

## Validation and decision

Choose capacity before the final run. On the untouched set calculate model and baseline precision, queue
size, the score lift and false-positive burden. Then state one of three actions:

1. deploy when model precision beats the baseline, the lift is material on the locked data and review
   capacity is not exceeded;
2. monitor when evidence is mixed and a small shadow-mode run can resolve it;
3. reject when the model does not improve the baseline or fails lineage, timing or reviewability checks.

An historical queue does not prove that future anomalies resemble the labelled sample. New products,
custodians and crisis regimes can create legitimate outliers. The final recommendation must therefore
include retraining triggers, review-volume limits and the statement that an anomaly score is not evidence
of wrongdoing, suitability failure or loss.

## Submission chain

Part 1 must make the model and baseline use exactly the same reviewed rows and capacity. Part 2 must show
the ranked record identifiers and the original feature behind each explanation. Part 3 must recompute
the held-out metrics rather than copy a prior result, then bind the decision to the stated minimum lift.
Keep score, rank, review decision and limitation together. If a record is missing from the final
population, report that missingness as a data-quality issue instead of silently moving the next record
into the queue. A reviewer should be able to take one returned identifier, locate its row and reproduce
the explanation without rerunning a different model definition. This audit chain is part of the
detector's operating control.
