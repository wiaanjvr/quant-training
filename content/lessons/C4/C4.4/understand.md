# Diversification

The Venter family is thinking of moving its portfolio to the firm. It holds 45 shares listed in Johannesburg, and
the family is proud of it: "forty-five companies, nobody could call that concentrated." Thirty of the 45 are banks,
insurers and miners, and together they are 86% of the money. Naledi wants to know how diversified the portfolio
really is, in numbers the family can follow. The data is monthly: each share's close in rand at every month end
from January 2021 to October 2026, 69 monthly returns, annualised with $\times 12$ and $\sqrt{12}$.

## Why holding more helps, and where it stops

B3.7 showed that the variance of a sum depends on the covariances. For $n$ shares held equally, write $\bar\sigma^2$
for their average variance and $\bar c$ for their average covariance (over the $n(n-1)$ pairs $i \ne j$). Then

$$
\sigma_p^2 = \frac{\bar\sigma^2}{n} + \Big(1 - \frac{1}{n}\Big)\bar c \;\longrightarrow\; \bar c \quad \text{as } n \to \infty
$$

The first term, each share's own risk, shrinks like $1/n$. The second does not shrink at all: it is the risk the
shares share. Across the 217 rand-listed companies with a full history, the average variance is that of a 32.9%
volatility and the average correlation is about 0.15, so:

| Shares held equally | 1 | 10 | 45 | 217 | the limit |
|---|---|---|---|---|---|
| Volatility | 32.9% | 15.8% | 13.3% | 12.7% | 12.6% |

Ten shares remove most of what can be removed. Forty-five remove almost all of it. Beyond that, nothing more comes
off, because the limit, $\sqrt{\bar c} = 12.6\%$, is the market itself.

The formula has a second message. The limit is set by the **average covariance of the shares chosen**, not of the
market. Two financial companies correlate at 0.29 on average here, and so do two materials companies, but a financial
company and one outside those two sectors at about 0.14.
Fill a portfolio with one sector and its limit rises, however many names it holds.

## Systematic and idiosyncratic risk

The single-index model splits a return into the part that moves with the market and the rest. With $r_{m,t}$ the
market's return, an OLS regression with an intercept (B4.7) gives

$$
r_{i,t} = a_i + \beta_i r_{m,t} + e_{i,t}, \qquad \operatorname{Var}(r_i) = \beta_i^2\operatorname{Var}(r_m) + \operatorname{Var}(e_i)
$$

exactly, with sample variances (`ddof=1`) throughout, because OLS residuals have mean zero and are uncorrelated with
$r_m$. The first part is **systematic** risk, which no amount of holding more of the same market removes; the second
is **idiosyncratic**, which diversification removes. The share of variance that is systematic is the regression's
$R^2$. A typical single share here has $R^2$ of about 0.15: most of its risk is its own.

The market is the firm's rand index, the equal-weighted average return of every rand-listed company with a close at
both month ends. It is equal-weighted for a reason C1.1 discussed: a cap-weighted index needs share counts on every
date, and a few giants can then dominate it. Both are reasonable; say which one a figure uses.

## The Venters, measured

| Portfolio | Volatility | $R^2$ against the index | Idiosyncratic volatility |
|---|---|---|---|
| the family's 45, as held | 15.0% | 0.62 | 9.3% |
| the same 45, equal weights | 14.0% | 0.77 | 6.7% |
| 45 shares across all sectors, equal weights | 13.4% | 0.92 | 3.7% |

The family carries more than twice the non-market risk of a broad portfolio of the same size. Two things cause it:
the weights are uneven, and the money sits in two sectors whose shares move with each other more than with the
market. That shared sector risk is invisible to anyone counting holdings.

## Counting what you actually hold

**Effective number of holdings.** With weights $w_i$ summing to one, $N_{\text{eff}} = 1 / \sum_i w_i^2$, the inverse
of the Herfindahl index. Equal weights give $N_{\text{eff}} = n$; one holding gives 1. The Venters' largest holding,
Denholme Capital, is 13.8% of the money, and $N_{\text{eff}} = 23.6$: their 45 shares do the work of about 24 equal
ones.

**Effective number of bets.** Holdings that move together are not separate bets. B1.9's principal components are
uncorrelated by construction, so they split a portfolio's variance exactly. With $\hat{\boldsymbol\Sigma} = \mathbf{V}\boldsymbol\Lambda\mathbf{V}^\top$,

$$
p_k = \frac{\lambda_k(\mathbf{v}_k^\top\mathbf{w})^2}{\mathbf{w}^\top\hat{\boldsymbol\Sigma}\mathbf{w}}, \qquad \sum_k p_k = 1, \qquad N_{\text{bets}} = \frac{1}{\sum_k p_k^2}
$$

```python
eigenvalues, vectors = np.linalg.eigh(cov)                 # cov annualised; w aligned to its rows
shares = eigenvalues * (vectors.T @ w) ** 2 / (w @ cov @ w)
n_bets = 1 / np.sum(shares ** 2)
```

For the family, 94% of the variance lies on the first component and $N_{\text{bets}} = 1.14$. That is typical of a
long-only portfolio of many shares in one market, where the shared movement dominates once the holdings' own risks
have averaged away: B1.9 recalled 99% for the firm's equally weighted equity sleeve. It is not a law: ten of these
rand shares picked at random, with uneven random weights, make between 1.3 and 2.8 bets in four cases out of five.
The useful comparison is the three counts side by side, 45 names, about 24 effective holdings, about one bet, and the idiosyncratic
volatility beside them, which shows how much of the non-market risk the family has chosen to keep.

## The caveat

Every number here is estimated from 69 months, and a 45-by-45 covariance matrix from 69 observations is noisy: B1.9
warned that components beyond the first rotate from one sample to the next. Sector correlations change too, and a
bank-and-miner portfolio behaves very differently in a commodity slump or a banking crisis from the way it behaved
in these few years. Diversification lowers the risk you carry on average; it does not protect against the market
falling, and it cannot remove the systematic part.
