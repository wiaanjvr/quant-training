# The rebalancing agent on trial

## The integrated decision

Mira’s rebalancing agent is judged through an environment transition, a policy-value comparison and a deployment decision. Treating those as one backtest would hide the source of any gain. A transition that ignores cost can make a reward look attractive, a million simulator steps can exaggerate effective evidence, and a correctly discounted score can still fail outside the generator that produced it. The boss assessment therefore forces each result to preserve the assumptions consumed by the next part.

Part 1 implements the portfolio transition. Current weights $w_t$ drift with asset returns $r_t$, an action $a_t$ proposes new long-only weights and turnover determines the implementation friction. A useful one-period relation is

$$
w_t^+=\frac{w_t\odot(1+r_t)}{\mathbf 1^T[w_t\odot(1+r_t)]},\qquad
R_t=a_t^T r_t-2c\,\operatorname{turnover}_t,
$$

where the factor of two records the firm’s chosen round-trip-cost convention. The function returns the post-return drift, trade vector, one-way turnover, cost and discounted reward. It rejects an action that does not sum to one or a path with mismatched assets. A reward with this explicit accounting can be criticised; a hidden “gross return minus something” cannot.

## A state-action sequence with constraints

The state must contain everything needed to determine the distribution of the next reward. At minimum that includes the current allocation, available market and regime variables, and any cost or constraint input. Holdings omitted from the state can make two apparently identical observations require different decisions. Tomorrow’s returns and future regime labels are not permissible state variables.

The action must remain executable throughout an episode. A portfolio that borrows at random, turns an equity ceiling into a suggestion, or ignores a client tax lot has solved a different problem. Terminal transitions receive no invented continuation. The same terminal convention must appear in tabular Bellman updates, Q-learning, DQN targets and the actor-critic assessment or one algorithm will be compared on a different horizon.

Part 2 discounts aligned agent and threshold-policy rewards with the same $\gamma$. If $R_{0:T}^a$ and $R_{0:T}^b$ are the two paths, compare

$$G^a=\sum_{t=0}^{T-1}\gamma^tR_t^a,\qquad G^b=\sum_{t=0}^{T-1}\gamma^tR_t^b.$$

The path difference is not enough. It is paired with `effective_blocks`, the number of held-out regime blocks supporting the calculation, and the share of blocks where the agent wins. Millions of transitions can estimate a simulator quantity precisely while the firm still has only a handful of economic regimes.

## Why blocks and baselines matter

Replay, target networks and policy-gradient baselines change learning stability, not the substance of market evidence. A delayed Q target may reduce noisy bootstrapping. A critic may lower actor variance. Neither can test a policy on a new market structure that the simulator never generated. The threshold rule is therefore an implementation baseline as well as a modelling one: it is simple, transparent and has an explicit rebalance cost. If the agent does not beat it in held-out blocked regimes, additional parameter count has no earned operational role.

The final decision consumes the agent return, baseline return, block success share, cost and uncertainty. Controlled shadow deployment requires a net and uncertainty-adjusted advantage plus the stated block support. Otherwise the result is retained as research-only simulation. This threshold should be read as a committee control, not as a claim that one proportion proves a universal policy.

## Diagnostics and simulation limits

At the transition level, inspect weights before and after drift, one-way turnover, infeasible-action rejection and terminal reward. At the learning level, inspect TD error, maximum Q, replay age, advantage mean and critic loss. At the policy level, report seed variability, policy concentration, entropy or clipping signals, and performance by regime block. A stable training curve with a broken reward is still a broken policy.

The simulation-to-reality gap is the central failure mode. A generator with realistic volatility but no transaction impact, taxes, stale prices or liquidity stress rewards tactics the live client portfolio cannot perform. More simulated episodes reduce Monte Carlo noise around that generator; they do not add independent market histories. The agent may exploit a missing state, a friendly terminal, or reward scaling that rewards turnover. Those defects should invalidate the result rather than be explained after a profitable chart.

## Committee conclusion

A research-only recommendation is a successful outcome when the evidence does not clear the gates. It preserves the threshold policy and specifies what must change in data, environment or performance before a later review. Shadow deployment remains observation, not execution authority. Vale & Harrow must monitor actions, costs, constraints and live outcomes with the portfolio manager accountable. No historical or simulated return guarantees a future client outcome, and no volume of replay converts a misspecified MDP into an investment promise.
