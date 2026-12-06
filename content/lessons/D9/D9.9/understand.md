# Portfolio optimisation using ML

## The decision behind the method

Feeding the model's return forecasts into the optimiser produced a portfolio concentrated in the forecasts most likely to be wrong; Naledi asks where machine learning actually helps construction. The firm must establish exactly how forecast estimates enter an allocator whose constraints and covariance determine active weight; that is the test which turns predict-then-optimise sensitivity into a reproducible calculation. A missing or misscaled quantity in predict-then-optimise sensitivity can invalidate weight jumps under estimate perturbation, active constraints, turnover and covariance condition, changing the sign, boundary or usable meaning of the result.

## Mechanism

Predict-then-optimise sends estimated returns or covariance into a constrained allocator. Small forecast errors are magnified by an optimiser that concentrates where estimated risk and return look best. Machine learning is often better used to shrink covariance, cluster dependence or identify scenarios, while explicit diversification and turnover penalties constrain the final decision.

The governing relationship can be written as

$$
w^*=\arg\max_w \{w^T\mu-\frac\lambda2w^T\hat\Sigma w\},\quad 1^Tw=1,\quad w\ge0
$$

In the worked interface, forecast estimates enter an allocator whose constraints and covariance determine active weight. The first checks therefore target weight jumps under estimate perturbation, active constraints, turnover and covariance condition; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

Two equally risky assets with estimated returns 2 per cent and 4 per cent can receive a 0/100 allocation if constraints are absent. Shrinking the forecast to a neutral prior often produces a more stable 40/60 solution. A hand check gives a precise invariant: a tiny expected-return difference can flip an unconstrained two-asset solution from near zero to near one. The expected intermediate comes from the invariant “a tiny expected-return difference can flip an unconstrained two-asset solution from near zero to near one”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the predict-then-optimise sensitivity mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for predict-then-optimise sensitivity: forecast estimates enter an allocator whose constraints and covariance determine active weight. Apply changes the concrete values for predict-then-optimise sensitivity; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering predict-then-optimise sensitivity and withholds a second ordinary case plus a failure such as weight jumps under estimate perturbation, active constraints, turnover and covariance condition.

The private-wealth handoff uses the same concrete invariant: a tiny expected-return difference can flip an unconstrained two-asset solution from near zero to near one. A reviewer can reconstruct the predict-then-optimise sensitivity intermediate from the case where a tiny expected-return difference can flip an unconstrained two-asset solution from near zero to near one, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because weight jumps under estimate perturbation, active constraints, turnover and covariance condition must remain visible when the case changes.

## Diagnostics

Stress forecast shocks, compare equal weight and risk parity, inspect active constraints, turnover and covariance condition number, and validate portfolio performance after costs. The decisive diagnostic is weight jumps under estimate perturbation, active constraints, turnover and covariance condition. For predict-then-optimise sensitivity, place weight jumps under estimate perturbation, active constraints, turnover and covariance condition beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

An optimiser is not a truth detector: it precisely exploits every estimation error. Historical performance under one covariance estimate is evidence about that procedure only, not a promise that the estimated efficient frontier will remain efficient.

For predict-then-optimise sensitivity, the main honest limit is this: an optimiser can precisely exploit a wrong forecast, making a historical frontier parameter-dependent. For predict-then-optimise sensitivity, a correct value cannot resolve the substantive limit that an optimiser can precisely exploit a wrong forecast, making a historical frontier parameter-dependent; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of weight jumps under estimate perturbation, active constraints, turnover and covariance condition, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which predict-then-optimise sensitivity values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing predict-then-optimise sensitivity mechanism; it is not a substitute for production or economic validation. Before accepting predict-then-optimise sensitivity, trace a normal case, the boundary implied by weight jumps under estimate perturbation, active constraints, turnover and covariance condition, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
