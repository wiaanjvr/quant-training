# Briefing: the O'Riordans' funding plan

**From:** Camille Laurent, Head of Client Advisory
**For:** the Quant Lab
**Meeting:** Monday, with Aidan and Siobhan O'Riordan

## The problem

The O'Riordan family (EUR) have made three commitments:

| Commitment | When | Amount |
|---|---|---|
| House deposit for their daughter | in 3 years ($t = 3$) | EUR 600,000 |
| Pledge to their university | in 6 years ($t = 6$) | EUR 400,000 |
| Retirement income | for 15 years from $t = 10$ | EUR 40,000 a year at first, paid continuously and rising continuously at 2.5% a year |

They will fund all three from a ring-fenced fund, contributing $c_t$ at $t = 0, 1, \ldots, 9$: today and at the
start of each of the next nine years. Their business can spare at most EUR 200,000 a year, so
$0 \le c_t \le 200{,}000$.

I need, before Monday:

1. **The plan.** The cheapest schedule of contributions that keeps every commitment.
2. **The proof.** Evidence that no cheaper schedule exists, not just that the solver said so.
3. **The sensitivity.** How the plan's cost changes with the return the fund is assumed to earn.
4. **The prices.** What one more euro of each commitment would cost them today, and which year's limit would be
   worth raising.

## The rules everyone has agreed

- **The fund** earns $r$ = 4% a year, compounded annually.
- **The retirement income** is treated as a single amount needed at $t = 10$: the value of the stream at its start,
  discounted continuously at $\ln(1 + r)$, the fund's return expressed as a continuously compounded rate (B2.1). It
  therefore depends on $r$.
- **The fund must never be overdrawn.** On each commitment's date, that date's contribution (if any) arrives
  first and the commitment is paid after it. Between dates the fund only grows, so it is enough that the balance just
  after each commitment is paid is at least zero.
- **Cheapest** means the lowest present value of the contributions at the family's own rate, $d$ = 6% a year: money
  left in the business earns 6%, so a euro contributed at $t$ costs them $(1 + d)^{-t}$ euros today.
- **Sensitivity** to $r$ is the derivative of the plan's least cost with respect to $r$, with $d$ and the limits
  fixed, measured by re-solving the whole problem, so that the plan is free to change.

## Constraints on the work

- numpy, scipy and pandas only. Money in euros; rates as decimals.
- The least cost must be right to about one part in a million; a derivative of a re-solved optimum magnifies any
  error in it, so make the optimum exact where you can.
- Three parts, each building on the last: the commitments and tests that pin down the fund's rules; the plan and
  its proof; the sensitivity, the prices and the findings. Each starter carries the reference code of the parts
  before it.

## What I will say, and what I will not

The plan is the cheapest under these assumptions: a 4% return, a 6% cost of the family's money, the limits and the
commitments as stated. I will show how its cost moves if the return is lower, and what each promise costs. I will
not call it guaranteed, because the fund's return is an assumption, not a contract, and the plan's cost depends on it.
