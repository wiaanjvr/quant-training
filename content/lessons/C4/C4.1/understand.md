# Returns done properly

The Ferrand Growth Fund's brochure says "an average annual return of 10.0% over five years". The Rothwell family
put GBP 1.0 million into it at the end of 2020, added GBP 750,000 after each of its two best years, and five years
later their money had earned 6.9% a year. Nobody lied and nobody made an arithmetic slip. The 3.1-point gap has two
causes, and Naledi wants both named, measured, and kept out of the firm's own reports.

| Year | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Ferrand calendar-year return | 0.28 | -0.16 | 0.24 | -0.05 | 0.19 |

## Gap one: averaging returns that compound

The brochure's figure is the **arithmetic mean** of the five yearly returns, $\bar R = 0.50 / 5 = 0.100$. Money
does not grow by the average return; it grows by the product of the growth factors. The constant yearly return that
produces the same five-year growth is the **geometric mean**:

$$
G = \Big(\prod_{y=1}^{N} (1 + R_y)\Big)^{1/N} - 1 = (1.28 \times 0.84 \times 1.24 \times 0.95 \times 1.19)^{1/5} - 1 = 0.0855
$$

B4.1 met this gap as **volatility drag**, $\bar R - G \approx \sigma^2 / 2$. Here $\hat\sigma = 0.194$ (`ddof=1`)
suggests 1.9 points and the exact gap is 1.45: the rule is an approximation for small returns, and five years of
$\pm 20\%$ are not small. The gap is never negative (arithmetic mean $\ge$ geometric mean), it is zero only when every
year is the same, and it grows with volatility. The arithmetic mean is the right estimate of *one* year's expected
return; the geometric mean is what a buy-and-hold investor actually compounded. A brochure that quotes the first
as if it were the second overstates what anyone earned.

## Log returns: where compounding becomes adding

The **log return** of a period is $\ell = \ln(1 + r) = \ln(P_1 / P_0)$, named `log_return` in the firm's code.
Its virtue is that it adds over time:

$$
\sum_{t=1}^{n} \ell_t = \ln\frac{P_n}{P_0}, \qquad G = \exp\Big(\frac{1}{N}\sum_{y} \ell_y\Big) - 1
$$

so the geometric mean is the arithmetic mean of log returns, carried back to a simple return.

```python
import numpy as np
returns = np.array([0.28, -0.16, 0.24, -0.05, 0.19])
log_returns = np.log1p(returns)                  # ln(1 + r), accurate for tiny r
np.expm1(log_returns.mean())                     # 0.0855: the geometric mean
np.log(prices).diff()                            # from a price Series: the same as np.log1p(prices.pct_change())
```

A $+50\%$ year and a $-50\%$ year have log returns of $0.405$ and $-0.693$: their sum, $-0.288 = \ln 0.75$, shows
the 25% loss that the simple returns' average of zero hides. For small daily moves $\ell \approx r - r^2/2$, so the
two are close day by day and drift apart over years.

Log returns do **not** add across holdings. A portfolio's return is the weighted sum of its holdings' **simple**
returns (lesson C4.2); a weighted sum of log returns is not the log of anything the portfolio did. The firm's rule:
log returns for adding up time, simple returns for adding up holdings.

## Gap two: the client's own timing

The brochure, and the 8.55%, describe the fund. The Rothwells' 6.9% describes their money, and their money arrived
after good years: GBP 750,000 at the end of 2021 (just before the $-16\%$ year) and again at the end of 2023 (just
before $-5\%$). A3.11 named the two measures:

- the **time-weighted return** (TWR) chains the returns between flows, so that the size of the account does not
  matter: it measures the manager;
- the **money-weighted return** (MWR) is the internal rate of return of the client's dated flows (ACT/365): it
  measures the client's experience, timing included.

For the Rothwells, $\bar R = 10.00\%$, $G = 8.55\%$ and MWR $= 6.94\%$, so the gap splits into 1.45 points of drag
(an averaging artefact) and 1.61 points of timing (their decisions, not the fund's). Comparing a TWR with an MWR
needs one time base: the firm puts both on ACT/365, $(1 + \text{TWR})^{365/d} - 1$ with $d$ calendar days. Its
fact-sheet convention, $(1 + R)^{252/n} - 1$ over $n$ daily returns, treats 252 trading days as a year; this
calendar has about 261, so the two disagree by a few per cent of the return, a fake timing gap if mixed.

## The TWR from daily valuations

An account is valued at every close. With $V_t$ the value at the close of day $t$, including that day's external
flow $F_t$ (positive in, negative out), the firm's convention is that a flow arrives at the close and earns nothing
that day:

$$
r_t = \frac{V_t - F_t}{V_{t-1}} - 1, \qquad \text{TWR} = \prod_{t=1}^{n} (1 + r_t) - 1
$$

The first day's flow is the opening investment and enters no $r_t$. Two questions decide every account's figure:

| Transaction | External flow? | Why |
|---|---|---|
| `DEPOSIT`, `WITHDRAWAL` | yes | the client's decision, not the manager's |
| `DIVIDEND` | no | income the holdings earned: part of the **total return** (C1.1) |
| `FEE` | no | a cost of the service: the return is **net of fees** |
| `BUY`, `SELL` | no | cash becomes shares inside the account |

Treat a dividend as a flow and the return loses the income; treat a fee as one and the report flatters the
manager by exactly the fee. The Vale Charitable Foundation's GBP account (ACC0009) shows why none of this is
pedantry: its statement shows growth of 6.1% in three years, yet its TWR is 36.4% (10.9% a year). The foundation
withdrew GBP 321,000 in grants along the way, and growth in value is not a return.

## When only an IRR exists

C1.9's private equity commitment has no daily value to chain: the manager calls capital when it chooses, and
valuations arrive quarterly and late. Private funds therefore report an IRR, a money-weighted figure, and a
listed fund reports a time-weighted one. Setting a private fund's IRR beside a listed fund's TWR compares the
manager's timing of calls with nothing at all. Say which kind of return a number is, every time.

## The caveat

Every figure here is history. Ferrand's 8.55% is what five particular years compounded to, and it says nothing
reliable about the next five; a sixth year of $-30\%$ would take it to about 0.9%. The firm's rule is to report
the geometric (or TWR) figure for a fund, the MWR for a client's own money, label each, and never present either
as a forecast.
