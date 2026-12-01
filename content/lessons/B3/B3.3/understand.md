# Bayes' theorem: updating a view

Tobias's accounting red-flag screen has flagged Brightwater Software, which several of the firm's families
own. Eleanor's question is the one that matters: **how likely is it that Brightwater's accounts are actually
misstated?** Tobias knows how his screen behaves. It flags about 75% of companies whose accounts turn out to
be materially misstated, and about 8% of companies whose accounts are fine. Research also works with an
assumption about how rare the problem is: in any year, about 2% of listed companies have materially
misstated accounts. That figure is a stated judgement, not a measurement, because misstatements are only
counted once someone finds them.

## Two conditionals that are not the same

Write $H$ for "the accounts are misstated" and $F$ for "the screen flags the company". Tobias's 75% is
$P(F \mid H)$: how often the screen fires on a guilty company. Eleanor wants $P(H \mid F)$: how often a
flagged company is guilty. Lesson B3.2 showed that reversing a condition changes the denominator; here it
changes the answer from 75% to 16%. Treating one as the other is the **inverse fallacy**, and it has sent
innocent people to prison and good companies to the sell list.

## Bayes' theorem

The multiplication rule says $P(H \cap F) = P(F \mid H)\,P(H) = P(H \mid F)\,P(F)$. Divide by $P(F)$:

$$
P(H \mid F) = \frac{P(F \mid H)\,P(H)}{P(F)}, \qquad P(F) = P(F \mid H)\,P(H) + P(F \mid H^c)\,P(H^c)
$$

The denominator is the law of total probability: a flag comes either from a guilty company or from an innocent
one. The pieces have names. $P(H)$ is the **prior**, your view before the evidence; $P(F \mid H)$ and
$P(F \mid H^c)$ are the **likelihoods**, how probable the evidence is under each explanation; $P(H \mid F)$ is
the **posterior**, the view after it. For Brightwater:

$$
P(H \mid F) = \frac{0.75 \times 0.02}{0.75 \times 0.02 + 0.08 \times 0.98} = \frac{0.015}{0.0934} \approx 0.161
$$

```python
def posterior(prior, sensitivity, false_positive_rate):
    flagged = sensitivity * prior + false_positive_rate * (1 - prior)   # P(F), by total probability
    return sensitivity * prior / flagged
```

## Natural frequencies make it obvious

Imagine 10,000 listed companies:

| | Misstated (2%) | Fine (98%) | Total |
|---|---|---|---|
| Flagged | 150 | 784 | 934 |
| Not flagged | 50 | 9,016 | 9,066 |
| Total | 200 | 9,800 | 10,000 |

Of the 934 flags, 150 are real: 16%. The screen is good, but innocent companies outnumber guilty ones 49 to 1,
so even a small false-positive rate produces far more false alarms than true ones.

## The base rate does the heavy lifting

| Base rate $P(H)$ | 0.005 | 0.02 | 0.05 | 0.10 | 0.30 |
|---|---|---|---|---|---|
| $P(H \mid F)$ | 0.045 | 0.161 | 0.330 | 0.510 | 0.801 |

The same flag means very different things in different populations. Ignoring the prior and reading the 75% as
the answer is the **base-rate fallacy**. Because research's 2% is an assumption, report how the posterior moves
across plausible base rates rather than a single figure.

## The odds form

Probabilities are awkward to update repeatedly; **odds** are not. The odds of $H$ are
$O(H) = P(H) / (1 - P(H))$, and Bayes' theorem becomes a multiplication:

$$
O(H \mid F) = O(H) \times \text{LR}, \qquad \text{LR} = \frac{P(F \mid H)}{P(F \mid H^c)}
$$

The **likelihood ratio** LR says how much more probable the evidence is if $H$ is true. For the screen,
$\text{LR} = 0.75 / 0.08 = 9.375$; prior odds $0.02 / 0.98 = 0.0204$ become posterior odds $0.191$, and back to a
probability, $0.191 / 1.191 = 0.161$. Evidence can count against you too. If a test does **not** fire, its
likelihood ratio is $(1 - 0.75) / (1 - 0.08) = 0.27$, and the odds fall.

## Sequential updating, and its assumption

Each new piece of evidence multiplies the odds by its own likelihood ratio:

$$
O(H \mid E_1, E_2) = O(H) \times \text{LR}_1 \times \text{LR}_2
$$

A second test with an LR of 10 that also fires takes Brightwater from 0.161 to 0.657. The order does not
matter. But the multiplication is valid only if the pieces of evidence are **conditionally independent given
the truth**: among misstated companies, and separately among sound ones, one test firing tells you nothing
about whether the other fires. Accounting red flags often fail this. Fast-growing software companies show
rising receivables and capitalised development whether or not anyone is cheating, so two such flags are partly
one piece of evidence counted twice, and multiplying their ratios overstates the posterior.

## Checking by simulation

Bayes' theorem can be checked without algebra. Simulate many companies, misstate each with probability 0.02,
flag each with the right probability given its truth, and look at the flagged ones:

```python
rng = np.random.default_rng(20261201)
misstated = rng.random(200_000) < 0.02
flagged = rng.random(200_000) < np.where(misstated, 0.75, 0.08)
misstated[flagged].mean()        # about 0.16
```

## The caveat

A posterior is only as good as its prior and its likelihoods, and here both are judgements. A prior of exactly
0 or 1 can never be moved by any evidence, which is a reason never to use one. And a flag is a reason to look
harder, not a finding: the honest message to Eleanor is "about one in six, on our assumptions, and here is how
it changes if they are wrong".
