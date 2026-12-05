# Briefing: the portfolio attribution system

**From:** Naledi Dube, Portfolio Manager
**For:** the Quant Lab
**Purpose:** one explanation of relative return that every adviser can trust

## The problem

The Marchand Family holds a multi-currency equity portfolio. At the last client review, the portfolio's return was
ahead of its benchmark and the adviser explained the result as good stock selection. That may be true, but the
portfolio also had larger Technology weights and different sterling and euro exposures. Without a calculation, a
story can take credit for any part of the result that happens to be positive.

The firm needs a system, not a commentary template. It must start with the weights and simple returns at the time
they were earned, split a period's **local-currency** result into Brinson effects, add currency exactly, link those
effects over time, and provide a separate factor lens. The last step is reconciliation: every line must reach the
total it claims to explain, or the output is rejected.

## The single-period Brinson decomposition

For a group $g$, let $w^P_g$ and $w^B_g$ be portfolio and benchmark start weights, and let $r^P_g$ and $r^B_g$ be
the group's simple returns in local currency. Let $R^B$ be the benchmark's full local-currency return. The
Brinson-Hood-Beebower decomposition used here is

$$
\begin{aligned}
A_g &= (w^P_g-w^B_g)(r^B_g-R^B),\\
S_g &= w^B_g(r^P_g-r^B_g),\\
I_g &= (w^P_g-w^B_g)(r^P_g-r^B_g).
\end{aligned}
$$

$A_g$ is the value of being over or under a group relative to the benchmark. $S_g$ is the return difference from
the securities chosen, at the benchmark's weight. $I_g$ is the joint effect: a stock choice is held at more or
less than the benchmark weight. Across all groups,

$$
R^P-R^B=\sum_g(A_g+S_g+I_g).
$$

Weights are decimal shares of value at the start of the period. Returns are decimals. A contribution of 0.0025 is
25 basis points, because one basis point is 0.0001. Group all holdings by sector before applying these formulas;
adding holding-level figures that have already been weighted is not the same thing.

The decomposition is an exact arithmetic statement for that one period. It is not a label for skill: a positive
selection line can come from a short window, transaction timing, or luck.

## Currency must be a real calculation

For a holding with local simple return $r^L$ and currency return $r^{FX}$, the base-currency return is

$$
r^{B}=(1+r^L)(1+r^{FX})-1.
$$

For a USD base currency, $r^{FX}$ is the percentage change in `usd_per_unit` for the holding's currency, measured
at the period's same start and end dates. USD itself has an FX return of zero. The local and currency parts do not
simply add: the cross term $r^L r^{FX}$ belongs to the exact currency conversion.

The currency effect is therefore the active base-currency return after the portfolio and benchmark have been
converted, less their active local-currency return:

$$
C=(R^P_B-R^B_B)-(R^P_L-R^B_L).
$$

The system reports allocation, selection, interaction and currency. Their sum is the one-period active return in
the base currency. It never explains the same return twice and it never converts prices using two different dates.

## Linking more than one period

Monthly active returns do not add to the difference in time-weighted returns. If $G^P_{t-1}$ is the portfolio value
from one unit at the start of month $t$, $R^B_t$ is the benchmark return in that month, and $c_{j,t}$ is one of the
arithmetic effects, link component $j$ with

$$
C_{j,t}=(1+R^B_t)C_{j,t-1}+G^P_{t-1}c_{j,t},
\qquad C_{j,0}=0.
$$

This recurrence grows earlier attribution at the benchmark rate and measures the current month's effect on the
portfolio value at the start of that month. If the month's arithmetic effects sum to $R^P_t-R^B_t$, their linked
components sum exactly to

$$
G^P_T-G^B_T
$$

at the end. That is the client's compound active result: portfolio time-weighted return less benchmark
time-weighted return. There is no unexplained linking residual.

## A factor lens is a second question

Allocation and selection say what the **decision records** contributed. A factor model asks a different question:
which systematic exposures explain the active return. At each month, fit

$$
r^P_t-r^B_t=a+\boldsymbol\beta^\top\mathbf f_t+\varepsilon_t
$$

with an intercept and all factors at once. The period's factor effects are $\beta_i f_{i,t}$, the alpha line is $a$,
and the residual is $\varepsilon_t$. Those pieces also pass through the linking recurrence, so their final linked
amounts reconcile to the same compound active result. The factor betas are regression estimates over this sample,
not portfolio rules.

The two lenses are alternatives. Never add Brinson selection to a factor's effect: each is a complete explanation of
the same active return, just organised differently. A large factor loading does not make a forecast, and a residual
does not become skill just because a regression has a name for everything else.

## The project

| Part | Delivers |
|---|---|
| 1. Brinson attribution | Group returns, allocation, selection and interaction for the Marchand quarter, plus tests for the identities. |
| 2. Currency attribution | Same-date FX conversion, exact portfolio and benchmark base returns, and the currency line that closes the gap. |
| 3. The reconciled report | Exact linking over twelve months, a factor lens, structured findings and a client-ready report. |

The support files are purpose-built for this project. Holdings, weights and local returns are in decimal form.
`usd_per_unit` is the price of one unit of local currency in USD. The project is in USD throughout. Inputs must
not be changed, every weight must sum to one, and missing currencies or benchmark groups are data errors, not zero
returns.

The output explains a past result. It does not establish that an allocation, a manager or a factor exposure will
help next quarter. The report must say what the sample cannot show.

N.D.
