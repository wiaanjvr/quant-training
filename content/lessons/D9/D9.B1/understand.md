# The signal that stopped working

## Diagnose before deciding

A stock-ranking model that once looked strong has lagged for a year. The technical task is to determine what changed without manufacturing a single story. Research overfitting, crowding, missing or restated data, altered costs, factor crowding and a changed market can all lower live performance. The boss therefore connects three parts: a diagnosis of decay, a drift-and-cost report, and a governed retrain, retire or controlled-review decision.

Part 1 compares aligned research and live metrics on the same target horizon. A classifier score, information coefficient or quantile spread is not meaningful if the new window contains a different point-in-time universe or a new label definition. Coverage share records how much of the intended population the live system actually sees. Discovery trials enter the analysis because a shortlist of strong backtest results is easier to produce after thousands of transformations than from a preregistered candidate. The `trial_adjusted` field is deliberately a diagnostic: it does not prove the cause of the live gap.

For metric vectors $m^{research}$ and $m^{live}$, the per-metric gap is

$$
d_j=m_j^{research}-m_j^{live}.
$$

The sign matters, but so does the support behind each value. Ten balanced research years and one live regime year are not symmetric samples. The function keeps the vector of gaps and coverage rather than reporting only the largest decline. That trace lets Part 2 separate a broad evidence problem from a change in one particular outcome.

## Drift and net economics

Part 2 calculates two different quantities. Population stability index, or PSI, compares reference feature shares $p_b$ with current shares $q_b$:

$$
PSI=\sum_b(q_b-p_b)\ln(q_b/p_b).
$$

A high PSI is an input-population warning. It does not say that the feature-outcome relation changed, and a low PSI does not prove the relation stayed constant. Concept drift needs delayed live outcomes. Data-quality or vendor coverage changes may therefore trigger investigation without requiring immediate retraining.

The economic question is separate. A gross long-short or ranking spread must use observed turnover and a stated round-trip convention. If $S_g$ is gross spread, $T$ is turnover and $c$ is one-way cost, one practical rule is $S_{net}=S_g-2cT$. A predictive rank can remain statistically positive and still create a negative net result. The drift report passes `psi_change`, `net_spread`, turnover and an action to Part 3 without forcing PSI and economics into one score.

## The retrain, retire or review rule

Part 3 receives decay, net increment, PSI, explanation stability and a cost-stability flag. Retiring is appropriate when a deteriorated signal is not economically positive after costs. Retraining is considered only when net increment remains positive, drift is material, explanations are sufficiently stable and the implementation cost assumption is not itself changing. Otherwise the signal remains on controlled review with the old model, a simple fallback, or both.

Explainability supports this governance decision but does not replace it. A SHAP-style decomposition may show that the same features contribute in a different direction, or that one highly correlated accounting feature dominates. Contributions remain model- and background-specific. They can locate a hypothesis for investigation, but not prove the economic mechanism or tell the committee to execute a trade.

Any retraining must be a new research project with point-in-time data, a time-ordered holdout, feature selection inside validation and the full discovery log. Tuning on the live year that exposed the problem would turn that diagnostic period into training data. The committee should ask what earlier model, simple ranking rule or no-signal portfolio the retrained model must beat in the next untouched period.

## Diagnostics and failure states

Use period-level live ranking performance, not only rows; two thousand company-months from forty market dates are not two thousand independent trials. Plot input availability and missingness by vintage, since a vendor revision can change the apparent history. Review calibration or rank residuals by sector, size and regime. A stable aggregate can hide a concentrated failure in the segment the firm trades.

Check alert ownership as part of the model. A drift warning without a reviewer, label delay or fallback is not monitoring. The same is true of a retraining trigger with no stop condition. If costs break the net signal, retire or restrict it rather than relabelling the change as benign. If PSI fires with unchanged performance, investigate the input process before fitting a new model. If explanations collapse while costs remain stable, treat that as a reason to challenge the signal definition and feature attribution.

## Honest committee conclusion

The live year is evidence about one deployment, not a verdict on every machine-learning use. The signal may recover, remain unimplementable or prove dependent on a former coverage regime. The final memo must say which evidence supports retraining, retirement or controlled review and what later observation could change that decision. Historical research performance is not proof of future results. A newly fitted model, a positive holdout or a stable explanation also fails that proof. Vale & Harrow can only justify continued use through bounded evidence, monitored assumptions, explicit costs and a retirement path.
