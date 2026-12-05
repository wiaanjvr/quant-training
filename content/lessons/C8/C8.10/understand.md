# Market regime identification

Looking back, the firm's index made all its money in bull and calm markets: by the labels in `regimes.csv`, it rose at
an annualised 24.5% on bull days and 15.5% on calm ones, and fell at a rate of 75.5% a year on bear days and 2.4% on
high-volatility days. Ingrid Solberg's question is the one that matters for risk: could the firm have known which kind
of market it was in **at the time**?

## Labels are hindsight

`regimes.csv` was written by the simulation that generated the market: a hidden Markov chain chose each day's regime
and the prices were drawn from it. Nobody at the firm could have read the label on the day. In real markets no label
exists at all: a "bear market" is declared after a fall of some size, which means after much of the fall. So there are
two different questions:

| Question | Uses | Answerable on the day? |
|---|---|---|
| How does a strategy do in each regime? (**regime-conditional performance**) | the labels, grouped after the event | no |
| Can an **indicator** computed from past prices tell the regimes apart, and how late and how often wrongly? | trailing data only | yes |

Grouping returns by hindsight labels is useful for understanding a strategy; it is not a timing rule. The labels were
drawn knowing the path, so returns grouped by them contain the very moves that define them.

## Indicators the firm could compute

Two measurements are available at any close from closes up to then (C8.5's trailing windows, never centred):

- **volatility**: the sample standard deviation of the last 21 daily returns, times $\sqrt{252}$;
- **trend**: the index level over the mean of its last 63 levels, minus one (a form of C8.8's time-series momentum).

The firm's stress flag, fixed in advance, is raised when volatility is above 20% **or** the trend is negative.

## Judging an indicator against the labels

The comparison is a pair of conditional probabilities (B3):

$$
\text{precision} = P(\text{stress label} \mid \text{flag}), \qquad \text{recall} = P(\text{flag} \mid \text{stress label})
$$

with stress meaning `bear` or `high_volatility`. From January 2024 the flag was up on 46.6% of days. It caught 86% of
the stress days, but only 41% of the days it was up were stress days by the labels. A flag on volatility alone is raised
less often and is right more often when it is (62%), but catches only half the stress days. Sensitivity and false alarms
trade against each other; no setting removes both. For each stress spell the **detection lag** is the number of days
from its start to the first flag inside it: 10, 1 and 0 days for the three spells that began once the flag existed.

Correlations move with the regimes too (C4.3): the sixty shares' average pairwise correlation of daily returns is about
0.15 on bull and calm days and 0.38 on bear and high-volatility days. Diversification is weakest exactly when it is
wanted.

## What the flag could have done

A **switching rule** holds the index after an unflagged close and cash after a flagged one; the engine makes it earn the
next day (C8.6). From January 2024 it compounded at 3.1% a year against 1.4% for holding, with a worst fall of 12.0%
against 21.4% and almost the same Sharpe ratio. But the index returned about 3.0% a year after flagged closes and 2.7%
after unflagged ones: the flag did not pick out worse days. Switching cut the drawdown by holding less, half the time,
not by knowing the regime. On six other histories of the market the same flag, untuned, cut the worst fall every time
and raised the Sharpe ratio in four of six, while giving up gains in the calm ones.

## The caveat

Regimes are obvious only in hindsight. A flag tuned until it matches the labels on one history has learnt that history;
the honest test fixes the rule in advance and runs it where it was not fitted. Every figure here comes from simulated
markets whose regimes were drawn by a known chain, which real markets do not have.
