# Markov chains

Ingrid has two questions that turn out to be the same mathematics. The first is about the firm's market regime model:
the market moves between bull, bear, high-volatility and calm regimes, and `regimes.csv` records which one held on each
of the 783 days. How often should each regime be expected, how long does a spell last, and how much can three years of
one path say about that? The second is about the bond sleeve: twenty companies, rated from A to B, whose ratings drift
each year and sometimes end in default. What share should be expected to default, or to fall below investment grade,
within five years?

## Transition matrices

A **Markov chain** moves between a finite set of states, and the probability of the next state depends only on the
current one, not on how it got there. Collect those probabilities in the **transition matrix** $\mathbf{P}$, with
entry $p_{ij}$ the probability of moving from state $i$ to state $j$ in one step. Each row sums to one.

If $\mathbf{u}_t$ is the row vector of probabilities of being in each state at step $t$, then

$$
\mathbf{u}_{t+1} = \mathbf{u}_t \mathbf{P}, \qquad \mathbf{u}_{t+h} = \mathbf{u}_t \mathbf{P}^h
$$

so the $h$-step transition probabilities are the matrix power $\mathbf{P}^h$ (B1.2): row $i$ of $\mathbf{P}^5$ is
where an issuer rated $i$ today is likely to be in five years.

```python
P5 = np.linalg.matrix_power(P, 5)        # never P ** 5, which raises each entry to the fifth power
```

## Estimating the matrix from a path

Count the transitions in the observed path: $n_{ij}$ days on which state $i$ was followed by state $j$, and
$n_i = \sum_j n_{ij}$ days on which $i$ was followed by anything. The likelihood of the path is
$\prod_{i,j} p_{ij}^{\,n_{ij}}$, and maximising it row by row (B5.1) gives

$$
\hat p_{ij} = \frac{n_{ij}}{n_i}, \qquad \text{SE}(\hat p_{ij}) \approx \sqrt{\frac{\hat p_{ij}(1 - \hat p_{ij})}{n_i}}
$$

`regimes.csv` has 782 transitions, but only 10 of them change the regime. Bull was left three times in 323 days, so its
daily exit probability is $3/323 = 0.0093$ with a standard error of 0.0053, more than half of itself. Bear was never
followed by high volatility, so $\hat p = 0$; the matrix that generated the path (in the manifest) has 0.0045. A zero
in an estimated matrix means "not seen in this sample", not "impossible".

## Stationary distributions

A **stationary distribution** $\boldsymbol\pi$ is a row vector of probabilities that the chain leaves unchanged:

$$
\boldsymbol\pi \mathbf{P} = \boldsymbol\pi, \qquad \textstyle\sum_i \pi_i = 1
$$

It is a left eigenvector of $\mathbf{P}$ with eigenvalue 1 (an eigenvector of $\mathbf{P}^\top$, B1.5), scaled to sum
to one. For a chain in which every state can reach every other, it is unique, and it is the long-run share of time
spent in each state, whatever the start; if the chain also does not cycle, the distribution on day $t$ settles on it as
well. Solve the linear system, or use power iteration
(B1.5): repeat $\mathbf{u} \leftarrow \mathbf{u}\mathbf{P}$. Power iteration converges at the rate of the second-largest
eigenvalue, 0.987 here, so it needs about 1,800 steps for ten decimal places, and on a chain that cycles it never
settles at all.

```python
A = np.vstack([P.T - np.eye(len(P)), np.ones(len(P))])    # pi (P - I) = 0 and the entries sum to one
pi = np.linalg.lstsq(A, np.r_[np.zeros(len(P)), 1.0], rcond=None)[0]
```

For the regimes, the estimated matrix's $\hat{\boldsymbol\pi}$ is bull 0.41, bear 0.14, high volatility 0.07 and calm
0.38, almost exactly the shares of days in the path. The generating matrix's $\boldsymbol\pi$ is 0.50, 0.15, 0.07 and
0.28. The path spent less time in bull and more in calm than the model expects in the long run.

## Spells

A chain stays in state $i$ for another step with probability $p_{ii}$, so a spell's length is geometric, with mean

$$
\mathbb{E}[\text{spell}] = \frac{1}{1 - p_{ii}}
$$

The path's estimates are 108, 53, 29 and 99 business days; the generating matrix gives 125, 67, 29 and 100. Each
estimate rests on two or three completed spells.

## What one path can tell you

One path is one draw from the chain. It shows which states exist and roughly how persistent each is. It cannot pin
down the rare transitions, which may never appear, or the long-run shares, which depend on spells far longer than a
handful. The way to see how much a three-year path can say is to simulate many three-year paths from a known matrix
and re-estimate each one, a parametric bootstrap of the kind B4.9 did by resampling.

## Absorbing states

A state with $p_{ii} = 1$ is **absorbing**: once entered, never left. Default, D, is absorbing in a rating matrix, so
$(\mathbf{P}^5)_{i,D}$ is the probability of defaulting within five years. Other questions need care. The probability
of being below investment grade **in** year five is $\sum_{j \in \{BB, B, CCC, D\}} (\mathbf{P}^5)_{ij}$, but an
issuer can fall below and recover. The probability of falling below investment grade **at some point** within five
years needs those states made absorbing first: replace their rows with rows of the identity, then take the power.

For the chain's transient states, collect their transitions among themselves in $\mathbf{Q}$. The **fundamental
matrix** $\mathbf{N} = (\mathbf{I} - \mathbf{Q})^{-1}$ gives the expected number of steps spent in each transient
state before absorption, and its row sums $\mathbf{N}\mathbf{1}$ the expected time to absorption.

## The caveat

The Markov property is an assumption. Downgrades tend to follow downgrades, and a rating's history carries information
that a one-step chain discards. Matrices also change with the economic cycle, so a long-run average understates
defaults in a recession. And a matrix estimated from a short history inherits all of that history's luck.
