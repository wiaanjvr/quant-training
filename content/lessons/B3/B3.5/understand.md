# Expected values

A bank has offered the Okafor Family Trust a one-year note linked to Verity Cloud, one of the trust's holdings.
The sales sheet leads with an 11% coupon. Camille needs two things before she says anything to the family: what
the note is worth **on average**, and why that number is not the whole answer.

## The note

The note is sold in units of USD 100 of notional and lasts one year. Write $S_0$ for Verity Cloud's share price
when the note is issued, $S_T$ for its price on the maturity date, and $R = S_T / S_0$ for the **price relative**.
At maturity the note pays:

- a coupon of USD 11, whatever happens;
- USD 100 if $R \ge 0.70$ (the **barrier**, observed on the maturity date only);
- USD $100R$ if $R < 0.70$: the holder takes the whole fall in the share price.

$$
g(R) = 11 + \begin{cases} 100 & \text{if } R \ge 0.70 \\ 100\,R & \text{if } R < 0.70 \end{cases}
$$

The payoff is a **function of a random variable**, and that is what this lesson is about. Fees and the risk that
the bank fails to pay are left out here; in a real recommendation neither may be.

## Expected value

The **expected value** of a random variable is its probability-weighted average:

$$
\mathbb{E}[X] = \sum_x x\,p_X(x) \quad \text{(discrete)}, \qquad \mathbb{E}[X] = \int x\,f_X(x)\,dx \quad \text{(continuous)}
$$

It is the long-run average over many independent repetitions, not the value you should expect to see once.
Research's five scenarios for Verity Cloud over the year:

| Scenario | Probability | $R$ | $g(R)$ |
|---|---|---|---|
| strong | 0.25 | 1.30 | 111 |
| steady | 0.35 | 1.10 | 111 |
| flat | 0.20 | 0.95 | 111 |
| weak | 0.12 | 0.78 | 111 |
| slump | 0.08 | 0.45 | 56 |

```python
relatives = np.array([1.30, 1.10, 0.95, 0.78, 0.45])
probs = np.array([0.25, 0.35, 0.20, 0.12, 0.08])
expected_relative = (relatives * probs).sum()       # E[R] = 1.0296
```

## The expectation of a function: LOTUS

To find $\mathbb{E}[g(R)]$ you do not need the distribution of $g(R)$. Weigh the payoff in each outcome by that
outcome's probability:

$$
\mathbb{E}[g(X)] = \sum_x g(x)\,p_X(x) \qquad \text{or} \qquad \mathbb{E}[g(X)] = \int g(x)\,f_X(x)\,dx
$$

This is the **law of the unconscious statistician** (LOTUS), named for how often people use it without
noticing. With NumPy the payoff is one vectorised line, and LOTUS another:

```python
payoff = 11 + np.where(relatives >= 0.70, 100.0, 100 * relatives)
expected_payoff = (payoff * probs).sum()            # 106.6
```

Now compare: the payoff **at** the expected scenario is $g(1.0296) = 111$, but the **expected** payoff is 106.6.
In general $\mathbb{E}[g(X)] \ne g(\mathbb{E}[X])$. They agree only when $g$ is a straight line. This note caps
the upside at 111 and passes on the downside below the barrier, so the average of the payoffs sits below the
payoff of the average. Pricing anything non-linear at the average scenario is one of the commonest errors in
finance.

## Linearity

Expectation is **linear**: for any random variables $X$ and $Y$ and constants $a$, $b$, $c$,

$$
\mathbb{E}[aX + bY + c] = a\,\mathbb{E}[X] + b\,\mathbb{E}[Y] + c
$$

and this holds even when $X$ and $Y$ are dependent. If the trust puts USD 2,000,000 into the note, it holds 20,000
units, and its expected redemption is 20,000 times USD 106.6, or USD 2,132,000. If it splits the money between
the note and the shares, the expected value of the whole is the weighted sum of the expected values of the
parts. Linearity is about averages only; it says nothing about how the risks of the parts combine.

## Continuous models, and LOTUS by simulation

Five scenarios are a sketch. Research's continuous assumption is that $\ln R$ is normal with mean 0.06 and
standard deviation 0.30, so $R$ is lognormal (lesson B3.4). LOTUS then needs an integral, but simulation gives it
directly: draw many values of $R$, apply $g$, and average.

```python
rng = np.random.default_rng(20261201)
r = np.exp(rng.normal(0.06, 0.30, size=200_000))   # lognormal price relatives
payoffs = 11 + np.where(r >= 0.70, 100.0, 100 * r)
payoffs.mean()                                       # about 107.8
```

The exact value, from the integral, is 107.82. A mean of draws of $g(R)$ converges on $\mathbb{E}[g(R)]$, which is
LOTUS and the law of large numbers (lesson B3.8) working together.

## Why the average is not the whole answer

An expected payoff of 107.8 for 100 sounds like a 7.8% expected return. It comes with:

- an 8.2% chance that the share ends below the barrier, and in every one of those scenarios the trust loses at
  least 19% of its money, and as much as 89% if Verity Cloud collapses;
- a 5% quantile of 75.8: in one year in twenty, the note returns about three quarters of the investment or less;
- a capped upside: if Verity Cloud rises 60%, the note still pays 111.

A family that cannot afford the bad year cannot be reassured by the average one. Annualising helps comparison
across terms (lesson A1.1): a two-year product with an expected payoff of 108 annualises to
$(1.08)^{1/2} - 1 = 3.9\%$ a year, half the rate of a one-year product with the same expected payoff.

## The caveat

Every expected value here is computed under research's assumed distribution, which is a view, not a fact. It is
not the note's price: banks price such notes from market prices of options, not from anyone's forecast, and they
charge fees and carry credit risk. An expected payoff is a summary of a stated belief. It is never, on its own, a
reason to buy.
