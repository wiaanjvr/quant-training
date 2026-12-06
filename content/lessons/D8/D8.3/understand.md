# Q-learning

## The decision behind the method

In real markets nobody hands over the transition probabilities; the agent has to learn the value of rebalancing from experience alone, and Mira wants to see how close it gets to the exact answer. The firm must establish exactly how reward plus gamma times the best next Q defines a bootstrap target, then alpha applies the TD error; that is the test which turns TD control updates into a reproducible calculation. A missing or misscaled quantity in TD control updates can invalidate visit counts, terminal bootstraps and repeated maximisation of noisy estimates, changing the sign, boundary or usable meaning of the result.

## Mechanism

Temporal-difference learning combines a sampled reward with a bootstrapped estimate of the future. Q-learning is off-policy: its target uses the maximum next-state action value even if an epsilon-greedy policy selected a different exploratory action.

The governing relationship can be written as

$$
Q(s,a)\leftarrow Q(s,a)+\alpha[r+\gamma(1-d)\max_{a^\prime}Q(s^\prime,a^\prime)-Q(s,a)]
$$

In the worked interface, reward plus gamma times the best next Q defines a bootstrap target, then alpha applies the TD error. The first checks therefore target visit counts, terminal bootstraps and repeated maximisation of noisy estimates; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

With Q(s,a) 1.0, reward 0.4, gamma 0.95 and next maximum 1.2, the target is 1.54. At alpha 0.2 the new estimate is 1.108. A hand check gives a precise invariant: Q 1.0, reward 0.4, next maximum 1.2 and gamma 0.95 give target 1.54 and alpha 0.2 update 1.108. The expected intermediate comes from the invariant “Q 1.0, reward 0.4, next maximum 1.2 and gamma 0.95 give target 1.54 and alpha 0.2 update 1.108”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the TD control updates mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for TD control updates: reward plus gamma times the best next Q defines a bootstrap target, then alpha applies the TD error. Apply changes the concrete values for TD control updates; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering TD control updates and withholds a second ordinary case plus a failure such as visit counts, terminal bootstraps and repeated maximisation of noisy estimates.

The private-wealth handoff uses the same concrete invariant: Q 1.0, reward 0.4, next maximum 1.2 and gamma 0.95 give target 1.54 and alpha 0.2 update 1.108. A reviewer can reconstruct the TD control updates intermediate from the case where Q 1.0, reward 0.4, next maximum 1.2 and gamma 0.95 give target 1.54 and alpha 0.2 update 1.108, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because visit counts, terminal bootstraps and repeated maximisation of noisy estimates must remain visible when the case changes.

## Diagnostics

Inspect visit counts, learning curves and action values from several seeds. Decay exploration, test terminal targets explicitly and compare an exact grid solution when transitions are available. The decisive diagnostic is visit counts, terminal bootstraps and repeated maximisation of noisy estimates. For TD control updates, place visit counts, terminal bootstraps and repeated maximisation of noisy estimates beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Off-policy maximisation can be optimistic, especially with noisy values. A finite market sample also has no guarantee that every state-action pair was visited; an apparently high Q may simply be an untested path.

For TD control updates, the main honest limit is this: tabular Q can be optimistic even when every visited state-action pair has a recorded value. For TD control updates, a correct value cannot resolve the substantive limit that tabular Q can be optimistic even when every visited state-action pair has a recorded value; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of visit counts, terminal bootstraps and repeated maximisation of noisy estimates, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which TD control updates values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing TD control updates mechanism; it is not a substitute for production or economic validation. Before accepting TD control updates, trace a normal case, the boundary implied by visit counts, terminal bootstraps and repeated maximisation of noisy estimates, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
