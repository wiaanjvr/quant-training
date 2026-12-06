# Policies and value functions

## The decision behind the method

For a toy market with three regimes whose probabilities are known, the best rebalancing rule can be computed exactly; Mira wants that exact answer as the yardstick for everything learned later. The firm must establish exactly how probability-weighted immediate reward and discounted continuation determine each action value; that is the test which turns Bellman backups into a reproducible calculation. A missing or misscaled quantity in Bellman backups can invalidate transition mass, terminal zero continuation and residuals between Bellman iterations, changing the sign, boundary or usable meaning of the result.

## Mechanism

A policy maps states to actions or action probabilities. A value function is the expected discounted return from a state under a policy, and an action value includes the next action. Bellman equations turn a one-step transition plus a continuation value into a recursion. With a known finite MDP, dynamic programming repeatedly improves or evaluates a policy.

The governing relationship can be written as

$$
V^*(s)=\max_a\sum_{s^\prime,r}p(s^\prime,r\mid s,a)[r+\gamma V^*(s^\prime)]
$$

In the worked interface, probability-weighted immediate reward and discounted continuation determine each action value. The first checks therefore target transition mass, terminal zero continuation and residuals between Bellman iterations; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

If rebalance gains 0.04 with certainty and holding gives 0.01 now plus a next-state value 0.06 at gamma 0.9, the holding action value is 0.064, so it wins despite the smaller immediate reward. A hand check gives a precise invariant: hold gains 0.01 now plus a 0.06 continuation at discount 0.9, so it is worth 0.064. The expected intermediate comes from the invariant “hold gains 0.01 now plus a 0.06 continuation at discount 0.9, so it is worth 0.064”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the Bellman backups mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for Bellman backups: probability-weighted immediate reward and discounted continuation determine each action value. Apply changes the concrete values for Bellman backups; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering Bellman backups and withholds a second ordinary case plus a failure such as transition mass, terminal zero continuation and residuals between Bellman iterations.

The private-wealth handoff uses the same concrete invariant: hold gains 0.01 now plus a 0.06 continuation at discount 0.9, so it is worth 0.064. A reviewer can reconstruct the Bellman backups intermediate from the case where hold gains 0.01 now plus a 0.06 continuation at discount 0.9, so it is worth 0.064, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because transition mass, terminal zero continuation and residuals between Bellman iterations must remain visible when the case changes.

## Diagnostics

Check Bellman residuals, policy changes and convergence tolerances. Compare the learned policy with exhaustive policy evaluation on a toy regime matrix before moving to a sampled history. The decisive diagnostic is transition mass, terminal zero continuation and residuals between Bellman iterations. For Bellman backups, place transition mass, terminal zero continuation and residuals between Bellman iterations beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Dynamic programming assumes a known and stationary transition model. The resulting exact answer is exact for that MDP, not for the market.

For Bellman backups, the main honest limit is this: exact dynamic programming is exact for the supplied finite market model, not for an unseen market. For Bellman backups, a correct value cannot resolve the substantive limit that exact dynamic programming is exact for the supplied finite market model, not for an unseen market; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of transition mass, terminal zero continuation and residuals between Bellman iterations, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which Bellman backups values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing Bellman backups mechanism; it is not a substitute for production or economic validation. Before accepting Bellman backups, trace a normal case, the boundary implied by transition mass, terminal zero continuation and residuals between Bellman iterations, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
