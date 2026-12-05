# Position sizing and the Kelly criterion

Tobias's research idea has a recommendation attached: put 15% of the portfolio into it. The percentage looks
precise, but the reason "I am certain" is not a risk model. Eleanor wants a rule that links the size to four
things we can inspect: the chance of a favourable outcome, its gain, its loss and the client's mandate. It must
also admit what the past record does not prove.

## A position is a repeated decision

Kelly analysis starts with a **repeatable binary outcome**. If fraction $f$ of the portfolio is committed to an
idea, a successful trial leaves the rest unchanged and gains $u$ of the committed capital. A failed trial loses
$d$ of it. The portfolio's wealth multipliers are

$$
1 + f u \quad\text{and}\quad 1 - f d
$$

on a win and a loss. Here $u > 0$, $0 < d \le 1$, and $f$ is between zero and one unless the brief explicitly
allows leverage. A 15% position with a 10% loss case can lose $0.15 \times 0.10 = 1.5\%$ of portfolio value.
That is a portfolio-loss budget view, distinct from the Kelly growth objective.

Let $p$ be the probability of a win. Expected arithmetic gain from the position is
$f[p u - (1-p)d]$. If the term in brackets is not positive, there is no positive full-Kelly size.
Conviction is therefore not enough: a high hit rate can be paired with losses that are too large, and a strong
payoff can be outweighed by a low hit rate.

## Compound growth, not one-period return

A repeated position is multiplicative. Over $n$ trials, wealth is the product of the trial multipliers, so
logarithms turn that product into a sum. This connects C4.1's contrast between arithmetic and geometric return:
one large loss cannot be repaired by the same percentage gain.

For the binary case, expected log growth per trial is

$$
g(f) = p\log(1 + fu) + (1-p)\log(1 - fd)
$$

where `log` means the natural logarithm. The first term rewards upside. The second makes a near-ruin event
expensive because $\log(1-fd)$ falls rapidly as $fd$ approaches one. Maximising the objective is an application
of B2's stationary-point rule:

```python
import math

def expected_log_growth(f, p, upside, downside):
    return p * math.log1p(f * upside) + (1 - p) * math.log1p(-f * downside)
```

The derivative is

$$
g'(f) = \frac{pu}{1+fu} - \frac{(1-p)d}{1-fd}
$$

and setting it to zero gives the binary Kelly fraction

$$
f^* = \frac{p}{d} - \frac{1-p}{u}
$$

provided the fraction lies in the allowed interval. For a 51% hit rate and symmetric 10% outcomes, $f^*=0.20$.
For a 56% hit rate, 12% upside and 15% downside, it is only about $0.0667$: the larger loss outweighs much of
the hit-rate edge.

## Constraints turn an optimum into a policy

An unconstrained Kelly fraction can exceed 100%. The investment policy then matters. If leverage is forbidden,
the constrained choice is

$$
f_{\text{Kelly}} = \min\left(\text{max position}, \max(0, f^*)\right)
$$

with any additional loss, liquidity or diversification limit applied too. For example, a 15% mandate cap and a
3% portfolio loss budget create bounds of 15% and $0.03/d$ respectively. The final size is the smallest bound
that applies. The code should report which bound binds. A constrained Kelly answer is not the unconstrained
optimum pretending to be compliant.

Kelly's criterion also rests on repeated independent opportunities with a stable distribution. Company-specific
ideas can share one regime, react to the same rates or fail together. Correlation and changing payoffs break the
simple binary model. A separately valid 5% Kelly size for each of twenty correlated ideas is not automatically a
valid 100% portfolio.

## Fractional Kelly and estimation risk

The exact $p$, $u$ and $d$ are estimates. A point Kelly size is especially sensitive when the edge is small.
**Fractional Kelly** multiplies full Kelly by a stated fraction $q$, such as 0.25 or 0.5:

$$
f_q = q f^*
$$

The choice sacrifices expected log growth in the model in exchange for a less volatile wealth path and more room
for estimation error. It is a risk policy, not a statistical estimate. Nothing in fractional Kelly guarantees a
profit or a particular drawdown.

One auditable response to uncertain hit rates is the lower end of a Wilson confidence interval. With $k$
successes in $n$ comparable calls and $z$ for the desired two-sided confidence level,

$$
\hat p = \frac{k}{n}, \qquad
p_{\text{low}} =
\frac{\hat p + z^2/(2n) - z\sqrt{\hat p(1-\hat p)/n + z^2/(4n^2)}}{1+z^2/n}
$$

The firm can compute Kelly from $p_{\text{low}}$ and apply one quarter of that full size. The historical
classification must represent truly comparable, point-in-time decisions. Selectively counting remembered wins
is not a sample from the process.

For 40 successes in 60 calls, the 90% Wilson lower bound is about 0.5613. With 12% upside and 15% downside,
full lower-bound Kelly is about 0.0861 and one quarter is about 2.2%. That is a very different answer from a
15% position justified by certainty. It remains conditional: the calls must be independent and the stated 12%
and 15% outcomes must persist.

## The professional caveat

Kelly asks how a wager should be sized if its probabilities and payoff distribution are known. In investment
management those inputs are the uncertain part. A portfolio can be damaged not only by estimating $p$ badly,
but by underestimating a loss, overlooking correlation, or assuming that liquidity will remain available.
Fractional Kelly, a lower confidence bound, a position cap and a loss budget are guardrails. They make the
assumption set inspectable; they do not turn a modelled growth rate into a promise of future performance.
