# Black-Litterman

Eleanor Vale is a fundamental investor. She has strong views on six of the sixty companies the firm follows, built on
the statements work of C2 and C3, and none on the other fifty-four. She wants those views to **tilt** the portfolio,
by as much as she is sure of them, without the optimiser rebuilding everything else around them. Base currency USD:
each share's closes are converted with the same day's `usd_per_unit`, and the covariance matrix is 252 times the sample
covariance of the daily USD returns.

C5.2 showed why handing an optimiser six opinions and fifty-four historical means fails: it bets on whichever numbers
happen to look best. Black and Litterman (1992) start somewhere else.

## Reverse optimisation: what the market already expects

If the market portfolio is the utility optimum of C5.1 for some risk aversion $\delta$, its first-order condition
$\boldsymbol\mu - \delta\boldsymbol\Sigma\mathbf{w} = \text{const}$ can be run backwards: the excess returns that make
$\mathbf{w}_{\text{mkt}}$ optimal are

$$
\boldsymbol\pi = \delta\boldsymbol\Sigma\mathbf{w}_{\text{mkt}}, \qquad \delta = \frac{\text{ERP}}{\sigma_m^2}
$$

The firm's market weights are `index.csv`'s at the close of 2026-10-30: FY2025 shares times the USD close. They are
concentrated: Pennant Financial, Sable Therapeutics and Garrowby Bank hold 44% between them. With C4.7's equity risk
premium of 5% and a market volatility of 16.2%, $\delta = 0.05/0.1617^2 = 1.91$. Writing
$\beta^{\text{eq}}_i = (\boldsymbol\Sigma\mathbf{w}_{\text{mkt}})_i/\sigma_m^2$, each share's beta against this market,
$\pi_i = \text{ERP}\times\beta^{\text{eq}}_i$: reverse optimisation is C4.7's CAPM line. The implied excess returns run
from 1.6% to 7.2%, smooth and plausible, because they come from prices and covariances rather than from three years of
means. (This $\beta^{\text{eq}}$ is neither the vendor beta nor a regression on `index.csv`.)

## Views as a second, noisy measurement

Black-Litterman treats $\boldsymbol\pi$ as a prior, $\boldsymbol\mu \sim N(\boldsymbol\pi, \tau\boldsymbol\Sigma)$ with
$\tau = 0.05$ (the uncertainty of an estimate, far smaller than the uncertainty of a year's return), and each view as
a noisy measurement of a portfolio of expected returns:

- an **absolute** view, "TMH will earn 1% over cash", is a row of $\mathbf{P}$ with a 1 under TMH, and $Q = 0.01$;
- a **relative** view, "QLN will beat BWS by 3%", has +1 under QLN and $-1$ under BWS, and $Q = 0.03$.

Each view carries a variance $\Omega_{kk}$. The firm sets it from a **confidence** $c_k$ between 0 and 1 (Idzorek's
method):

$$
\Omega_{kk} = \frac{1 - c_k}{c_k}\,\mathbf{p}_k^\top\tau\boldsymbol\Sigma\mathbf{p}_k
$$

so $c = 1$ holds the view exactly ($\Omega_{kk} = 0$) and $c$ near 0 ignores it.

## The posterior

Combining the two Gaussian measurements, as B4.11 combined a prior with data, gives

$$
\boldsymbol\mu_{\text{BL}} = \boldsymbol\pi + \tau\boldsymbol\Sigma\mathbf{P}^\top\big(\mathbf{P}\tau\boldsymbol\Sigma\mathbf{P}^\top + \boldsymbol\Omega\big)^{-1}\big(\mathbf{Q} - \mathbf{P}\boldsymbol\pi\big)
$$

a shrinkage of the views towards equilibrium. Use this form: the textbook alternative,
$[(\tau\boldsymbol\Sigma)^{-1} + \mathbf{P}^\top\boldsymbol\Omega^{-1}\mathbf{P}]^{-1}[\dots]$, inverts $\boldsymbol\Omega$ and fails
the moment a view is held with full confidence. Solve the $k \times k$ system with `np.linalg.solve`.

Every share's expected return moves, through its correlations with the view shares. The weights do not: with
$\mathbf{w}_{\text{BL}} = (\delta\boldsymbol\Sigma)^{-1}\boldsymbol\mu_{\text{BL}}$ (solved, not inverted),

$$
\mathbf{w}_{\text{BL}} - \mathbf{w}_{\text{mkt}} = \mathbf{P}^\top\frac{\tau}{\delta}\big(\mathbf{P}\tau\boldsymbol\Sigma\mathbf{P}^\top + \boldsymbol\Omega\big)^{-1}\big(\mathbf{Q} - \mathbf{P}\boldsymbol\pi\big)
$$

a combination of the rows of $\mathbf{P}$. A share in no view keeps its market weight exactly, and for a single view
the tilt is exactly $c$ times the full-confidence tilt: **conviction scales the tilt**. With several overlapping views
the proportion is only approximate. Because $\boldsymbol\Omega$ is proportional to $\tau$, $\tau$ cancels from both the
posterior and the weights. An absolute view changes the sum of the weights; the remainder is cash at the 3M yield.

## What a view means

A view is compared with equilibrium, not with zero. Equilibrium already expects BWS to beat QLN by 1.7% (BWS's beta is
higher), so "QLN beats BWS by 3%" is a swing of 4.7 points. On its own, held with 60% confidence, it moves BWS's
expected excess return from 6.1% to 4.8% and QLN's from 4.4% to 5.9%, and takes 13.0 points of weight from BWS to QLN.
Because BWS's market weight is 0.4%, that tilt leaves the unconstrained portfolio short BWS. BL weights are a direction; a long-only mandate then turns them into
a portfolio, by C5.1's utility problem with $\boldsymbol\mu_{\text{BL}}$ in place of $\boldsymbol\mu$.

## The caveat

The posterior rests on the market weights, the equity risk premium, the covariance window and Eleanor's confidences,
and the confidences are judgements, not measurements. Black-Litterman makes those judgements explicit and their
effect proportional; it does not make them right.
