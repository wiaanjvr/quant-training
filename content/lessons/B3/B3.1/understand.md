# Probability fundamentals: counting outcomes honestly

The Vale Charitable Foundation pays its grants out of dividends. Its trustees have asked Camille how likely it
is that at least one of the foundation's five largest holdings cuts its dividend this year, and four advisers
have given her four answers: 5%, 12%, 30% and 50%. Research has an estimate for each company. Two of the four
answers are impossible given those estimates, whatever else is true, and this lesson is about how you can know
that.

## Sample spaces and events

A **sample space**, written $\Omega$, is the set of everything that can happen. For one holding over the year
it is $\{\text{cut}, \text{no cut}\}$. For five holdings an outcome is a list of five answers, one per company,
so there are $2^5 = 32$ outcomes. An **event** is a subset of $\Omega$: "at least one cut" contains 31 of the
outcomes, and "no cut at all" contains exactly one.

Python's `itertools.product` lists such a space for you, and sets (lesson A1.3) do the event algebra:

```python
from itertools import product

outcomes = list(product([False, True], repeat=5))   # 32 tuples; True means that holding cuts
any_cut = {o for o in outcomes if any(o)}            # 31 outcomes
no_cut = set(outcomes) - any_cut                     # the complement: {(False, False, False, False, False)}
```

For events $A$ and $B$: the **union** $A \cup B$ (either happens) is `A | B`, the **intersection** $A \cap B$
(both happen) is `A & B`, and the **complement** $A^c$ (A does not happen) is `omega - A`.

## The axioms

A probability $P$ gives every event a number, and it must obey three rules:

1. $P(A) \ge 0$ for every event $A$.
2. $P(\Omega) = 1$: something happens.
3. If $A$ and $B$ cannot both happen ($A \cap B = \varnothing$), then $P(A \cup B) = P(A) + P(B)$.

Everything else is a consequence. Because $A$ and $A^c$ are disjoint and together make $\Omega$, the
**complement rule** is $P(A^c) = 1 - P(A)$. If $A \subseteq B$, then $P(A) \le P(B)$: an event cannot be less
likely than a smaller event inside it. And for any two events, **inclusion-exclusion** corrects for the
outcomes counted twice:

$$
P(A \cup B) = P(A) + P(B) - P(A \cap B)
$$

## Counting is not the same as weighing

When every outcome is equally likely, $P(A) = |A| / |\Omega|$: count the outcomes in $A$ and divide. Counting 31 of the 32 outcomes gives 97% for "at least one cut",
which is absurd: the outcome in which no company cuts is far more likely than the one in which all five do.
The honest rule is that **each outcome carries its own probability, and $P(A)$ is the sum over the outcomes
in $A$**. Equal weights are a special case you must justify. One case where they are justified by
construction: choose a day at random from a price history, and every day in it has the same chance.

## At least one: count the complement

"At least one cut" has 31 outcomes; its complement has one. So

$$
P(\text{at least one}) = 1 - P(\text{none})
$$

If the five cuts are **unconnected**, meaning that knowing one company cut tells you nothing about the others,
the chance that none happens is the product of the chances that each does not:

$$
P(\text{none}) = \prod_{i=1}^{5} (1 - p_i)
$$

where $p_i$ is the probability that holding $i$ cuts. Lesson B3.2 names this assumption **independence** and
shows how often it fails in markets. With research's estimates (0.04, 0.09, 0.06, 0.11 and 0.05) it gives
$1 - 0.694 = 0.306$.

## What the axioms guarantee without that assumption

You rarely know how events are connected, but the axioms still bound the answer. Writing $A_i$ for "holding
$i$ cuts":

$$
\max_i \, p_i \;\le\; P\Big(\bigcup_{i} A_i\Big) \;\le\; \min\Big(1, \sum_i p_i\Big)
$$

The lower bound holds because the union contains every $A_i$. The upper bound is inclusion-exclusion with the
overlaps ignored: overlaps can only reduce a union. Both are reachable. If the cuts **nest** (whenever a less
likely company cuts, the most likely one cuts too), the union is just the largest event, 0.11. If they
**never coincide**, the probabilities simply add, to 0.35. For the foundation the answer lies between 11% and
35% however the cuts are connected. An adviser who says 5% or 50% has given an impossible number.

## Estimating by simulation

When an exact count is hard, simulate. A uniform draw on $[0, 1)$ is below $p$ with probability exactly
$p$, so one comparison per company per simulated year makes the outcomes:

```python
import numpy as np

probs = np.array([0.04, 0.09, 0.06, 0.11, 0.05])
rng = np.random.default_rng(20261201)
cuts = rng.random((100_000, 5)) < probs     # (years, holdings); the row broadcasts across every year
share = cuts.any(axis=1).mean()             # rows with at least one True; True counts as 1 in a mean
```

`any(axis=1)` asks each row whether any entry is `True`, and `all(axis=1)` whether every entry is. The
estimate is written $\hat p$, with a hat, because it is an estimate: another seed gives a slightly different
number, off by a few tenths of a percentage point at 100,000 years. Four times the trials halves that
wobble (lesson B3.8 shows why). As lessons A3.2 and A3.13 required, a simulation function takes the
generator as an argument, `rng`, and draws only from it, so a seed reproduces the result exactly. Simulate
when you cannot count, and when you can, use the simulation to check the count.

## A frequency is not a probability

From FY2021 to FY2025 the sixty companies in the research universe made 213 dividend payments that could
have been cut the following year, and 11 were: a **frequency** of $\hat p = 11/213 \approx 0.052$. It is
tempting to give every holding a 5.2% chance. But all 11 cuts came from four companies (Helix Renewables,
Lindisfarne Retail, Sable Therapeutics and Tarn Steel), and eight of them fell in two years, 2023 and 2024.
A frequency describes a sample that has already happened. A **probability** is a statement about one company
this year, and four year-on-year changes across sixty very different companies cannot pin it down. Research's
estimates are judgements informed by such records, not measurements.

## The caveat

An answer such as 30.6% is only as good as its five inputs and the assumption that the cuts are unconnected.
The bounds are what you can say without the assumption. Report the number together with the range it could
occupy, and say which assumption moves it.
