# Transaction costs and turnover

The committee has adopted C5.6's stable method, and its recommendation for 2026-09-30 is the new **target** for the
US equity sleeve: 18 shares, none above 10% (`target.csv`). The first account to move is the Goldfarb Family Office's
discretionary account, USD 17.3 million in 12 shares bought since 2023: 29 tax lots carrying USD 3.74 million of
unrealised gains, and three holdings above the 10% cap (KSC at 16.9%). Base currency USD; weights are of the invested
account, valued at the 2026-10-30 closes, cash left aside.

Moving all the way to the target is a turnover of 1.33. It would cost USD 30,800 in spreads and commission and, at the
family's 20% rate, USD 417,000 in tax: 2.6% of the account, about as much as a year of the improvement. The optimiser
has to know that.

## What it costs to trade

The desk's cost table (`cost_model.csv`) gives each share's typical quoted spread. A trade pays half the spread against
the mid plus C1.3's 10 bp commission, so the **one-way cost** of trading share $i$, as a decimal of the value traded, is

$$
c_i = \frac{\text{spread}_i}{2 \times 10{,}000} + 0.0010
$$

11 to 16 bp for the US shares on a normal day. Costs here are **proportional** to the value traded; for a holding that
is many days' volume, C1.3's square-root impact makes the true cost grow faster.

## What it costs to be away from the target

The committee's target is taken as given. Being away from it costs the **tracking utility**

$$
U_T(\mathbf{w}) = -\frac{\delta}{2}(\mathbf{w} - \mathbf{w}^\star)^\top\boldsymbol\Sigma(\mathbf{w} - \mathbf{w}^\star)
$$

a certainty-equivalent return a year, with $\delta = 4$ and $\boldsymbol\Sigma$ the three-year covariance. It is C5.1's
utility, up to a constant, with the expected returns $\boldsymbol\mu = \delta\boldsymbol\Sigma\mathbf{w}^\star$ that make the
target optimal (C5.5's reverse optimisation). The Goldfarbs today are 11.5% of tracking error away: $U_T = -2.66\%$ a year.

## Costs in the objective

The benefit is per year; the costs are paid once. The firm sets them against a **horizon** of $H$ years, how long the
new weights are expected to stay right, and maximises

$$
U_T(\mathbf{w}) - \frac{1}{H}\Big(\sum_i c_i\,|w_i - w^0_i| + \frac{\text{tax}}{V}\Big)
$$

over the mandate (fully invested, long-only, at most 10% each), with $V$ the account's value. The absolute value is a
kink, removed by splitting each trade into a buy $b_i \ge 0$ and a sale $s_i \ge 0$ with $w_i = w^0_i + b_i - s_i$; the
problem stays a convex quadratic programme. Its optimality conditions say that a holding is traded only if the
tracking gain at the margin exceeds its cost: around each current weight there is a **no-trade zone** whose width is
set by $c_i / H$. Without tax, at $H = 1$, the plan is a turnover of 1.25 for USD 28,900 and ends almost on the
target: spreads alone barely hold the Goldfarbs back.

## Turnover limits

A **turnover limit** $\sum_i |w_i - w^0_i| \le \tau$ is one more linear constraint ($\sum_i b_i + \sum_i s_i \le \tau$).
At $\tau = 0.2$ the plan reaches $U_T = -1.68\%$. At $\tau = 0.1$ there is no plan at all: bringing the three holdings
back under the cap sells 8.6 points, and staying fully invested buys 8.6 points, a turnover of 0.17. A turnover limit
can conflict with the mandate (C5.4), and the optimiser should say so.

## Tax: lots and their cost

Each purchase is a **lot** with its own cost. The firm's records match past sales first in, first out, so the lots
still held are `lots_goldfarb.csv`; the custodian's average cost pools them and is never mixed in. The firm's
simplified rule: each lot sold is taxed at the family's rate on its **positive** gain,
$\text{tax} = t\sum_k q_k \max(0, p - \text{cost}_k)$; a loss earns no credit (real rules let losses offset gains and
carry them forward, which the convention ignores, so the plan errs on the side of selling too little).

ALD trades at 66.43 and has three lots, bought at 40.38, 59.18 and 61.55: selling a share costs 5.21, 1.45 or 0.98 of
tax depending on the lot. With one sale variable per lot, $s_k$ between zero and the lot's value, each carrying the
cost $c_i + t\,g_k$ ($g_k$ the lot's gain per unit of value), the optimiser sells the cheapest lots first without being
told: the newest, highest-cost lots, and lots at a loss, which cost nothing.

```python
w, buy, sell = cp.Variable(n), cp.Variable(n), cp.Variable(len(lots))
one_off = costs @ buy + (costs[lot_of] + tax_rate * gain) @ sell
rules = [w == w0 + buy - M @ sell, cp.sum(w) == 1, w >= 0, w <= 0.10,
         buy >= 0, sell >= 0, sell <= lot_weight]
cp.Problem(cp.Maximize(-delta / 2 * cp.quad_form(w - target, S) - one_off / H), rules).solve()
```

`M` maps lots to shares (a 1 in row $i$ for every lot of share $i$). At $H = 1$ the plan is a turnover of 0.745: it
pays USD 82,000 of tax and USD 17,600 of costs and closes 80% of the tracking gap, for a fifth of the full move's
tax. It sells all of TMH, whose lots stand at a loss, and KSC, whose single lot has a small gain, and keeps most of the
2023 lots of ALD and LDR. At $H = 3$ it goes further: turnover 1.00, tax USD 175,000.

## The caveat

The improvement is measured against the committee's target, which rests on its prior and a covariance window (C5.6):
a plan is only as good as the target it chases. Tax counted in full overstates its cost, because tax deferred is not
tax avoided; costs are proportional, and the tax rule is simplified. Each figure holds for these lots on this day, and
the horizon is a judgement to be stated, never tuned until the answer looks right.
