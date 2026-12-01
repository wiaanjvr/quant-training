# Partial derivatives and gradients

The flagship balanced portfolio holds four funds: 40% in the Meridian World Equity Index ETF (MWEI), 15% in
Halberd Active Equity (HAEF), 35% in the Stonebridge US Government Bond ETF (SGBE) and 10% in Kestrel Physical
Gold (KGLD). Its volatility depends on all four weights at once. Naledi's question, which holding would raise
it most if increased a little, asks for its sensitivity to each weight separately: a **partial derivative**.
The four together form the **gradient**.

## Partial derivatives

For a function of several inputs, $f(x_1, \ldots, x_n)$, the partial derivative with respect to $x_i$ is the
ordinary derivative in $x_i$ with every other input held fixed:

$$
\frac{\partial f}{\partial x_i} = \lim_{h \to 0} \frac{f(x_1, \ldots, x_i + h, \ldots, x_n) - f(x_1, \ldots, x_n)}{h}
$$

Every rule of B2.2 and B2.3 applies, treating the other inputs as constants. Tobias's valuation of B2.2 depends
on the discount rate $r$ and the terminal growth $g_\infty$. Only the terminal term involves $g_\infty$, and the
quotient rule gives

$$
\frac{\partial V}{\partial g_\infty} = \text{FCFF}_N\, (1 + r)^{-N} \cdot \frac{1 + r}{(r - g_\infty)^2}
$$

positive, as it should be: more growth, more value. Numerically, a central difference that moves one input at
a time estimates each partial derivative, with the step-size care of B2.2.

## The gradient

The **gradient** collects the partial derivatives into a vector, a 1-D NumPy array of shape `(n,)`:

$$
\nabla f(\mathbf{x}) = \left(\frac{\partial f}{\partial x_1}, \ldots, \frac{\partial f}{\partial x_n}\right)
$$

To first order, a small change $\Delta\mathbf{x}$ in all the inputs together changes $f$ by
$\nabla f \cdot \Delta\mathbf{x} = \sum_i \frac{\partial f}{\partial x_i}\,\Delta x_i$, in NumPy
`(grad * delta).sum()`. Along a direction $\mathbf{d}$, the rate of change is the **directional derivative**
$\nabla f \cdot \mathbf{d}$. It is largest when $\mathbf{d}$ points along $\nabla f$ itself, which is why lesson B2.7
walks downhill along $-\nabla f$.

## The Hessian

The second partial derivatives form the **Hessian** $\mathbf{H}$, with entries
$H_{ij} = \partial^2 f / \partial x_i \partial x_j$. For a smooth function the order of differentiation does not
matter, so $\mathbf{H}$ is symmetric. The diagonal measures each input's own curvature; the off-diagonal **cross
partials** measure how the sensitivity to one input changes with another. Second-order Taylor in several
variables is

$$
f(\mathbf{x} + \Delta\mathbf{x}) \approx f(\mathbf{x}) + \sum_i \frac{\partial f}{\partial x_i}\Delta x_i + \tfrac{1}{2} \sum_i \sum_j H_{ij}\,\Delta x_i\,\Delta x_j
$$

A finite-difference cross partial uses four points:
$\big(f(\mathbf{x} + h\mathbf{e}_i + h\mathbf{e}_j) - f(\mathbf{x} + h\mathbf{e}_i - h\mathbf{e}_j) - f(\mathbf{x} - h\mathbf{e}_i + h\mathbf{e}_j) + f(\mathbf{x} - h\mathbf{e}_i - h\mathbf{e}_j)\big)/4h^2$,
where $\mathbf{e}_i$ is a vector of zeros with a one in position $i$.

A holding of $q$ shares at a local price $p$, converted at $s$ units of the base currency per unit of local
currency, is worth $V = q\,p\,s$. Then $\partial V/\partial p = q s$ and $\partial V/\partial s = q p$, both
second derivatives on the diagonal are zero, and the cross partial is $\partial^2 V/\partial p\,\partial s = q$:
a fall in the price and a fall in the currency compound each other.

## The multivariable chain rule

When the inputs themselves move with something else, $\mathbf{x}(t)$, every input passes its change through:

$$
\frac{d}{dt} f\big(\mathbf{x}(t)\big) = \sum_i \frac{\partial f}{\partial x_i}\,\frac{dx_i}{dt} = \nabla f \cdot \mathbf{x}'(t)
$$

If every price moves with a market factor $\theta$ as $p_i(1 + \beta_i \theta)$, the portfolio's sensitivity to the
market is $\sum_i \frac{\partial V}{\partial p_i}\, p_i \beta_i$. If the weights move along $\mathbf{w} + t\,\mathbf{d}$, the
rate of change of anything that depends on them is the directional derivative.

## The gradient of volatility

Write fund $i$'s return on day $t$ as $z_{i,t}$ and the portfolio's as $z_{p,t} = \sum_i w_i z_{i,t}$, over $n_{\text{days}}$ days.
The annualised volatility is $\sigma_p = \sqrt{252\, v}$, where $v$ is the sample variance (`ddof=1`):

$$
v(\mathbf{w}) = \frac{1}{n_{\text{days}} - 1} \sum_{t=1}^{n_{\text{days}}} (z_{p,t} - \bar{z}_p)^2
$$

The chain rule, through the square and through $z_{p,t}$, whose partial with respect to $w_i$ is $z_{i,t}$, gives

$$
\frac{\partial v}{\partial w_i} = \frac{2}{n_{\text{days}} - 1} \sum_{t=1}^{n_{\text{days}}} (z_{p,t} - \bar{z}_p)(z_{i,t} - \bar{z}_i) = 2\,\widehat{\operatorname{Cov}}(z_i, z_p)
$$

twice the sample covariance of fund $i$ with the portfolio. The square root adds the factor $1/(2\sigma_p)$:

$$
\frac{\partial \sigma_p}{\partial w_i} = \frac{252\, \widehat{\operatorname{Cov}}(z_i, z_p)}{\sigma_p}
$$

A fund raises the portfolio's risk at the margin when it moves with the portfolio, however volatile it is on
its own. Because $\sigma_p(c\,\mathbf{w}) = c\,\sigma_p(\mathbf{w})$, **Euler's identity** holds:
$\sum_i w_i\,\partial\sigma_p/\partial w_i = \sigma_p$. The terms $w_i\,\partial\sigma_p/\partial w_i$ split the volatility into
contributions that add up exactly, which is a test that needs no expected value. Differentiate once more and
the Hessian of $252\,v$ is $2 \times 252$ times the matrix of sample covariances between the funds: the
covariance matrix of B1.4 is a Hessian.

## The caveat

"Increase a little" hides a choice. Raising one weight with the money from cash is the direction
$\mathbf{e}_i$; selling the other holdings in proportion to pay for it is another direction, and the two can rank
the funds differently. A gradient answers "which way, for a small step, from here", measured on a past sample
of returns. It does not say how far that step can go, nor whether the covariances will hold.
