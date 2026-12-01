# Gradient descent

Tobias's growth forecasts start from a trend. For each company he fits a straight line to the logarithm of
revenue against the fiscal year; the slope $b$ is the continuously compounded growth rate (B2.1), and
$e^b - 1$ the annual one. His routine finds the line by **gradient descent**. With one learning rate it returns
`nan`; with a smaller one it runs for ever and then reports that Brightwater Software grows at 0.3% a year,
when its revenue rose from GBP 217 million to GBP 313 million in four years. To fix it, you need to know what
the optimiser is doing.

## Walking downhill

B2.5 showed that $f$ falls fastest along $-\nabla f$. Gradient descent takes a step that way, again and again:

$$
\mathbf{x}_{k+1} = \mathbf{x}_k - \eta\, \nabla f(\mathbf{x}_k)
$$

The **learning rate** $\eta$ (the step size) is the one number you choose. Where the gradient is zero, the
steps stop, so the first-order condition of B2.6 is also the **stopping rule**: stop when
$\lVert \nabla f(\mathbf{x}_k) \rVert$ (`np.linalg.norm`) falls below a tolerance. Add a limit on the number of
steps, stop if the numbers stop being finite, and always report which of the three happened. A routine that
returns its last point after running out of steps, as if it had converged, is how nonsense reaches a report.

## Learning rate, convergence and divergence

Take the simplest case, $f(x) = \tfrac{1}{2} a x^2$ with curvature $a > 0$. Its gradient is $a x$, so one step
gives $x_{k+1} = (1 - \eta a)\, x_k$, and after $k$ steps $x_k = (1 - \eta a)^k x_0$.

| Learning rate | $1 - \eta a$ | What happens |
|---|---|---|
| $\eta < 1/a$ | between 0 and 1 | creeps towards 0 from one side |
| $\eta = 1/a$ | 0 | lands on the minimum in one step |
| $1/a < \eta < 2/a$ | between -1 and 0 | overshoots, oscillates, converges |
| $\eta > 2/a$ | below -1 | each step overshoots further: **divergence** |

The limit is $2/a$: the steeper the curvature, the smaller the safe step.

With several variables the curvature differs by direction. The Hessian's eigenvalues (B2.6) run from
$a_{\min}$ to $a_{\max}$. A stable step needs $\eta < 2/a_{\max}$, but then the flattest direction shrinks only by
$1 - \eta\, a_{\min}$ per step. Their ratio is the **condition number**, $\kappa = a_{\max}/a_{\min}$. Gradient descent
needs a number of steps roughly proportional to $\kappa$. The widget's elongated bowl, $w_1^2 + 10 w_2^2$, has
$\kappa = 10$: the gradient points mostly across the valley, and descent zigzags.

## Fitting a line

For points $(x_i, y_i)$, $i = 1, \ldots, n$, the line $a + b x$ has mean squared error

$$
L(a, b) = \frac{1}{n} \sum_{i=1}^{n} (a + b x_i - y_i)^2
$$

With residuals $r_i = a + b x_i - y_i$, its gradient is

$$
\frac{\partial L}{\partial a} = \frac{2}{n} \sum_i r_i, \qquad \frac{\partial L}{\partial b} = \frac{2}{n} \sum_i r_i x_i
$$

and its Hessian is constant:
$\mathbf{H} = 2\begin{bmatrix} 1 & \bar{x} \\ \bar{x} & \overline{x^2} \end{bmatrix}$, where
$\bar{x}$ is the mean of the $x_i$ and $\overline{x^2}$ the mean of their squares. Setting the gradient to zero (B2.6) gives
the **least-squares** line in closed form:

$$
b^* = \frac{\sum_i (x_i - \bar{x})(y_i - \bar{y})}{\sum_i (x_i - \bar{x})^2}, \qquad a^* = \bar{y} - b^* \bar{x}
$$

`np.polyfit(x, y, 1)` returns the same pair, slope first. Gradient descent on $L$ must agree with it. Here
a closed form exists, so it is the test that a descent routine works before it is trusted on models with no
closed form.

## Why raw years break it

With $x$ = 2021 to 2025, $\bar{x} = 2023$ and $\overline{x^2} \approx 4{,}092{,}531$. The Hessian's eigenvalues are about
8.2 million and $10^{-6}$, a condition number near $8 \times 10^{12}$. Any $\eta$ above $2/a_{\max} \approx 2.4 \times 10^{-7}$
diverges: `0.01` overflows within a hundred steps. Any $\eta$ below it moves the intercept so slowly that after
100,000 steps it has barely left zero, and the slope has settled on the value that fits a line through the
origin: about 0.003. Both of Tobias's symptoms come from one cause.

The fix is to change the variable, not the learning rate. **Centring**, $x_i - \bar{x}$, makes $\bar{x} = 0$, so
the Hessian becomes diagonal with eigenvalues $2$ and $2\overline{x^2}$. **Standardising**,
$z_i = (x_i - \bar{x})/s_x$ with $s_x$ the standard deviation over all the points (`ddof=0`, NumPy's default), makes both eigenvalues 2: $\kappa = 1$, and
$\eta = 0.25$ converges in a few dozen steps. The slope in the original units is the slope in $z$ divided by $s_x$, and the
intercept follows from $a = \bar{y} - b\bar{x}$.

## Momentum

**Momentum** keeps a running velocity and steps along it, as the widget does with $\beta = 0.9$:

$$
\mathbf{v}_{k+1} = \beta\, \mathbf{v}_k + \nabla f(\mathbf{x}_k), \qquad \mathbf{x}_{k+1} = \mathbf{x}_k - \eta\, \mathbf{v}_{k+1}
$$

Components that point the same way step after step accumulate; components that flip sign, the zigzag across a
valley, largely cancel. On the elongated bowl at $\eta = 0.005$, plain descent needs about 1,550 steps and
momentum about 300. It can also overshoot and climb the far side before settling.

## Stochastic gradients

When $n$ is large, each gradient is a sum over every point. **Stochastic gradient descent** estimates it from a
random **mini-batch** of points instead, drawn with a generator `rng` (A3.2), usually by shuffling the indices
once per pass through the data (an **epoch**) and taking them in batches. Each estimate is right on
average but noisy, so with a constant $\eta$ the iterates never settle exactly: they jitter around the optimum,
more with a larger $\eta$ or a smaller batch. A smaller final $\eta$, or a few full-data steps at the end, removes
most of the jitter.

## The caveat

A converged fit is the best line through these points by this loss. With five annual observations, the slope is
a description of five years, not a forecast of the sixth; an optimiser's precision says nothing about that.
