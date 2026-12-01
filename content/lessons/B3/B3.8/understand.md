# The law of large numbers

The advisers' retirement model simulates a client's next thirty years many times over and reports the share of
paths on which the money lasts. Camille ran it twice for the Ashworths, with the same inputs, and got 81% and
86%. Nothing was wrong with the code. Each run drew 400 paths, and 400 paths is not enough to pin a probability
down to the nearest five points. This lesson is about how much a simulated number can be trusted, how to buy more
precision, and when an average is the wrong thing to compute at all.

## The law of large numbers

Let $X_1, X_2, \ldots, X_n$ be independent draws with the same distribution and a finite mean $\mu$, and let
$\bar X_n = (X_1 + \cdots + X_n)/n$. The **law of large numbers** says that $\bar X_n$ converges to $\mu$ as $n$
grows: for any margin, however small, the probability that $\bar X_n$ misses $\mu$ by more than that margin goes
to zero.

Every simulation in this module rests on it. A success rate is the mean of indicators, 1 for a path where the money
lasts and 0 otherwise, whose expected value is the probability of success (lesson B3.1). An expected payoff by
simulation is a mean of payoffs (lesson B3.5). The law says that both settle on the right answer eventually. It
says nothing about how soon, and nothing about any particular run.

## Monte Carlo error

How far from $\mu$ is $\bar X_n$ likely to be? Variances of independent variables add (lesson B3.7), and
$\operatorname{Var}(aX) = a^2 \operatorname{Var}(X)$ (lesson B3.6), so

$$
\operatorname{Var}(\bar X_n) = \frac{1}{n^2} \sum_{i=1}^{n} \operatorname{Var}(X_i) = \frac{\sigma^2}{n},
\qquad \text{standard error} = \frac{\sigma}{\sqrt{n}}
$$

In practice $\sigma$ is estimated by the sample standard deviation of the draws, $\hat\sigma$ with `ddof=1`. For a
success rate, the indicator's variance is $p(1 - p)$, so

$$
\text{SE}(\hat p) = \sqrt{\frac{\hat p\,(1 - \hat p)}{n}}
$$

At $\hat p = 0.81$ and $n = 400$ that is 0.0196: about two percentage points. Two independent runs differ by
$\hat p_1 - \hat p_2$, whose variance is the **sum** of their variances, so its standard error is
$\sqrt{\text{SE}_1^2 + \text{SE}_2^2} = 0.026$. Camille's two runs are $0.05 / 0.026 = 1.9$ standard errors apart:
unremarkable. A gap that size turns up in about one pair of runs in eighteen.

```python
p_hat = successes.mean()                          # successes: a boolean array, one per path
se = np.sqrt(p_hat * (1 - p_hat) / len(successes))
```

## The square-root law, and what precision costs

The error shrinks like $1/\sqrt{n}$, not $1/n$. Halving it takes four times as many paths; one more decimal place
takes a hundred times as many. Turn the formula round to budget a simulation: for a standard error of at most
$e$,

$$
n \ge \frac{p\,(1 - p)}{e^2}
$$

At $p \approx 0.83$, a standard error of half a percentage point needs about 5,600 paths. That is the honest
answer to "how many paths until it stops moving": it never stops moving, but you can choose how much.

A fixed seed (lesson A3.2) makes a run repeatable. It does not make it right: a seeded run of 400 paths reproduces
the same two-point error every time. Running several seeds and comparing them is one of the simplest ways to see
your Monte Carlo error.

## When averages are slow: heavy tails

The law of large numbers needs a finite mean, and the $\sigma/\sqrt{n}$ rate needs a finite variance as well. Some
quantities a private wealth firm cares about have neither guarantee. The multiple a venture stake returns is often
modelled as **Pareto**: $P(X > x) = x^{-\alpha}$ for $x \ge 1$. With tail index $\alpha = 1.5$ the mean is
$\alpha / (\alpha - 1) = 3$, but the variance is infinite. The sample mean still converges, but its typical error
shrinks only like $n^{-1/3}$, and $\hat\sigma / \sqrt{n}$ is not a standard error at all: the sample standard
deviation itself keeps growing as you add draws, because ever larger extremes keep arriving.

```python
multiples = 1 + rng.pareto(1.5, n)    # numpy's pareto adds 1 to give the classical Pareto, minimum 1
```

At the extreme, a **Cauchy** variable has no mean, and the law of large numbers fails outright: the average of a
million Cauchy draws is exactly as spread out as one draw.

## When averages mislead: bets you cannot repeat

A family member proposes a strategy: each year the money either gains 50% or loses 40%, with equal probability.
The expected growth factor is $0.5 \times 1.5 + 0.5 \times 0.6 = 1.05$, a 5% expected return, and over 20 years
the expected wealth is $1.05^{20} = 2.65$ times today's. Now follow one path. Ten good years and ten bad ones, the
median, leave $1.5^{10} \times 0.6^{10} = 0.9^{10} = 0.35$. Returns compound (lesson A1.1), and the rate at which
a single path grows is the geometric average,

$$
\sqrt{1.5 \times 0.6} - 1 = -5.1\% \text{ a year}
$$

Three paths in four end below where they started. The mean is propped up by a few enormous paths. The law of large
numbers applies across many independent families taking the bet, not along the one life this family has.
Expected value is the right guide for a decision repeated many times at small stakes, and a poor one for a single
bet with the family's wealth. Size changes everything: staking 20% of the wealth each year gives factors of 1.10
and 0.92, and $\sqrt{1.10 \times 0.92} - 1 = +0.6\%$ a year on the typical path.

## The caveat

Monte Carlo error is the only error that more paths can reduce. A simulation of 10 million paths reproduces its
model to the third decimal place, and the model's assumptions are still assumptions. Report the standard error so
that nobody mistakes simulation noise for information, and then say what the model leaves out.
