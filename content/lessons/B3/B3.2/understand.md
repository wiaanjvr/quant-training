# Conditional probability and independence

Ingrid Solberg has a rule of thumb from years in risk: holdings rarely fall alone. The firm's balanced
portfolios hold shares for growth and government bonds for ballast, and the ballast only works if bonds do
not fall on the days shares do. Her question is precise: **given that equities have fallen, how likely is it
that bonds fell too?** The firm has three years of daily data to answer it with: the Vale & Harrow universe
index in `index.csv` for equities, and the net asset value of the Stonebridge US Government Bond ETF (SGBE) in
`fund_prices.csv` for bonds.

## Conditioning shrinks the sample space

The **conditional probability** of $A$ given $B$ is the probability of $A$ once you know $B$ has happened:

$$
P(A \mid B) = \frac{P(A \cap B)}{P(B)}, \qquad P(B) > 0
$$

Knowing $B$ throws away every outcome outside it, so $B$ becomes the new sample space and the probabilities
are rescaled to add up to one inside it. On a history, that means: **among the days on which $B$ happened,
the share on which $A$ happened too.** Write $E$ for "the index fell" (a daily return strictly below zero)
and $B$ for "SGBE's NAV fell":

```python
equity_fell = index_level.pct_change().iloc[1:] < 0      # a boolean Series indexed by date
bond_fell = sgbe_nav.pct_change().iloc[1:] < 0
p_bond_given_equity = (bond_fell & equity_fell).sum() / equity_fell.sum()
```

The two Series combine by their dates, not by their positions (lesson A3.3), so they must share a date
index. The index fell on 398 of 782 days; SGBE fell on 126 of those, so $\hat P(B \mid E) = 126 / 398 =
0.317$. Conditioning on an event that never happened divides by zero: there is no answer, and the right
response is an error, not a number.

## The order matters

Reversing the condition changes the denominator. SGBE fell on 365 days, and the index fell on 126 of them, so
$\hat P(E \mid B) = 126 / 365 = 0.345$. The two answers share a numerator and nothing else. Confusing
$P(A \mid B)$ with $P(B \mid A)$ is one of the most expensive mistakes in reasoning about evidence, and lesson
B3.3 is built around it. Rearranging the definition gives the **multiplication rule**, which links the two:

$$
P(A \cap B) = P(A \mid B)\,P(B) = P(B \mid A)\,P(A)
$$

## Independence

$A$ and $B$ are **independent** when knowing one tells you nothing about the other:

$$
P(A \cap B) = P(A)\,P(B) \quad\Longleftrightarrow\quad P(A \mid B) = P(A)
$$

This is the assumption behind every product of probabilities in lesson B3.1. The **lift**,
$P(A \mid B) / P(A) = P(A \cap B) / \big(P(A)\,P(B)\big)$, measures how far a pair is from it: 1 for
independence, above 1 when the events come together, below 1 when they avoid each other. Unlike the
conditional probability, the lift is symmetric.

| Pair, from the firm's history | Unconditional | Conditional | Lift |
|---|---|---|---|
| SGBE fell, given the index fell | 0.467 | 0.317 | 0.68 |
| Wren Health down 2% or more, given Fenland Electric down 2% or more | 0.120 | 0.415 | 3.45 |

Ingrid is right about shares: a bad day for one holding makes a bad day for another several times more likely,
because they answer to the same market. In this history she is wrong about bonds: SGBE was *less* likely to
fall on the days the index fell. Independence failed in both rows, in opposite directions.

## The law of total probability

Research labels every day with a market regime: `bull`, `bear`, `high_volatility` or `calm` (`regimes.csv`).
Each day has exactly one label, so the regimes $M_1, \dots, M_4$ **partition** the sample space, and any
probability can be built from its pieces:

$$
P(E) = \sum_{k} P(E \mid M_k)\,P(M_k)
$$

```python
moves = pd.DataFrame({"equity_fell": equity_fell, "bond_fell": bond_fell}).join(regime)
by_regime = moves.groupby("regime")["equity_fell"].mean()          # P(E | M_k)
share = moves["regime"].value_counts(normalize=True)                # P(M_k)
(by_regime * share).sum()                                           # 0.509, the overall P(E)
```

The index fell on 62% of bear days and 47% of bull days; weighted by how common each regime was, that gives
back the overall 50.9%. The same decomposition lets you ask what a different mix of regimes would imply,
which is how a stress scenario is built. One trap: to rebuild a *conditional* probability from its pieces,
the weights must be conditional too,

$$
P(B \mid E) = \sum_{k} P(B \mid E \cap M_k)\,P(M_k \mid E)
$$

because equity-down days are not spread across the regimes like all days are: bear days are over-represented
among them. Weighting by $P(M_k)$ instead gives a different number.

The regime labels were assigned with hindsight, after each spell was over. On the day itself nobody knew
which regime they were in, so a probability "given a bear market" describes the past and is no forecasting
tool until you have a way to recognise the regime in time.

## How much three years can tell you

A frequency from 782 days is a reasonable estimate of how this history behaved. Conditioning shrinks it: the
index fell by 2% or more on only 26 days, and SGBE fell on 2 of them. $\hat P = 2/26 = 0.08$ is a statement
about two days, not a law. The bigger warning is about stability. Over long periods the relationship between
share prices and government bond prices has changed sign, typically when inflation rather than growth was
the market's main worry. The negative lift above is a property of these three years; it is not a guarantee
that the ballast will work next time.

## The caveat

Every number here is an empirical frequency: a description of one sample, made into a probability only by
the assumption that the future resembles it. State the number of days behind each conditional frequency, and
treat independence as a claim to test, never as a default.
