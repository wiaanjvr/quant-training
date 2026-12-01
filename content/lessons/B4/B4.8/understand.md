# Regression assumptions: multicollinearity and heteroscedasticity

Research regressed a client holding, the Ashby Global Equity Fund, on six market indices: the firm's universe
index, an equal-weighted version, US-listed shares, international shares, large caps and cyclicals. Fitted at the
end of August, the fund's coefficient on the universe index was $-0.60$. Fitted again when September's figures
arrived, it was $+2.95$, and the coefficients on US-listed and international shares had changed sign too. Tobias
wants to know whether the code, the data or the model is at fault. The answer sits in the assumptions behind the
standard errors of B4.7, and this lesson checks each of them.

## Multicollinearity

The standard errors of B4.7 come from $\hat\sigma_e^2 (\mathbf{X}^\top\mathbf{X})^{-1}$. When one regressor is
almost a linear combination of the others, $\mathbf{X}^\top\mathbf{X}$ is almost singular, its inverse is enormous,
and so are the variances of the coefficients. The **variance inflation factor** of regressor $j$ measures by how
much:

$$
\text{VIF}_j = \frac{1}{1 - R_j^2}
$$

where $R_j^2$ is the R-squared from regressing regressor $j$ on all the other regressors, with an intercept. A VIF
of 1 means regressor $j$ is unrelated to the others; a VIF of 100 means its coefficient's variance is a hundred
times what it would be if it were, and its standard error ten times. A common rule of thumb treats anything above
10 as a problem. Equivalently, the VIFs are the diagonal of the inverse of the regressors' correlation matrix.

The universe index is, month by month, almost exactly a weighted average of its US-listed and international halves,
and its VIF is about 5,600. The model can tell how much the fund moves with the market as a whole, but not how to
split that between three indices that are nearly the same thing. September was an unusual month for the split
(US-listed shares up 1.1%, international down 4.6%, and the universe index further from its usual mix of the two
than in any other month), so it carried a large share of the little information there was about the split, and the
split swung. What did not swing: R-squared (0.983 before, 0.980 after), the sum of the six
coefficients (1.02 and 1.01), and the fit with the universe index alone (a beta of 1.03, then 1.02).
Multicollinearity is not a bug in the code or an error in the data. It is a question the data cannot answer, asked
anyway.

## Heteroscedasticity

OLS standard errors assume the errors have one constant variance. In markets they do not: a share's own news is
noisier in a high-volatility regime, exactly when the market's moves are also largest. The coefficients stay
unbiased, but the classical standard errors are wrong. **White's** heteroscedasticity-robust standard errors replace
the single $\hat\sigma_e^2$ by each observation's own squared residual:

$$
\widehat{\operatorname{Var}}(\hat{\mathbf{b}}) = (\mathbf{X}^\top\mathbf{X})^{-1}
\left( \sum_t \hat e_t^2\, \mathbf{x}_t \mathbf{x}_t^\top \right) (\mathbf{X}^\top\mathbf{X})^{-1}
$$

with $\mathbf{x}_t$ the $t$-th row of $\mathbf{X}$ as a column. This is the "sandwich", called HC0; HC1 multiplies
it by $n / (n - k)$. For Stanmore Construction's daily beta on the index, the White standard error is 17% larger
than the classical one.

## Autocorrelated errors

The classical formula also assumes the errors are independent over time. Two common ways for that to fail are
**overlapping observations** (each day's next-month return shares twenty of its twenty-one days with the next
day's) and **smoothed prices** (a fund valued from appraisals repeats last month's news). Then neighbouring
residuals move together, each observation carries less new information than it seems, and the classical standard
errors are too small. **Newey and West** add the residuals' autocovariances to the middle of the sandwich, with
weights that fall to zero after $L$ lags:

$$
\hat{\mathbf{S}} = \sum_t \hat e_t^2\, \mathbf{x}_t \mathbf{x}_t^\top
+ \sum_{l=1}^{L} \left(1 - \frac{l}{L+1}\right) \sum_{t=l+1}^{n} \hat e_t \hat e_{t-l}
\left( \mathbf{x}_t \mathbf{x}_{t-l}^\top + \mathbf{x}_{t-l} \mathbf{x}_t^\top \right)
$$

and $\widehat{\operatorname{Var}}(\hat{\mathbf{b}}) = (\mathbf{X}^\top\mathbf{X})^{-1} \hat{\mathbf{S}}
(\mathbf{X}^\top\mathbf{X})^{-1}$. With $L = 0$ it is White's. The lags must cover the dependence: for overlapping
21-day returns, at least 20.

```python
Xe = X * resid[:, None]                         # row t is e_t x_t
S = Xe.T @ Xe                                   # White's middle
for l in range(1, L + 1):
    G = Xe[l:].T @ Xe[:-l]                      # sum over t of e_t e_(t-l) x_t x_(t-l)'
    S += (1 - l / (L + 1)) * (G + G.T)
```

Research has a live example. Regressing each day's next-21-day index return on its past-63-day return, over 699
overlapping days, gives a slope of $-0.13$ with a classical $t = -5.9$: apparently overwhelming evidence that
rises reverse. The residuals' lag-1 autocorrelation is 0.96. With Newey-West and 21 lags, $t = -1.5$, and using
only every 21st day, so that no two returns overlap, $t = -1.4$ on 34 observations.

## Checking the assumptions

| Assumption | Check | If it fails |
|---|---|---|
| regressors not nearly collinear | VIFs; coefficients that swing while R-squared does not | fewer, more distinct regressors; report combinations that are stable |
| constant error variance | squared residuals against the regressors or the regime | White standard errors |
| independent errors | residual autocorrelations at several lags; overlapping construction | Newey-West, or non-overlapping data |
| a straight line, no missing driver | residual plots (B4.7) | change the model, not the standard errors |

## The caveat

Robust standard errors repair the inference, not the model: a wrong benchmark stays wrong with any standard error.
And they are approximations that need data. With strongly overlapping observations and a slow-moving regressor,
even Newey-West rejects a true null more often than promised, which is why the non-overlapping check belongs beside
it.
