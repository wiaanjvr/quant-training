# The forecast audit

## Briefing

Eleanor asks for inflation, rate and equity-volatility forecasts with intervals. For each series the audit must show an honest rolling baseline comparison, an interval, and when the more complex model does not earn a place.

The work is an integration assessment. Each part must feed the next without copying an earlier
answer. Inputs remain point in time, all forecasts are indexed by their origin and horizon, and every
result is compared on the same observations with a baseline. The deliverable ends in one of deploy,
monitor or retain-simple, not a decorative model score.

## Information boundary

Lock the last available observation for every origin. Publication dates, restatement timestamps and
label horizons are part of the evidence. Fitting the future's mean, variance or regime on today's
forecast is a leak. Where a target overlaps a test boundary, purge the overlapping training row and
keep an embargo around the cut. A held-out period is not a buffer for model selection: all choices,
thresholds and diagnostics must be fixed before its score is read.

## Mechanisms

Part 1 builds train and test origins without future data. Part 2 compares forecast loss and interval coverage with a seasonal-naive or level baseline. Part 3 combines the folds and makes one retained-model decision per series, with insufficient-evidence and no-improvement cases retained explicitly.

These mechanisms are complementary, not substitutes. Diagnostics tell you whether the assumed state
has a stable structure; validation tells you whether that structure generalises; the operational
decision tells you whether the improvement is material. An in-sample likelihood, a beautiful regime
chart or one high-scoring fold cannot substitute for the complete chain.

## Forecast and risk metrics

Use an error or probability score in the series' native unit. Compare model and seasonal-naive loss on
the same targets. For a volatility task, use realised variance and QLIKE rather than only return error.
For a regime task, measure alert delay and false-alarm pressure at a declared threshold. For interval
work, calculate empirical coverage and width by horizon; a 95% label is a design target, not guaranteed
coverage.

The sample average should not hide individual origins. Store each fold with training end, test start,
model loss, baseline loss and the number of observations. Report the worst recent fold and any
structural-break period. Selection uncertainty is narrower than economic uncertainty and neither
implies a future investment return.

## Robustness

Repeat the workflow with a neighbouring train window, a second parameter set and the baseline. A
forecast that improves only under one accidental alignment is not an operational model. Check that a
small input perturbation moves the numerical result smoothly unless the method has a known discontinuity.
A changed observation must not alter predictions issued earlier than it.

Use finite vector checks, explicit horizon checks and stable ordering. Do not impute future releases.
If there are too few origins for the selected horizon, stop and report insufficient evidence. A complete
calculation on an invalid population is still a bad audit.

## Decision

Retain the candidate when locked model loss is below baseline, interval coverage is defensible and the finding holds across origins. Monitor a small or unstable gain. Retain the baseline when the candidate is worse, too sparse or cannot improve the interval.

The recommendation is conditional on publication timing, sampling window and regime. A model can be
statistically useful and still fail the firm's operational hurdle. Conversely, no material improvement
is a valid result: retain the baseline, record the tested alternatives and define the data or regime
evidence that would justify another review.

## Submission chain

Part 1 prepares evidence and baseline diagnostics. Part 2 fits and validates the temporal mechanism
without reading the final locked rows. Part 3 recomputes the locked metrics and makes the decision.
Return plain Python values, leave caller evidence unchanged and include a limitations string that
states what the time-series output cannot prove. A reviewer should be able to reproduce one fold from
its origin and compare it with the baseline by hand.

Forecasts support research and risk processes. They are not autonomous advice or execution authority.
Client-facing use must retain the interval or uncertainty, data-release caveat and materiality rule.

## Handover evidence

For every result, retain the code version, feature release table and exact target dates. The handover
must let another analyst reconstruct one origin without using the final database state. Keep failed
parameter settings as part of the audit because they reveal whether the model was selected from a
stable region. A narrow winner surrounded by invalid or sharply worse neighbours is not an easy
replacement for the baseline, even when its locked score passes.
