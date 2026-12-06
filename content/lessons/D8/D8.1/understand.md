# Agents, environments and the decision loop

## The decision behind the method

Naledi rebalances by rule of thumb; Mira proposes treating rebalancing as a sequence of decisions and asks what the state, the actions and the reward would have to be. The firm must establish exactly how state, action, next state and costed reward must be available at the same decision boundary; that is the test which turns Markov decision design into a reproducible calculation. A missing or misscaled quantity in Markov decision design can invalidate omitted holdings, terminal handling and a reward that rewards gross churn, changing the sign, boundary or usable meaning of the result.

## Mechanism

A Markov decision process names states, actions, transition probabilities, rewards and a discount factor. The Markov property says the current state is sufficient for the future distribution only if it contains every relevant quantity, including position, costs and constraints. The agent observes, acts, receives a reward and enters a next state; the designer, not the agent, owns that interface.

The governing relationship can be written as

$$
G_t=\sum_{k=0}^{\infty}\gamma^kR_{t+k+1},\qquad 0\le\gamma<1
$$

In the worked interface, state, action, next state and costed reward must be available at the same decision boundary. The first checks therefore target omitted holdings, terminal handling and a reward that rewards gross churn; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

A reward of 1 now, 2 next period and -1 after that with gamma 0.9 has return 1 + 1.8 - 0.81 = 1.99. A return metric that ignores trading costs makes the agent prefer churn because every gross opportunity looks free. A hand check gives a precise invariant: rewards 1, 2 and minus 1 with discount 0.9 yield 1 + 1.8 - 0.81, or 1.99. The expected intermediate comes from the invariant “rewards 1, 2 and minus 1 with discount 0.9 yield 1 + 1.8 - 0.81, or 1.99”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the Markov decision design mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for Markov decision design: state, action, next state and costed reward must be available at the same decision boundary. Apply changes the concrete values for Markov decision design; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering Markov decision design and withholds a second ordinary case plus a failure such as omitted holdings, terminal handling and a reward that rewards gross churn.

The private-wealth handoff uses the same concrete invariant: rewards 1, 2 and minus 1 with discount 0.9 yield 1 + 1.8 - 0.81, or 1.99. A reviewer can reconstruct the Markov decision design intermediate from the case where rewards 1, 2 and minus 1 with discount 0.9 yield 1 + 1.8 - 0.81, or 1.99, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because omitted holdings, terminal handling and a reward that rewards gross churn must remain visible when the case changes.

## Diagnostics

Walk one transition by hand, verify terminal handling and action feasibility, and list which real state variables are missing. Compare the reward to the client objective and test a deliberately harmful reward-shaping incentive. The decisive diagnostic is omitted holdings, terminal handling and a reward that rewards gross churn. For Markov decision design, place omitted holdings, terminal handling and a reward that rewards gross churn beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

An environment is a model and a single history cannot be an infinite source of independent episodes. A policy that exploits simulator friction, fills only friendly paths or requires future state is not a portfolio manager in disguise.

For Markov decision design, the main honest limit is this: the MDP is only Markov for the state variables the designer included. For Markov decision design, a correct value cannot resolve the substantive limit that the MDP is only Markov for the state variables the designer included; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of omitted holdings, terminal handling and a reward that rewards gross churn, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which Markov decision design values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing Markov decision design mechanism; it is not a substitute for production or economic validation. Before accepting Markov decision design, trace a normal case, the boundary implied by omitted holdings, terminal handling and a reward that rewards gross churn, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
