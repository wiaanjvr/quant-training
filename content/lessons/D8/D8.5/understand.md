# Policy gradients

## The decision behind the method

Portfolio weights are continuous, not a menu of five choices; Mira wants an agent that outputs an allocation directly. The firm must establish exactly how the score of the sampled action is scaled by return minus an action-independent state baseline; that is the test which turns policy-gradient direction into a reproducible calculation. A missing or misscaled quantity in policy-gradient direction can invalidate zero action probabilities, action-dependent baselines and continuous weights outside the simplex, changing the sign, boundary or usable meaning of the result.

## Mechanism

Policy gradients adjust action probabilities towards trajectories with high return. The score-function identity moves a log probability in proportion to observed outcome, producing high-variance gradients because every action shares the noise of a whole trajectory. A baseline that does not depend on the current action subtracts that common noise without changing the expected gradient.

The governing relationship can be written as

$$
\nabla_\theta J(\theta)=\mathbb E[\sum_t\nabla_\theta\log\pi_\theta(a_t\mid s_t)(G_t-b(s_t))]
$$

In the worked interface, the score of the sampled action is scaled by return minus an action-independent state baseline. The first checks therefore target zero action probabilities, action-dependent baselines and continuous weights outside the simplex; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

If a chosen allocation has probability 0.25 and discounted return 0.6 while the state baseline is 0.2, REINFORCE scales the log-policy gradient by 0.4. Subtracting an action-independent baseline reduces variance, not bias. A hand check gives a precise invariant: probability 0.25 and advantage 0.4 produce a score scale of 0.2, before the policy log-probability is formed in the actual implementation. The expected intermediate comes from the invariant “probability 0.25 and advantage 0.4 produce a score scale of 0.2, before the policy log-probability is formed in the actual implementation”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the policy-gradient direction mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for policy-gradient direction: the score of the sampled action is scaled by return minus an action-independent state baseline. Apply changes the concrete values for policy-gradient direction; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering policy-gradient direction and withholds a second ordinary case plus a failure such as zero action probabilities, action-dependent baselines and continuous weights outside the simplex.

The private-wealth handoff uses the same concrete invariant: probability 0.25 and advantage 0.4 produce a score scale of 0.2, before the policy log-probability is formed in the actual implementation. A reviewer can reconstruct the policy-gradient direction intermediate from the case where probability 0.25 and advantage 0.4 produce a score scale of 0.2, before the policy log-probability is formed in the actual implementation, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because zero action probabilities, action-dependent baselines and continuous weights outside the simplex must remain visible when the case changes.

## Diagnostics

Compare raw returns with advantage-shaped gradients across many seeds. Check that continuous weights sum to one after the policy transformation and report gradient standard errors. The decisive diagnostic is zero action probabilities, action-dependent baselines and continuous weights outside the simplex. For policy-gradient direction, place zero action probabilities, action-dependent baselines and continuous weights outside the simplex beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

A successful run can be reward hacking: the policy finds a tiny simulator loophole, or concentration boosts the sampled average at unacceptable downside. A policy gradient does not optimise client suitability without an explicit constraint.

For policy-gradient direction, the main honest limit is this: lower gradient variance can still leave high portfolio downside and unsuitable concentration. For policy-gradient direction, a correct value cannot resolve the substantive limit that lower gradient variance can still leave high portfolio downside and unsuitable concentration; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of zero action probabilities, action-dependent baselines and continuous weights outside the simplex, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which policy-gradient direction values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing policy-gradient direction mechanism; it is not a substitute for production or economic validation. Before accepting policy-gradient direction, trace a normal case, the boundary implied by zero action probabilities, action-dependent baselines and continuous weights outside the simplex, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
